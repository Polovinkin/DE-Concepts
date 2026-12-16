#!/usr/bin/env python3
"""Pull new episodes from Anchor RSS and Apple Podcasts into data/episodes.json.

Existing episodes keep their custom summaries and links; only missing Apple or
Spotify links are backfilled, and newly published episodes are prepended.
"""

from __future__ import annotations

import html
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

from build import build

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "data" / "episodes.json"
RSS_URL = "https://anchor.fm/s/116db53dc/podcast/rss"
APPLE_LOOKUP_URL = (
    "https://itunes.apple.com/lookup?id=6808897527&media=podcast&entity=podcastEpisode&limit=100"
)
NS = {"itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd"}


def fetch_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "DEConceptsSiteSync/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read()


def clean_apple_url(url: str) -> str:
    parsed = urllib.parse.urlsplit(url)
    query = [
        (k, v)
        for k, v in urllib.parse.parse_qsl(parsed.query)
        if k != "uo"
    ]
    return urllib.parse.urlunsplit(
        (parsed.scheme, parsed.netloc, parsed.path, urllib.parse.urlencode(query), "")
    )


def fetch_apple_links() -> dict[str, str]:
    try:
        payload = json.loads(fetch_bytes(APPLE_LOOKUP_URL).decode("utf-8"))
    except Exception as exc:
        print(f"Warning: could not fetch Apple Podcasts links: {exc}")
        return {}
    links: dict[str, str] = {}
    for item in payload.get("results", []):
        if item.get("wrapperType") != "podcastEpisode":
            continue
        guid = (item.get("episodeGuid") or "").strip()
        url = (item.get("trackViewUrl") or "").strip()
        if guid and url:
            links[guid] = clean_apple_url(url)
    return links


def clean_summary(raw_html: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw_html)
    text = html.unescape(re.sub(r"\s+", " ", text)).strip()
    if len(text) > 220:
        cut = text[:217].rsplit(" ", 1)[0]
        return f"{cut}..."
    return text


def sync() -> None:
    existing = json.loads(DATA_FILE.read_text(encoding="utf-8")) if DATA_FILE.exists() else []
    by_guid = {ep.get("guid"): ep for ep in existing if ep.get("guid")}

    apple_links = fetch_apple_links()
    rss_root = ET.fromstring(fetch_bytes(RSS_URL))

    added = 0
    updated = 0
    for item in rss_root.findall("./channel/item"):
        guid = (item.findtext("guid") or "").strip()
        title = (item.findtext("title") or "").strip()
        pub_raw = (item.findtext("pubDate") or "").strip()
        date_iso = parsedate_to_datetime(pub_raw).strftime("%Y-%m-%d") if pub_raw else ""
        duration = (item.findtext("itunes:duration", namespaces=NS) or "").strip()
        spotify_link = (item.findtext("link") or "").strip()
        apple_link = apple_links.get(guid, "")

        if guid in by_guid:
            ep = by_guid[guid]
            links = ep.setdefault("links", {})
            if apple_link and not links.get("apple"):
                links["apple"] = apple_link
                updated += 1
            if spotify_link and not links.get("spotify"):
                links["spotify"] = spotify_link
                updated += 1
            continue

        new_ep = {
            "guid": guid,
            "title": title,
            "date": date_iso,
            "duration": duration,
            "summary": clean_summary(item.findtext("description") or ""),
            "links": {
                "apple": apple_link,
                "spotify": spotify_link,
                "youtube": "",
            },
        }
        existing.append(new_ep)
        by_guid[guid] = new_ep
        added += 1

    existing.sort(key=lambda ep: ep["date"], reverse=True)
    DATA_FILE.write_text(
        json.dumps(existing, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Sync complete: {added} added, {updated} link(s) backfilled. Total: {len(existing)}")
    build()


if __name__ == "__main__":
    sync()
