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
UA = {"User-Agent": "free-shorts-pipeline/0.2 (personal, non-commercial script)"}
COMMONS = "https://commons.wikimedia.org/w/api.php"
OK_LICENSE = re.compile(r"^(public domain|pd\b|cc0|cc[ -]by( |-sa )?[\d.]+|cc by(-sa)?$)", re.I)
MAX_BYTES = 70 * 1024 * 1024
SPACEY = re.compile(r"\b(space|planet|nasa|moon|mars|venus|saturn|titan|star|galaxy|comet|rocket|orbit|astronaut|sun|asteroid|nebula)\b", re.I)


def strip(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def commons(query, kind, used):
    ft = "video" if kind == "video" else "bitmap"
    r = requests.get(COMMONS, headers=UA, timeout=25, params={
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
        "gsrsearch": f"{query} filetype:{ft}", "gsrlimit": 15,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata"}).json()
    pages = sorted(r.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata", {})
        lic = strip(meta.get("LicenseShortName", {}).get("value"))
        url = ii.get("url")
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


def nasa(query, used):
    r = requests.get("https://images-api.nasa.gov/search", headers=UA, timeout=25,
                     params={"q": query, "media_type": "video"}).json()
    for item in r.get("collection", {}).get("items", [])[:8]:
        try:
            assets = requests.get(item["href"], headers=UA, timeout=25).json()
        except Exception:
            continue
        for pref in ("~mobile.mp4", "~small.mp4", "~medium.mp4"):
            hit = [a for a in assets if a.endswith(pref)]
            if hit and hit[0] not in used:
                title = item.get("data", [{}])[0].get("title", "NASA video")
                return hit[0].replace("http://", "https://"), f"{title}, courtesy NASA (public domain): https://images.nasa.gov"
    return None


def openverse(query, used):
    r = requests.get("https://api.openverse.org/v1/images/", headers=UA, timeout=25, params={
        "q": query, "license": "cc0,pdm", "size": "large", "page_size": 15}).json()
    for res in r.get("results", []):
        if res.get("url") in used or min(res.get("width") or 0, res.get("height") or 0) < 700:
            continue
        return res["url"], f"{res.get('title')} by {res.get('creator') or 'unknown'}, {res.get('license', '').upper()}: {res.get('foreign_landing_url')}"
    return None


def download(url, dest_base):
    ext = os.path.splitext(url.split("?")[0])[1].lower() or ".jpg"
    dest = dest_base + ext
    with requests.get(url, headers=UA, timeout=120, stream=True) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(1 << 16):
                f.write(chunk)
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
        tries = []
        if not photos_only:
            if sc.get("nasa") or SPACEY.search(q):
                tries.append(lambda: nasa(q, used))
            tries.append(lambda: commons(q, "video", used))
        tries += [lambda: openverse(q, used), lambda: commons(q, "image", used)]
        for t in tries:
            try:
                hit = t()
            except Exception as ex:
                print(f"  scene {i + 1}: source error {type(ex).__name__}")
                continue
            if not hit:
                continue
            url, credit = hit
            try:
                dest = download(url, os.path.join(folder, f"scene{i}"))
            except Exception as ex:
                print(f"  scene {i + 1}: download failed {type(ex).__name__}")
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
