#!/usr/bin/env python3
"""Generate the sitemap and the sitemap index.

    # main site, after `astro build`: pages sitemap + index with discovered siblings
    python scripts/render_sitemap.py --dist dist

    # a single-page site (the bot site)
    python scripts/render_sitemap.py --single https://indpriyanshuraj-bot.github.io/ --out sitemap.xml

The index (`sitemap.xml`) lists this site's own pages sitemap and every other
sitemap found on the accounts' GitHub Pages sites. If a sibling publishes a
sitemap *index*, its children are lifted into ours, because a sitemap index may
only point at url sets, not at other indexes.
"""
from __future__ import annotations

import argparse
import base64
import json
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "data" / "sitemaps.json"
NS = "http://www.sitemaps.org/schemas/sitemap/0.9"


def gh(path: str):
    res = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    if res.returncode != 0 or not res.stdout.strip():
        return None
    try:
        return json.loads(res.stdout)
    except json.JSONDecodeError:
        return None


def esc(value: str) -> str:
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def local_tag(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_sitemap(xml_text: str) -> tuple[str, list[str]]:
    """Return ("urlset"|"sitemapindex"|"unknown", [loc, ...])."""
    try:
        root = ET.fromstring(xml_text.encode("utf-8"))
    except ET.ParseError:
        return "unknown", []
    kind = local_tag(root.tag)
    locs = []
    for child in root:
        for node in child:
            if local_tag(node.tag) == "loc" and node.text:
                locs.append(node.text.strip())
    return kind, locs


def fetch_url(url: str, timeout: float = 6.0) -> str | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "sitemap-builder/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as response:
            if response.status != 200:
                return None
            return response.read().decode("utf-8", "replace")
    except Exception:
        return None


def repo_file_text(full_name: str, path: str) -> str | None:
    data = gh(f"repos/{full_name}/contents/{path}")
    if not isinstance(data, dict) or not data.get("content"):
        return None
    try:
        return base64.b64decode(data["content"]).decode("utf-8", "replace")
    except Exception:
        return None


def page_urls(dist: Path, base: str) -> list[tuple[str, str]]:
    """(loc, file) for every built page, 404 excluded."""
    base = base.rstrip("/")
    pages = []
    for html in sorted(dist.rglob("*.html")):
        rel = html.relative_to(dist).as_posix()
        if rel == "404.html":
            continue
        if rel.endswith("index.html"):
            path = rel[: -len("index.html")]
        else:
            path = rel
        pages.append((f"{base}/{path}", rel))
    return pages


def write_pages_sitemap(dist: Path, base: str, filename: str, lastmod: str) -> str:
    entries = []
    for loc, rel in page_urls(dist, base):
        priority = "1.0" if rel == "index.html" else ("0.7" if rel.startswith(("week/", "projects/")) else "0.6")
        changefreq = "weekly" if rel == "index.html" else "monthly"
        entries.append(
            f"  <url>\n    <loc>{esc(loc)}</loc>\n    <lastmod>{lastmod}</lastmod>\n"
            f"    <changefreq>{changefreq}</changefreq>\n    <priority>{priority}</priority>\n  </url>"
        )
    body = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="{NS}">\n' + "\n".join(entries) + "\n</urlset>\n"
    )
    (dist / filename).write_text(body)
    return f"{base.rstrip('/')}/{filename}"


def discover_sitemaps(config: dict, base: str, verbose: bool = False) -> list[str]:
    """Find sitemaps on sibling GitHub Pages sites. Returns absolute sitemap URLs."""
    cfg = config.get("discover") or {}
    base_norm = base.rstrip("/") + "/"
    found: list[str] = []
    seen: set[str] = set()

    def add(url: str, xml_text: str | None) -> None:
        url = url.strip()
        if not url or url in seen or url.startswith(base_norm) or url == base_norm.rstrip("/"):
            return
        if not xml_text:
            return
        kind, locs = parse_sitemap(xml_text)
        if kind == "urlset":
            seen.add(url)
            found.append(url)
        elif kind == "sitemapindex":
            # a sitemap index may only point at url sets: lift the children
            for child in locs:
                if child not in seen and not child.startswith(base_norm):
                    seen.add(child)
                    found.append(child)

    for login in cfg.get("accounts") or []:
        repos = gh(f"users/{login}/repos?per_page=100") or []
        for repo in repos:
            full = repo.get("full_name")
            if not full:
                continue
            pages = gh(f"repos/{full}/pages")
            if not isinstance(pages, dict) or not pages.get("html_url"):
                continue
            site = pages["html_url"].rstrip("/") + "/"
            if site == base_norm:
                continue

            # 1. sitemap files committed in the repository
            for path in cfg.get("repo_paths") or []:
                text = repo_file_text(full, path)
                if not text:
                    continue
                url = site + path.rsplit("/", 1)[-1]
                add(url, text)

            # 2. sitemap served by the site (covers build-time generated ones)
            if cfg.get("probe", True):
                for path in cfg.get("url_paths") or []:
                    url = site + path
                    if url in seen:
                        continue
                    text = fetch_url(url)
                    if text:
                        add(url, text)

    if verbose:
        print(f"  discovered {len(found)} external sitemap(s)", file=sys.stderr)
    return found


def write_index(target: Path, base: str, own_sitemap: str, external: list[str], lastmod: str) -> None:
    entries = [own_sitemap] + external
    body = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<sitemapindex xmlns="{NS}">',
    ]
    for loc in entries:
        body.append(f"  <sitemap>\n    <loc>{esc(loc)}</loc>\n    <lastmod>{lastmod}</lastmod>\n  </sitemap>")
    body.append("</sitemapindex>")
    target.write_text("\n".join(body) + "\n")


def write_single(target: Path, url: str, lastmod: str) -> None:
    target.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="{NS}">\n'
        f"  <url>\n    <loc>{esc(url)}</loc>\n    <lastmod>{lastmod}</lastmod>\n"
        f"    <changefreq>monthly</changefreq>\n    <priority>1.0</priority>\n  </url>\n"
        "</urlset>\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dist", help="built site directory (main site mode)")
    parser.add_argument("--single", help="URL of a one-page site (single mode)")
    parser.add_argument("--out", default="sitemap.xml")
    parser.add_argument("--base", default=None)
    parser.add_argument("--no-discover", action="store_true")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    config = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
    lastmod = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    if args.single:
        target = Path(args.out)
        if not target.is_absolute():
            target = Path.cwd() / target
        write_single(target, args.single, lastmod)
        print(f"sitemap -> {target} (1 url)")
        return

    if not args.dist:
        raise SystemExit("pass --dist <dir> or --single <url>")

    dist = Path(args.dist)
    base = args.base or config.get("base") or "https://example.github.io"
    own = write_pages_sitemap(dist, base, config.get("pages_sitemap", "sitemap-pages.xml"), lastmod)
    print(f"pages sitemap -> {dist / config.get('pages_sitemap', 'sitemap-pages.xml')}")

    external: list[str] = list(config.get("extra") or [])
    if not args.no_discover:
        external += discover_sitemaps(config, base, verbose=args.verbose)
    exclude = set(config.get("exclude") or [])
    external = [url for url in external if url not in exclude]

    write_index(dist / config.get("index", "sitemap.xml"), base, own, external, lastmod)
    print(f"index -> {dist / config.get('index', 'sitemap.xml')} ({1 + len(external)} sitemaps)")
    for url in external:
        print(f"  + {url}")


if __name__ == "__main__":
    main()
