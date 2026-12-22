"""Schedule the rendered shorts on YouTube through Buffer's API (standard library only).

  python upload_youtube.py DIR [--only ID] [--now] [--privacy public|unlisted|private] [--dry-run]

DIR holds <id>.mp4 + <id>.json pairs, as attached to a GitHub Release.
Environment: BUFFER_API_KEY, MADE_FOR_KIDS ("yes" or "no", the channel owner's answer; there is no default),
optional BUFFER_CHANNEL_ID (needed only if the Buffer account has several YouTube channels).
DIR/buffer-posts.json records what was scheduled, so a second run never posts a video twice.
"""
import argparse, base64, datetime as dt, glob, json, os, sys, time, urllib.error, urllib.request
from zoneinfo import ZoneInfo

API = os.environ.get("BUFFER_API_URL", "https://api.buffer.com")
UPLOADS = os.environ.get("BUFFER_UPLOAD_URL", "https://uploads.buffer.com/uploads")
TZ = ZoneInfo("America/Sao_Paulo")
SLOTS = (12, 18)          # posting hours, São Paulo time
MAX_POSTS = len(SLOTS)    # Buffer's free plan allows 2 YouTube posts per 24 hours
CATEGORY = "24"           # Entertainment
RECORD = "buffer-posts.json"

CREATE = """mutation Create($input: CreatePostInput!) {
  createPost(input: $input) {
    ... on PostActionSuccess { post { id } }
    ... on MutationError { message }
  }
}"""


def request(url, data, headers):
    req = urllib.request.Request(url, data=data, method="POST", headers={
        "Authorization": "Bearer " + os.environ["BUFFER_API_KEY"].strip(),
        "User-Agent": "shorts-uploader", **headers})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Buffer answered {e.code}: {e.read().decode(errors='replace')[:500]}")


def gql(query, variables=None):
    r = request(API, json.dumps({"query": query, "variables": variables or {}}).encode(),
                {"Content-Type": "application/json"})
    if r.get("errors"):
        sys.exit("Buffer error: " + "; ".join(e.get("message", "?") for e in r["errors"]))
    return r["data"]


def find_channel():
    """Return (organization id, channel id) of the YouTube channel to post to."""
    want = os.environ.get("BUFFER_CHANNEL_ID", "").strip()
    found = []
    for org in gql("query { account { organizations { id } } }")["account"]["organizations"]:
        chans = gql("query C($input: ChannelsInput!) { channels(input: $input) { id name service } }",
                    {"input": {"organizationId": org["id"]}})["channels"]
        found += [(org["id"], c) for c in chans if c["service"].lower() == "youtube"]
    if want:
        found = [f for f in found if f[1]["id"] == want]
    if len(found) != 1:
        sys.exit(f"Expected one YouTube channel in Buffer, found {len(found)}: "
                 + ", ".join(f"{c['name']} ({c['id']})" for _, c in found)
                 + ". Connect YouTube in Buffer, or set BUFFER_CHANNEL_ID.")
    return found[0][0], found[0][1]["id"]


def upload(path, org):
    b64 = lambda s: base64.b64encode(s.encode()).decode()
    with open(path, "rb") as f:
        body = f.read()
    asset = request(UPLOADS, body, {
        "Tus-Resumable": "1.0.0", "Content-Type": "application/offset+octet-stream",
        "Upload-Length": str(len(body)),
        "Upload-Metadata": f"filename {b64(os.path.basename(path))},organizationId {b64(org)}"})
    wait = 5
    while asset.get("status") == "processing" and wait <= 160:
        time.sleep(wait)
        wait *= 2
        edges = gql("query A($input: AssetsInput!) { assets(input: $input) { edges { node { id status } } } }",
                    {"input": {"organizationId": org, "ids": [asset["id"]]}})["assets"]["edges"]
        asset = edges[0]["node"] if edges else asset
    if asset.get("status") != "ready":
        sys.exit(f"Buffer could not process {path}: {asset.get('status')}")
    return asset["id"]


def due_times(n, now):
    """Today's slots; a slot that has already passed becomes a time shortly after now."""
    out = []
    for i in range(n):
        slot = now.replace(hour=SLOTS[i], minute=0, second=0, microsecond=0)
        earliest = now + dt.timedelta(minutes=10) if not out else out[-1] + dt.timedelta(hours=2)
        out.append(max(slot, earliest))
    return out


def post_input(meta, channel, asset, due, privacy, kids):
    title = " ".join(meta["title"].split())
    if not title or len(title) > 100:
        sys.exit(f"Title must be 1 to 100 characters: {title!r}")
    inp = {"channelId": channel, "text": meta["description"].strip()[:5000],
           "schedulingType": "automatic", "mode": "customScheduled" if due else "shareNow",
           "needsApproval": False, "assets": [{"video": {"id": asset}}],
           "metadata": {"youtube": {"title": title, "categoryId": CATEGORY, "privacy": privacy,
                                    "madeForKids": kids, "type": "short"}}}
    if due:
        inp["dueAt"] = due.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    return inp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--only", default="")
    ap.add_argument("--now", action="store_true")
    ap.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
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
    for i in todo[MAX_POSTS:]:
        print(f"::warning::{i} not scheduled: over the {MAX_POSTS} posts a day of Buffer's free plan")
    todo = todo[:MAX_POSTS]
    if not todo:
        print("Nothing new to schedule.")
        return

    org, channel = ("org", "channel") if a.dry_run else find_channel()
    dues = [None] * len(todo) if a.now else due_times(len(todo), dt.datetime.now(TZ))
    for vid, due in zip(todo, dues):
        with open(os.path.join(a.dir, vid + ".json"), encoding="utf-8") as f:
            meta = json.load(f)
        inp = post_input(meta, channel, "asset", due, a.privacy, answer == "yes")
        if a.dry_run:
            print(json.dumps(inp, indent=1, ensure_ascii=False))
            continue
        inp["assets"][0]["video"]["id"] = upload(os.path.join(a.dir, vid + ".mp4"), org)
        res = gql(CREATE, {"input": inp})["createPost"]
        if not res.get("post"):
            sys.exit(f"Buffer refused {vid}: {res.get('message')}")
        record[vid] = {"post": res["post"]["id"], "due": inp.get("dueAt", "now"), "privacy": a.privacy}
        with open(record_path, "w") as f:   # saved after every post, so a later failure can't cause a repeat
            json.dump(record, f, indent=1)
        print(f"Scheduled {vid} for {due.strftime('%Y-%m-%d %H:%M') if due else 'now'} ({a.privacy})")


if __name__ == "__main__":
    main()
