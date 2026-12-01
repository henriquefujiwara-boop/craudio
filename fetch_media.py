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

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "ShortsPipeline/0.3 (open-source educational video script; python-requests)"}
COMMONS = "https://commons.wikimedia.org/w/api.php"
OK_LICENSE = re.compile(r"^(public domain|pd\b|cc0|cc[ -]by( |-sa )?[\d.]+|cc by(-sa)?$)", re.I)
MAX_BYTES = 70 * 1024 * 1024
SPACEY = re.compile(r"\b(space|planet|nasa|moon|mars|venus|saturn|titan|star|galaxy|comet|rocket|orbit|astronaut|sun|asteroid|nebula)\b", re.I)


def strip(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def commons(query, kind, used):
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


def get(url, **kw):
    """GET with polite retries: shared CI IPs often hit Wikimedia's 429 rate limit."""
    import time
    for attempt in range(5):
        r = requests.get(url, headers=UA, timeout=kw.pop("timeout", 30), **kw)
        if r.status_code not in (429, 503):
            return r
        wait = float(r.headers.get("Retry-After", 0) or 0) or 5 * (attempt + 1)
        time.sleep(min(wait, 30))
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
    for i, sc in enumerate(spec["scenes"]):
        q = sc.get("media_query")
        if sc.get("media") or not q:
            continue
        space = sc.get("nasa") or SPACEY.search(q)
        tries = []
        if not photos_only:
            tries.append(lambda: commons(q, "video", used))
        if space:   # NASA photos are public domain and on-topic; videos are often talk shows
            tries.insert(0, lambda: nasa(q, used, "image"))
            if i % 3 == 1 and not photos_only:   # sprinkle some NASA motion footage in
                tries.insert(0, lambda: nasa(q, used, "video"))
        tries += [lambda: openverse(q, used), lambda: commons(q, "image", used)]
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
            break
        else:
            print(f"scene {i + 1}: nothing safe found for '{q}', will use a generated card")
    json.dump(spec, open(path, "w", encoding="utf-8"), indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1], "--photos-only" in sys.argv)
