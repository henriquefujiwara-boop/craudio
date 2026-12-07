#!/usr/bin/env python3
"""Find copyright-safe footage for each scene and write it into the script.

For each scene with a "media_query" and no "media", tries, in order:
  1. Wikimedia Commons videos   (public domain / CC0 / CC BY / CC BY-SA only, credited)
  2. NASA video library         (public domain; tried first when the scene has "nasa": true)
  3. Openverse photos           (CC0 / public domain only)
  4. Wikimedia Commons photos   (same licenses as 1)
Downloads to media/<id>/ and adds a credit line per file to "credits"
(make_short.py appends these to the YouTube description, which CC BY licenses require).

Usage: python3 fetch_media.py scripts/my_short.json [--photos-only]
"""
import html
import json
import os
import re
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "ShortsPipeline/0.3 (open-source educational video script; python-requests)"}
COMMONS = "https://commons.wikimedia.org/w/api.php"
OK_LICENSE = re.compile(r"^(public domain|pd\b|cc0|cc[ -]by( |-sa )?[\d.]+|cc by(-sa)?$)", re.I)
MAX_BYTES = 70 * 1024 * 1024
SPACEY = re.compile(r"\b(space|planet|nasa|moon|mars|venus|saturn|titan|star|galaxy|comet|rocket|orbit|astronaut|sun|asteroid|nebula)\b", re.I)


# Skip files whose title/categories hint at things we never want on a kids-friendly science channel.
SENSITIVE = re.compile(r"\b(war|wars|military|army|soldier|weapon|gun|bomb|missile|drug|drugs|fentanyl|heroin|cocaine|"
                       r"overdose|lethal|corpse|dead body|murder|killed|crime|police|protest|riot|nude|naked|blood|"
                       r"execution|terror|refugee|massacre|genocide|politic\w*|election|president|minister|ministre|governor|senator|mayor|"
                       r"barnstar|logo|icon|"
                       r"map highlighting|flag of|coat of arms)\b", re.I)
STOP = {"with", "from", "into", "over", "under", "the", "and", "for", "night", "long", "exposure", "macro", "close",
        "view", "photo", "image", "space", "from"}


def words(q):
    out = []
    for w in re.findall(r"[a-z0-9]+", q.lower()):
        if len(w) < 4 or w in STOP:
            continue
        out.append(w[:-1] if w.endswith("s") and len(w) > 4 else w)
    return out


def relevant(query, text):
    """True when the file looks on-topic: at least one key query word appears in its title or
    categories, and nothing in them is on the sensitive list. Free-text search on Commons and
    Openverse often returns files that only mention the word deep in a description."""
    text = (text or "").lower()
    if SENSITIVE.search(text):
        return False
    keys = words(query)
    return not keys or any(k in text for k in keys)


def strip(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def commons(query, kind, used):
    if commons_blocked():
        return None
    ft = "video" if kind == "video" else "bitmap"
    r = get(COMMONS, timeout=25, params={
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
        "gsrsearch": f"{query} filetype:{ft}", "gsrlimit": 15,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        **({"iiurlwidth": 1280} if kind == "image" else {})}).json()
    pages = sorted(r.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata", {})
        lic = strip(meta.get("LicenseShortName", {}).get("value"))
        url = ii.get("thumburl") if kind == "image" and ii.get("thumburl") else ii.get("url")
        if not url or url in used or not OK_LICENSE.match(lic):
            continue
        cats = strip(meta.get("Categories", {}).get("value"))
        if not relevant(query, p["title"].replace("File:", "") + " " + cats):
            continue
        if ii.get("size", 0) > MAX_BYTES:
            continue
        if kind == "image" and min(ii.get("width", 0), ii.get("height", 0)) < 700:
            continue
        author = strip(meta.get("Artist", {}).get("value")) or "Unknown author"
        title = p["title"].replace("File:", "")
        page = ii.get("descriptionurl", "")
        return url, f"{title} by {author[:80]}, {lic}, via Wikimedia Commons: {page}"
    return None


BORING = re.compile(r"(live|interview|briefing|conference|episode|webinar|talk|panel|q&a|update|tips|what's up|kennedy|ksc-)", re.I)


MOTION = re.compile(r"(animation|visualization|flyover|fly-over|time-?lapse|footage|b-roll|simulation|tour)", re.I)


_blocked_until = 0.0


def commons_blocked():
    return time.time() < _blocked_until


def get(url, **kw):
    """GET with a few short retries. Shared CI IPs often hit Wikimedia's 429 rate limit; when the
    retries run out, Wikimedia is skipped for a few minutes instead of stalling every scene."""
    global _blocked_until
    timeout = kw.pop("timeout", 30)
    wiki = "wikimedia.org" in url
    if wiki and commons_blocked():
        raise requests.HTTPError("Wikimedia rate-limited, skipping for now")
    for attempt in range(3):
        r = requests.get(url, headers=UA, timeout=timeout, **kw)
        if r.status_code not in (429, 503):
            return r
        wait = float(r.headers.get("Retry-After", 0) or 0) or 4 * (attempt + 1)
        time.sleep(min(wait, 10))
    if wiki:
        _blocked_until = time.time() + 90
        print("  Wikimedia keeps rate-limiting; pausing it for 90 seconds")
    r.raise_for_status()
    return r


def nasa(query, used, media_type):
    r = requests.get("https://images-api.nasa.gov/search", headers=UA, timeout=25,
                     params={"q": query, "media_type": media_type})
    r.raise_for_status()
    prefs = ("~large.jpg", "~medium.jpg", "~orig.jpg") if media_type == "image" else ("~mobile.mp4", "~small.mp4", "~medium.mp4")
    for item in r.json().get("collection", {}).get("items", [])[:10]:
        data = item.get("data", [{}])[0]
        title, nid = data.get("title", "NASA"), data.get("nasa_id")
        if nid in used or BORING.search(title) or BORING.search(nid or ""):
            continue  # skip talk shows, press events, launch-pad photos
        if not relevant(query, title + " " + " ".join(data.get("keywords") or [])):
            continue
        if media_type == "video" and not MOTION.search(title + " " + data.get("description", "")[:300]):
            continue  # only real visuals (animations, flyovers), not interviews
        try:
            assets = requests.get(item["href"], headers=UA, timeout=25).json()
        except Exception:
            continue
        for pref in prefs:
            hit = [a for a in assets if a.endswith(pref)]
            if hit:
                used.add(nid)
                return hit[0].replace("http://", "https://"), f"{title}, courtesy NASA (public domain): https://images.nasa.gov/details/{nid}"
    return None


def openverse(query, used):
    r = requests.get("https://api.openverse.org/v1/images/", headers=UA, timeout=25, params={
        "q": query, "license": "cc0,pdm", "size": "large", "page_size": 15})
    r.raise_for_status()
    for res in r.json().get("results", []):
        if res.get("url") in used or min(res.get("width") or 0, res.get("height") or 0) < 700:
            continue
        # Title only: Openverse tags are loose (e.g. "amber" as a color on unrelated objects).
        if not relevant(query, res.get("title") or ""):
            continue
        return res["url"], f"{res.get('title')} by {res.get('creator') or 'unknown'}, {res.get('license', '').upper()}: {res.get('foreign_landing_url')}"
    return None


def download(url, dest_base):
    ext = os.path.splitext(url.split("?")[0])[1].lower() or ".jpg"
    dest = dest_base + ext
    r = get(url, timeout=120)
    r.raise_for_status()
    with open(dest, "wb") as f:
        f.write(r.content)
    return dest


def main(path, photos_only=False):
    spec = json.load(open(path, encoding="utf-8"))
    folder = os.path.join(HERE, "media", spec["id"])
    os.makedirs(folder, exist_ok=True)
    credits = spec.setdefault("credits", [])
    used = set()
    # Keep one script from eating the whole render job: after the budget, use only fast sources.
    deadline = time.time() + float(os.environ.get("FETCH_BUDGET_SEC", 420))

    def fetch_scene(i, sc):
        q = sc["media_query"]
        space = sc.get("nasa") or SPACEY.search(q)
        tries = []
        if not photos_only:
            tries.append(lambda: commons(q, "video", used))
        if space:   # NASA photos are public domain and on-topic; videos are often talk shows
            tries.insert(0, lambda: nasa(q, used, "image"))
            if i % 3 == 1 and not photos_only:   # sprinkle some NASA motion footage in
                tries.insert(0, lambda: nasa(q, used, "video"))
        tries += [lambda: openverse(q, used), lambda: commons(q, "image", used)]
        if time.time() > deadline:
            print(f"  scene {i + 1}: time budget used up, skipping slow sources")
            tries = ([lambda: nasa(q, used, "image")] if space else []) + [lambda: openverse(q, used)]
        for t in tries:
            try:
                hit = t()
            except Exception as ex:
                code = getattr(getattr(ex, "response", None), "status_code", "")
                print(f"  scene {i + 1}: source error {type(ex).__name__} {code}")
                continue
            if not hit:
                continue
            url, credit = hit
            try:
                dest = download(url, os.path.join(folder, f"scene{i}"))
            except Exception as ex:
                code = getattr(getattr(ex, "response", None), "status_code", "")
                print(f"  scene {i + 1}: download failed {type(ex).__name__} {code} {url[:90]}")
                continue
            used.add(url)
            sc["media"] = os.path.relpath(dest, HERE).replace("\\", "/")
            if credit not in credits:
                credits.append(credit)
            print(f"scene {i + 1}: {credit[:110]}")
            save(path, spec)  # keep progress if the job's time limit stops us mid-way
            return

    todo = lambda: [(i, sc) for i, sc in enumerate(spec["scenes"]) if sc.get("media_query") and not sc.get("media")]
    # Up to 3 passes: when Wikimedia rate-limits us, wait out the pause and retry the scenes still
    # without footage, as long as the time budget allows.
    for n in range(3):
        if n:
            if not todo() or not commons_blocked():
                break
            wait = _blocked_until - time.time() + 1
            if time.time() + wait + 60 > deadline:
                break
            print(f"  waiting {wait:.0f}s for Wikimedia, then retrying {len(todo())} scenes")
            time.sleep(wait)
        for i, sc in todo():
            fetch_scene(i, sc)
    for i, sc in todo():
        print(f"scene {i + 1}: nothing safe found for '{sc['media_query']}', will use a generated card")
    # Extra shots: scenes may list more "media_queries" for fast cuts (Pip style). Fetched last,
    # only while the time budget lasts, into "media_extra".
    for i, sc in enumerate(spec["scenes"]):
        for k, q in enumerate(sc.get("media_queries", [])[:3]):
            if q == sc.get("media_query") or len(sc.get("media_extra", [])) > k:
                continue
            if time.time() > deadline:
                break
            tmp = {"media_query": q, "nasa": sc.get("nasa")}
            fetch_scene(100 + i * 10 + k, tmp)
            if tmp.get("media"):
                sc.setdefault("media_extra", []).append(tmp["media"])
                save(path, spec)
    save(path, spec)


def save(path, spec):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(spec, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1], "--photos-only" in sys.argv)
