#!/usr/bin/env python3
"""Collect today's trending topic candidates from free, keyless sources.

Writes topics_<date>.json with candidates ranked roughly by interest.
Sources: Google Trends daily RSS, Wikipedia most-read, and science/space RSS feeds.
Needs internet. Untested from the build machine (its network blocks these sites).

Usage: python3 topics.py [--geo US] [--out topics/]
"""
import argparse
import datetime as dt
import json
import os

import feedparser
import requests

UA = {"User-Agent": "shorts-topic-picker/0.1"}
FEEDS = {
    "dailygalaxy": "https://dailygalaxy.com/feed/",
    "sciencedaily": "https://www.sciencedaily.com/rss/top/science.xml",
    "livescience": "https://www.livescience.com/feeds/all",
    "space": "https://www.space.com/feeds/all",
}
SKIP_WORDS = ("dies", "dead", "killed", "shooting", "election", "trump", "war", "attack", "lawsuit", "arrest")


def google_trends(geo):
    f = feedparser.parse(f"https://trends.google.com/trending/rss?geo={geo}")
    return [{"source": "google_trends", "title": e.title,
             "traffic": e.get("ht_approx_traffic"), "link": e.get("ht_news_item_url", e.get("link"))}
            for e in f.entries]


def wikipedia_most_read():
    day = dt.date.today() - dt.timedelta(days=1)
    url = f"https://api.wikimedia.org/feed/v1/wikipedia/en/featured/{day:%Y/%m/%d}"
    data = requests.get(url, headers=UA, timeout=20).json()
    out = []
    for a in data.get("mostread", {}).get("articles", [])[:40]:
        out.append({"source": "wikipedia", "title": a.get("normalizedtitle"),
                    "views": a.get("views"), "summary": a.get("extract", "")[:300],
                    "link": a.get("content_urls", {}).get("desktop", {}).get("page")})
    return out


def feeds():
    out = []
    for name, url in FEEDS.items():
        for e in feedparser.parse(url).entries[:15]:
            out.append({"source": name, "title": e.title,
                        "summary": (e.get("summary") or "")[:300], "link": e.link})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--geo", default="US")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "topics"))
    a = ap.parse_args()
    cands = []
    for fn in (lambda: google_trends(a.geo), wikipedia_most_read, feeds):
        try:
            cands += fn()
        except Exception as ex:  # one dead source should not stop the run
            print("source failed:", ex)
    cands = [c for c in cands if c.get("title") and not any(w in c["title"].lower() for w in SKIP_WORDS)]
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, f"topics_{dt.date.today()}.json")
    json.dump(cands, open(path, "w"), indent=2, ensure_ascii=False)
    print(f"{len(cands)} candidates -> {path}")


if __name__ == "__main__":
    main()
