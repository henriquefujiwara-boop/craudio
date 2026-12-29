"""Upload the rendered shorts to YouTube with the YouTube Data API (standard library only).

  python upload_youtube.py DIR [--only ID] [--now] [--privacy public|unlisted|private] [--posted DIR] [--dry-run]

DIR holds <id>.mp4 + <id>.json pairs, as attached to a GitHub Release.
Environment: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (scope youtube.upload) and
MADE_FOR_KIDS ("yes" or "no", the channel owner's answer; there is no default).
Without --now, videos go up private and YouTube makes them public at the posting hours.
DIR/youtube-posts.json records what was uploaded, so a second run never posts a video twice.
--posted holds the records of earlier releases, so posts from different runs never land close together.
"""
import argparse, datetime as dt, glob, json, os, re, sys, urllib.error, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

TOKEN_URL = os.environ.get("YT_TOKEN_URL", "https://oauth2.googleapis.com/token")
UPLOAD_URL = os.environ.get("YT_UPLOAD_URL", "https://www.googleapis.com/upload/youtube/v3/videos")
TZ = ZoneInfo("America/Sao_Paulo")
SLOTS = {"story": (12, 23), "brainrot": (15, 21), "music": (10, 17)}   # posting hours, São Paulo time (18:00 got 0 to 2 views, see growth/PLAYBOOK.md)
GAP = dt.timedelta(hours=2)   # least time between two public posts (Henrique: never two in the same hour)
CATEGORY = "24"           # Entertainment
RECORD = "youtube-posts.json"
SUBSCRIBE = "Subscribe so you don't miss tomorrow's videos!"


def request(url, data, headers, method="POST"):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, method=method, headers=headers),
                                    timeout=300) as r:
            return r.headers, r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"Google answered {e.code}: {e.read().decode(errors='replace')[:600]}")


def access_token():
    missing = [k for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN") if not os.environ.get(k)]
    if missing:
        sys.exit("Missing secrets: " + ", ".join(missing))
    body = urllib.parse.urlencode({
        "grant_type": "refresh_token", "client_id": os.environ["YT_CLIENT_ID"].strip(),
        "client_secret": os.environ["YT_CLIENT_SECRET"].strip(),
        "refresh_token": os.environ["YT_REFRESH_TOKEN"].strip()}).encode()
    return json.loads(request(TOKEN_URL, body, {})[1])["access_token"]


def upload(path, resource, token):
    """Resumable upload: send the details first, then the file to the address YouTube returns."""
    auth = {"Authorization": "Bearer " + token}
    with open(path, "rb") as f:
        data = f.read()
    headers, _ = request(UPLOAD_URL + "?uploadType=resumable&part=snippet,status", json.dumps(resource).encode(),
                         {**auth, "Content-Type": "application/json; charset=UTF-8",
                          "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(data))})
    return json.loads(request(headers["Location"], data, {**auth, "Content-Type": "video/mp4"}, "PUT")[1])


def free_time(t, taken):
    """The first time from t on that is at least GAP away from every time in taken."""
    for x in sorted(taken):
        if abs(t - x) < GAP:
            t = x + GAP
    return t


def schedule(videos, now, taken=()):
    """[(id, "story", "brainrot" or "music"), ...] -> [(id, time), ...] in posting order. Videos over the daily slots are left out.
    A video whose slot has passed or is too close to another post moves later. taken: times of posts already planned."""
    free = {k: list(v) for k, v in SLOTS.items()}
    picked = sorted((free[kind].pop(0), vid) for vid, kind in videos if free[kind])
    taken, out = list(taken), []
    for hour, vid in picked:
        slot = now.replace(hour=hour, minute=0, second=0, microsecond=0)
        t = free_time(max(slot, now + dt.timedelta(minutes=10)), taken)
        taken.append(t)
        out.append((vid, t))
    return out


def posted_times(paths):
    """Public posting times found in youtube-posts.json files (of this and earlier releases)."""
    out = set()
    for p in paths:
        with open(p, encoding="utf-8") as f:
            for v in json.load(f).values():
                if v["publish_at"] != "now":      # "now" = a test that was not public
                    out.add(dt.datetime.fromisoformat(v["publish_at"].replace("Z", "+00:00")).astimezone(TZ))
    return out


def with_subscribe(text):
    """Every description asks people to subscribe (Henrique, 2026-12-25). Added above the hashtags if the script forgot."""
    text = text.strip()
    if re.search(r"\bsubscribe\b", text, re.I):
        return text
    body, sep, tags = text.rpartition("\n\n")
    return f"{body}\n\n{SUBSCRIBE}\n\n{tags}" if sep and tags.startswith("#") else f"{text}\n\n{SUBSCRIBE}"


def resource(meta, due, privacy, kids):
    title = " ".join(meta["title"].split())
    if not title or len(title) > 100:
        sys.exit(f"Title must be 1 to 100 characters: {title!r}")
    status = {"privacyStatus": privacy, "selfDeclaredMadeForKids": kids}
    if due:   # YouTube only accepts publishAt on a private video, and makes it public at that time
        status.update(privacyStatus="private",
                      publishAt=due.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    return {"snippet": {"title": title, "description": with_subscribe(meta["description"]), "tags": meta.get("tags") or [],
                        "categoryId": CATEGORY, "defaultLanguage": "en", "defaultAudioLanguage": "en"},
            "status": status}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--only", default="")
    ap.add_argument("--now", action="store_true", help="publish now with --privacy instead of scheduling")
    ap.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    ap.add_argument("--posted", default="", help="folder with the youtube-posts.json files of earlier releases")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    answer = os.environ.get("MADE_FOR_KIDS", "").strip().lower()
    if answer not in ("yes", "no"):
        sys.exit('Set MADE_FOR_KIDS to "yes" or "no" first (the channel owner decides).')
    record_path = os.path.join(a.dir, RECORD)
    record = {}
    if os.path.exists(record_path):
        with open(record_path) as f:
            record = json.load(f)
    ids = sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(a.dir, "*.mp4")))
    if a.only and a.only not in ids:
        sys.exit(f"No video called {a.only}; this release has: {', '.join(ids)}")
    todo = [i for i in ids if i not in record and a.only in ("", i)]
    metas = {}
    for i in todo:
        with open(os.path.join(a.dir, i + ".json"), encoding="utf-8") as f:
            metas[i] = json.load(f)
    if not todo:
        print("Nothing new to schedule.")
        return

    now = dt.datetime.now(TZ)
    taken = posted_times(([record_path] if record else []) + (glob.glob(os.path.join(a.posted, "*.json")) if a.posted else []))
    if a.now:
        plan = [(i, None) for i in todo]
        if a.privacy == "public" and (len(todo) > 1 or free_time(now, taken) != now):
            sys.exit(f"Not posted: public videos must be at least {GAP} apart.")
    else:
        plan = schedule([(i, metas[i].get("series") if metas[i].get("series") in SLOTS else "story") for i in todo], now, taken)
        for i in set(todo) - {v for v, _ in plan}:
            print(f"::warning::{i} not scheduled: over the daily number of posts")
    token = None if a.dry_run else access_token()
    for vid, due in plan:
        res = resource(metas[vid], due, a.privacy, answer == "yes")
        if a.dry_run:
            print(json.dumps(res, indent=1, ensure_ascii=False))
            continue
        done = upload(os.path.join(a.dir, vid + ".mp4"), res, token)
        record[vid] = {"video": done["id"], "publish_at": res["status"].get("publishAt") or
                       (now.isoformat() if a.privacy == "public" else "now")}
        with open(record_path, "w") as f:   # saved after every video, so a later failure can't cause a repeat
            json.dump(record, f, indent=1)
        when = f"goes public {due:%Y-%m-%d %H:%M} São Paulo" if due else a.privacy
        print(f"Uploaded {vid} to {done.get('snippet', {}).get('channelTitle', '?')}: "
              f"https://youtu.be/{done['id']} ({when})")


if __name__ == "__main__":
    main()
