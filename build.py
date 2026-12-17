#!/usr/bin/env python3
"""Static site generator for Data Engineering Concepts podcast website.

Uses only the Python 3 standard library so it runs cleanly both locally
and in Cloudflare Pages builds (`Build command: python3 build.py`).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "data" / "episodes.json"
SRC_DIR = ROOT / "src"
DIST_DIR = ROOT / "dist"

HOME_EPISODE_LIMIT = 5
SITE_URL = "https://deconcepts.com"

PLATFORM_CONFIG = [
    (
        "apple",
        "Apple Podcasts",
        (
            '<svg class="episode-link-icon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
            '<path d="M12 2a10 10 0 0 0-3.54 19.35c.26-.88.62-2.07.75-2.6a7.3 7.3 0 1 1 5.58 0'
            'c.13.53.49 1.72.75 2.6A10 10 0 0 0 12 2zm0 4.3a5.7 5.7 0 0 0-3.68 10.05'
            'c.16-.58.36-1.26.47-1.69a4.1 4.1 0 1 1 6.42 0c.11.43.31 1.11.47 1.69'
            'A5.7 5.7 0 0 0 12 6.3zm0 3.7a2.1 2.1 0 1 0 0 4.2 2.1 2.1 0 0 0 0-4.2z'
            'm0 5.3c-1.28 0-2.18.92-1.97 2.26l.66 3.72c.13.72.64 1.22 1.31 1.22'
            's1.18-.5 1.31-1.22l.66-3.72c.21-1.34-.69-2.26-1.97-2.26z"/>'
            "</svg>"
        ),
    ),
    (
        "spotify",
        "Spotify",
        (
            '<svg class="episode-link-icon" viewBox="-2 -2 28 28" fill="currentColor" aria-hidden="true">'
            '<path d="M12 0C5.4 0 0 5.4 0 12s5.4 12 12 12 12-5.4 12-12S18.66 0 12 0z'
            'm5.521 17.34c-.24.359-.66.48-1.021.24-2.82-1.74-6.36-2.101-10.561-1.141'
            '-.418.122-.779-.179-.899-.539-.12-.421.18-.78.54-.9 4.56-1.021 8.52-.6 11.64 1.32'
            '.42.18.479.659.301 1.02zm1.44-3.3c-.301.42-.841.6-1.262.3'
            '-3.239-1.98-8.159-2.58-11.939-1.38-.479.12-1.02-.12-1.14-.6-.12-.48.12-1.021.6-1.141'
            'C9.6 9.9 15 10.561 18.72 12.84c.361.181.54.78.241 1.2zm.12-3.36'
            'C15.24 8.4 8.82 8.16 5.16 9.301c-.6.179-1.2-.181-1.38-.721-.18-.601.18-1.2.72-1.381'
            ' 4.26-1.26 11.28-1.02 15.72 1.621.539.3.719 1.02.419 1.56-.299.421-1.02.599-1.559.3z"/>'
            "</svg>"
        ),
    ),
    (
        "youtube",
        "YouTube",
        (
            '<svg class="episode-link-icon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
            '<path d="M21.58 7.19a2.51 2.51 0 0 0-1.77-1.77C18.25 5 12 5 12 5s-6.25 0-7.81.42'
            'A2.51 2.51 0 0 0 2.42 7.19 26.2 26.2 0 0 0 2 12a26.2 26.2 0 0 0 .42 4.81'
            ' 2.51 2.51 0 0 0 1.77 1.77C5.75 19 12 19 12 19s6.25 0 7.81-.42'
            'a2.51 2.51 0 0 0 1.77-1.77A26.2 26.2 0 0 0 22 12a26.2 26.2 0 0 0-.42-4.81z'
            'M10 15V9l5.2 3L10 15z"/>'
            "</svg>"
        ),
    ),
]


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def format_date(iso_date: str) -> str:
    parsed = dt.date.fromisoformat(iso_date)
    return f"{parsed.strftime('%b')} {parsed.day}, {parsed.year}"


def format_duration(raw: str) -> str:
    raw = raw.strip()
    if ":" not in raw:
        return raw
    parts = [int(p) for p in raw.split(":")]
    if len(parts) == 3:
        hours, minutes, _seconds = parts
    elif len(parts) == 2:
        hours, minutes = 0, parts[0]
    else:
        return raw
    if hours:
        return f"{hours} hr {minutes} min"
    return f"{minutes} min"


def format_iso_duration(raw: str) -> str | None:
    raw = raw.strip()
    if ":" not in raw:
        return None
    parts = [int(p) for p in raw.split(":")]
    if len(parts) == 3:
        hours, minutes, seconds = parts
    elif len(parts) == 2:
        hours, minutes, seconds = 0, parts[0], parts[1]
    else:
        return None
    out = "PT"
    if hours:
        out += f"{hours}H"
    if minutes:
        out += f"{minutes}M"
    if seconds or out == "PT":
        out += f"{seconds}S"
    return out


def assign_episode_labels(episodes: list[dict]) -> list[tuple[dict, str, int | None]]:
    """Return episodes (newest-first) paired with display label and numeric episode number."""
    chronological = sorted(episodes, key=lambda ep: ep["date"])
    counter = 0
    labeled_by_id: dict[int, tuple[str, int | None]] = {}
    for ep in chronological:
        if ep.get("pilot"):
            labeled_by_id[id(ep)] = ("Pilot", 0)
        elif ep.get("number") is not None:
            raw = ep["number"]
            if isinstance(raw, int):
                labeled_by_id[id(ep)] = (f"#{raw}", raw)
            else:
                labeled_by_id[id(ep)] = (str(raw), None)
        else:
            counter += 1
            labeled_by_id[id(ep)] = (f"#{counter}", counter)

    newest_first = list(reversed(chronological))
    return [(ep, *labeled_by_id[id(ep)]) for ep in newest_first]


def render_episode_card(episode: dict, number_label: str) -> str:
    title = html.escape(episode["title"].strip())
    summary = html.escape(episode.get("summary", "").strip())
    iso_date = episode["date"].strip()
    date_label = html.escape(format_date(iso_date))
    duration_label = html.escape(format_duration(episode.get("duration", "")))
    safe_number = html.escape(number_label)
    links = episode.get("links") or {}

    link_items: list[str] = []
    for key, label, icon_svg in PLATFORM_CONFIG:
        url = (links.get(key) or "").strip()
        if not url:
            continue
        safe_url = html.escape(url, quote=True)
        aria = html.escape(f"Listen to {episode['title'].strip()} on {label}", quote=True)
        link_items.append(
            f'                <a class="episode-link episode-link-{key}" '
            f'href="{safe_url}" target="_blank" rel="noopener noreferrer" aria-label="{aria}">'
            f"{icon_svg}<span>{label}</span></a>"
        )

    links_block = ""
    if link_items:
        links_block = (
            '\n              <div class="episode-links">\n'
            + "\n".join(link_items)
            + "\n              </div>"
        )

    summary_block = f'\n              <p class="episode-summary">{summary}</p>' if summary else ""

    return (
        '          <article class="episode-card">\n'
        '            <p class="episode-meta">\n'
        f'              <time class="episode-date" datetime="{html.escape(iso_date, quote=True)}">{date_label}</time>\n'
        '              <span class="episode-badges">\n'
        f'                <span class="episode-number">{safe_number}</span>\n'
        f'                <span class="episode-duration">{duration_label}<span class="episode-duration-suffix"> long</span></span>\n'
        "              </span>\n"
        "            </p>\n"
        '            <div class="episode-content">\n'
        f"              <h3>{title}</h3>"
        f"{summary_block}"
        f"{links_block}\n"
        "            </div>\n"
        "          </article>"
    )


def build_episodes_jsonld(labeled_episodes: list[tuple[dict, str, int | None]]) -> str:
    item_list = []
    for idx, (ep, _label, ep_num) in enumerate(labeled_episodes, start=1):
        links = ep.get("links") or {}
        primary_url = (links.get("apple") or links.get("spotify") or links.get("youtube") or f"{SITE_URL}/episodes/").strip()
        entry: dict = {
            "@type": "PodcastEpisode",
            "position": idx,
            "name": ep["title"].strip(),
            "datePublished": ep["date"].strip(),
            "description": ep.get("summary", "").strip(),
            "url": primary_url,
            "partOfSeries": {"@id": f"{SITE_URL}/#podcast"},
        }
        if ep_num is not None and ep_num > 0:
            entry["episodeNumber"] = ep_num
        iso_dur = format_iso_duration(ep.get("duration", ""))
        if iso_dur:
            entry["timeRequired"] = iso_dur
        item_list.append(entry)

    payload = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "All Episodes — Data Engineering Concepts",
        "url": f"{SITE_URL}/episodes/",
        "isPartOf": {"@id": f"{SITE_URL}/#website"},
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(labeled_episodes),
            "itemListElement": item_list,
        },
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def build_sitemap(latest_date: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<urlset\n"
        '  xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '  xmlns:image="http://www.google.com/schemas/sitemap-image/1.1"\n'
        ">\n"
        "  <url>\n"
        f"    <loc>{SITE_URL}/</loc>\n"
        f"    <lastmod>{latest_date}</lastmod>\n"
        "    <image:image>\n"
        f"      <image:loc>{SITE_URL}/assets/cover.webp</image:loc>\n"
        "    </image:image>\n"
        "  </url>\n"
        "  <url>\n"
        f"    <loc>{SITE_URL}/episodes/</loc>\n"
        f"    <lastmod>{latest_date}</lastmod>\n"
        "  </url>\n"
        "</urlset>\n"
    )


def render_template(template_text: str, replacements: dict[str, str]) -> str:
    output = template_text
    for key, value in replacements.items():
        output = output.replace(f"{{{{{key}}}}}", value)
    return output


def build() -> None:
    episodes = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    labeled_episodes = assign_episode_labels(episodes)

    css_version = file_hash(DIST_DIR / "styles.css")
    js_version = file_hash(DIST_DIR / "script.js")

    latest_html = "\n".join(
        render_episode_card(ep, label)
        for ep, label, _num in labeled_episodes[:HOME_EPISODE_LIMIT]
    )
    all_html = "\n".join(
        render_episode_card(ep, label)
        for ep, label, _num in labeled_episodes
    )
    episodes_jsonld = build_episodes_jsonld(labeled_episodes)

    common = {
        "CSS_VERSION": css_version,
        "JS_VERSION": js_version,
        "EPISODE_COUNT": str(len(labeled_episodes)),
    }

    home_template = (SRC_DIR / "index.html").read_text(encoding="utf-8")
    home_html = render_template(
        home_template,
        {
            **common,
            "LATEST_EPISODES": latest_html,
        },
    )
    (DIST_DIR / "index.html").write_text(home_html, encoding="utf-8")

    episodes_dir = DIST_DIR / "episodes"
    episodes_dir.mkdir(parents=True, exist_ok=True)
    episodes_template = (SRC_DIR / "episodes.html").read_text(encoding="utf-8")
    episodes_html = render_template(
        episodes_template,
        {
            **common,
            "ALL_EPISODES": all_html,
            "EPISODES_JSONLD": episodes_jsonld,
        },
    )
    (episodes_dir / "index.html").write_text(episodes_html, encoding="utf-8")

    latest_date = labeled_episodes[0][0]["date"] if labeled_episodes else dt.date.today().isoformat()
    (DIST_DIR / "sitemap.xml").write_text(build_sitemap(latest_date), encoding="utf-8")

    print(
        f"Built {len(labeled_episodes)} episodes "
        f"(home: {min(len(labeled_episodes), HOME_EPISODE_LIMIT)}, archive: {len(labeled_episodes)}) "
        f"[css={css_version}, js={js_version}]"
    )


if __name__ == "__main__":
    build()
