"""Upload the rendered shorts to YouTube with the YouTube Data API (standard library only).

  python upload_youtube.py DIR [--only ID] [--now] [--privacy public|unlisted|private] [--slots 12,18] [--dry-run]

DIR holds <id>.mp4 + <id>.json pairs, as attached to a GitHub Release.
Environment: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (scope youtube.upload) and
MADE_FOR_KIDS ("yes" or "no", the channel owner's answer; there is no default).
Without --now, videos go up private and YouTube makes them public at the posting hours.
DIR/youtube-posts.json records what was uploaded, so a second run never posts a video twice.
"""
import argparse, datetime as dt, glob, json, os, sys, urllib.error, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

TOKEN_URL = os.environ.get("YT_TOKEN_URL", "https://oauth2.googleapis.com/token")
UPLOAD_URL = os.environ.get("YT_UPLOAD_URL", "https://www.googleapis.com/upload/youtube/v3/videos")
TZ = ZoneInfo("America/Sao_Paulo")
CATEGORY = "24"           # Entertainment
RECORD = "youtube-posts.json"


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


def due_times(slots, n, now):
    """Today's slots; a slot that has already passed becomes a time shortly after now."""
    out = []
    for i in range(n):
        slot = now.replace(hour=slots[i], minute=0, second=0, microsecond=0)
        earliest = now + dt.timedelta(minutes=10) if not out else out[-1] + dt.timedelta(hours=2)
        out.append(max(slot, earliest))
    return out


def resource(meta, due, privacy, kids):
    title = " ".join(meta["title"].split())
    if not title or len(title) > 100:
        sys.exit(f"Title must be 1 to 100 characters: {title!r}")
    status = {"privacyStatus": privacy, "selfDeclaredMadeForKids": kids}
    if due:   # YouTube only accepts publishAt on a private video, and makes it public at that time
        status.update(privacyStatus="private",
                      publishAt=due.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    return {"snippet": {"title": title, "description": meta["description"].strip(), "tags": meta.get("tags") or [],
                        "categoryId": CATEGORY, "defaultLanguage": "en", "defaultAudioLanguage": "en"},
            "status": status}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--only", default="")
    ap.add_argument("--now", action="store_true", help="publish now with --privacy instead of scheduling")
    ap.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    ap.add_argument("--slots", default="12,18", help="posting hours, São Paulo time; one video each")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    slots = [int(h) for h in a.slots.split(",")]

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
    for i in todo[len(slots):]:
        print(f"::warning::{i} not scheduled: over the {len(slots)} posts a day")
    todo = todo[:len(slots)]
    if not todo:
        print("Nothing new to schedule.")
        return

    dues = [None] * len(todo) if a.now else due_times(slots, len(todo), dt.datetime.now(TZ))
    token = None if a.dry_run else access_token()
    for vid, due in zip(todo, dues):
        with open(os.path.join(a.dir, vid + ".json"), encoding="utf-8") as f:
            res = resource(json.load(f), due, a.privacy, answer == "yes")
        if a.dry_run:
            print(json.dumps(res, indent=1, ensure_ascii=False))
            continue
        done = upload(os.path.join(a.dir, vid + ".mp4"), res, token)
        record[vid] = {"video": done["id"], "publish_at": res["status"].get("publishAt", "now")}
        with open(record_path, "w") as f:   # saved after every video, so a later failure can't cause a repeat
            json.dump(record, f, indent=1)
        when = f"goes public {due:%Y-%m-%d %H:%M} São Paulo" if due else a.privacy
        print(f"Uploaded {vid} to {done.get('snippet', {}).get('channelTitle', '?')}: "
              f"https://youtu.be/{done['id']} ({when})")


if __name__ == "__main__":
    main()
