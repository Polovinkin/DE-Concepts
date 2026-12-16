# Data Engineering Concepts — podcast website

Static website for the Data Engineering Concepts podcast — the first purely educational podcast about the field of DE in English.

## Project structure

- `data/episodes.json` — single source of truth for all episodes (title, date, duration, custom short summary, and direct platform links).
- `src/index.html` & `src/episodes.html` — HTML templates for the home page (latest 5 episodes) and `/episodes/` archive page.
- `build.py` — zero-dependency Python 3 static site generator. Builds `dist/index.html`, `dist/episodes/index.html`, and `dist/sitemap.xml`, and automatically updates `?v=` cache-busting hashes for `styles.css` and `script.js`.
- `sync_rss.py` — optional local helper that pulls newly published episodes from the Anchor RSS feed + Apple Podcasts API into `data/episodes.json` (without overwriting existing summaries or links) and runs `build.py`.
- `dist/` — built static site output served by Cloudflare Pages.

## Adding or editing episodes

1. **Automatically pull a new episode from RSS** (optional):
   ```bash
   python3 sync_rss.py
   ```
   Then open `data/episodes.json`, polish the short `summary` (1–2 sentences), and optionally add a `youtube` link.
2. **Or edit `data/episodes.json` directly** (even in the GitHub web UI). Any platform link left empty (`""`) is simply hidden on the episode card.
3. **Rebuild locally** (optional if Cloudflare Pages auto-build is enabled):
   ```bash
   python3 build.py
   ```

## Local preview

```bash
python3 build.py
python3 -m http.server 8000 --bind localhost --directory dist
```

Open [http://localhost:8000](http://localhost:8000) and [http://localhost:8000/episodes/](http://localhost:8000/episodes/).

## Automatic deploys on Cloudflare Pages

In **Cloudflare Pages → Settings → Builds & deployments → Build configuration**, set:
- **Build command**: `python3 build.py`
- **Build output directory**: `dist`

With this set, every push (including editing `data/episodes.json` directly on GitHub) automatically rebuilds and deploys the site with zero external dependencies.
