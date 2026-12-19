#!/usr/bin/env python3
"""Render the machine account's profile README and its website.

    python scripts/render_bot.py --out <dir> --target profile|site [--site-root <path>]

Both outputs are generated from src/data/site.json, so the bot's profile and site
stay in step with the main site and never need hand-editing.
"""
from __future__ import annotations

import argparse
import html
import json
import re
from datetime import date
from pathlib import Path

BOT = "indpriyanshuraj-bot"
MAIN = "indpriyanshuraj"
MAIN_SITE = "https://indpriyanshuraj.github.io"
BOT_SITE = "https://indpriyanshuraj-bot.github.io"
MAIN_PROFILE = "https://github.com/indpriyanshuraj"
BOT_PROFILE = f"https://github.com/{BOT}"

BG = "#0a0b0d"
SURFACE = "#12151a"
SURFACE2 = "#171b21"
LINE = "rgba(255,255,255,0.08)"
TEXT = "#eceff3"
TEXT2 = "#b3bcc8"
MUTED = "#8b95a3"
DIM = "#616b78"
ACCENT = "#22d3ee"
MONO = 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def load(site_root: Path):
    data = json.loads((site_root / "src/data/site.json").read_text())
    bot = data["accounts"]["bot"]
    items = [i for i in data["items"] if i["source"] == BOT]
    return data, bot, items


def parse_social(path: Path):
    if not path.exists():
        return []
    links = []
    for block in re.split(r"^##\s+", path.read_text(), flags=re.M)[1:]:
        lines = block.splitlines()
        name = lines[0].strip()
        body = "\n".join(lines[1:])
        link = re.search(r"\[([^\]]+)\]\(([^)\s]+)\)", body)
        icon = re.search(r"<svg[\s\S]*?</svg>", body)
        if not (name and link and icon):
            continue
        links.append(
            {
                "name": name,
                "url": link.group(2),
                "slug": re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"),
                "icon": " ".join(icon.group(0).split()),
            }
        )
    return links


def render_profile(out: Path, data, bot, items, social):
    generated = data["generated_at"][:10]
    recent = items[:5]
    recent_lines = "\n".join(
        f"| `{i['day']}` | {i['type']} | [{i['title'][:70]}]({i['url']}) |" for i in recent
    )
    social_row = " · ".join(
        f'[{link["name"]}]({link["url"]})' for link in social if link["url"].startswith("http")
    )
    readme = f"""# {BOT}

Machine account for automation on [{MAIN}]({MAIN_PROFILE})'s repositories.

<div align="center">

[**what it does**](#what-it-does) · [**activity**](#activity) · [**bot site**]({BOT_SITE}) · [**main site**]({MAIN_SITE}) · [**main profile**]({MAIN_PROFILE})

</div>

> Not a person. This account does not read or reply to messages. Anything that needs a human
> belongs at [{MAIN}]({MAIN_PROFILE}).

## What it does

- CI and build checks on the repositories it has been added to
- Dependency and release chores
- Pull-request review and housekeeping commits
- Weekly regeneration of the contribution log on [{MAIN}]({MAIN_PROFILE}) and of this profile

## Activity

| | last 12 months |
|---|---|
| contributions | **{bot['totals']['contributions']}** |
| commits | {bot['totals']['commits']} |
| pull requests | {bot['totals']['prs']} |
| reviews | {bot['totals']['reviews']} |
| issues | {bot['totals']['issues']} |
| public repositories | {len(bot['repos'])} |
| account created | {bot['profile']['created_at'][:10]} |

### Latest

| date | type | item |
|---|---|---|
{recent_lines}

Full history, filterable by source: [{MAIN_SITE}/contributions/?source={BOT}]({MAIN_SITE}/contributions/?source={BOT})

## Where to go

| | |
|---|---|
| **Main account** | [{MAIN}]({MAIN_PROFILE}) — everything that is built |
| **Contribution log** | [{MAIN_SITE}]({MAIN_SITE}) — every commit, PR, review, issue and release, both accounts |
| **Bot website** | [{BOT_SITE}]({BOT_SITE}) — this account's own page |
| **Bot activity** | [{MAIN_SITE}/bot]({MAIN_SITE}/bot/) |

<div align="center">

{social_row}

</div>

<sub>Generated from the GitHub API by a weekly workflow — last build {generated}. This README and the bot website are rendered from the same data file, so they never disagree.</sub>
"""
    (out / "README.md").write_text(readme)
    print(f"rendered bot profile -> {out / 'README.md'}")


def render_site(out: Path, data, bot, items, social):
    generated = data["generated_at"][:10]
    recent = items[:12]
    week = data["weeks"][0]
    bot_week = week["by_source"].get(BOT, 0)
    repos = sorted({i["repo"] for i in items if i["repo"]})
    nav_links = [
        (MAIN_SITE, "main site"),
        (f"{MAIN_SITE}/contributions/", "log"),
        (MAIN_PROFILE, "main profile"),
        (BOT_PROFILE, "this profile"),
    ]
    social_html = "\n".join(
        f'<a class="social" href="{esc(link["url"])}"><span class="ico">{link["icon"]}</span>{esc(link["name"])}</a>'
        for link in social
    )
    rows = "\n".join(
        f"""<li>
          <span class="tag {i['type']}">{i['type']}</span>
          <a href="{esc(i['url'] or '#')}">{esc(i['title'])}</a>
          <span class="meta">{esc(i['day'])} · {esc(i['repo'] or '')}</span>
        </li>"""
        for i in recent
    )
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<title>{BOT} — machine account</title>
<meta name="description" content="Machine account for automation on {MAIN}'s repositories: CI, dependency and release chores, pull-request review." />
<meta name="theme-color" content="{BG}" />
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Crect width='24' height='24' rx='6' fill='%230a0b0d'/%3E%3Ccircle cx='12' cy='12' r='4' fill='{ACCENT.replace('#', '%23')}'/%3E%3C/svg%3E" />
<style>
  :root {{
    --bg: {BG}; --surface: {SURFACE}; --surface-2: {SURFACE2};
    --line: {LINE}; --text: {TEXT}; --text-2: {TEXT2};
    --muted: {MUTED}; --dim: {DIM}; --a: {ACCENT};
    --mono: {MONO}; --sans: {SANS};
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; background: var(--bg); color: var(--text);
    font: 16px/1.6 var(--sans); -webkit-font-smoothing: antialiased;
  }}
  a {{ color: inherit; text-decoration: none; }}
  a:hover {{ color: var(--a); }}
  :focus-visible {{ outline: 2px solid var(--a); outline-offset: 3px; border-radius: 6px; }}
  .wrap {{ max-width: 880px; margin: 0 auto; padding: 0 16px; }}
  @media (min-width: 720px) {{ .wrap {{ padding: 0 28px; }} }}
  header {{
    position: sticky; top: 0; z-index: 20; backdrop-filter: blur(14px);
    background: color-mix(in srgb, var(--bg) 82%, transparent);
    border-bottom: 1px solid var(--line);
  }}
  header .wrap {{ display: flex; align-items: center; gap: 14px; min-height: 56px; }}
  .brand {{ display: inline-flex; align-items: center; gap: 8px; font: 600 13px/1 var(--mono); white-space: nowrap; flex: 0 0 auto; }}
  .brand i {{ width: 8px; flex: 0 0 auto; height: 8px; border-radius: 50%; background: var(--a); box-shadow: 0 0 0 3px rgba(34,211,238,0.15); }}
  nav {{ display: flex; gap: 2px; margin-left: auto; overflow-x: auto; scrollbar-width: none; }}
  nav::-webkit-scrollbar {{ display: none; }}
  nav a {{ font: 500 13px/1 var(--mono); color: var(--muted); padding: 9px 10px; border-radius: 8px; white-space: nowrap; }}
  nav a:hover {{ color: var(--text); background: var(--surface); }}
  section {{ padding: 30px 0; border-top: 1px solid var(--line); }}
  section:first-of-type {{ border-top: 0; padding-top: 34px; }}
  @media (min-width: 720px) {{ section {{ padding: 42px 0; }} }}
  .eyebrow {{
    display: flex; align-items: center; gap: 10px; margin: 0 0 16px;
    font: 600 11px/1 var(--mono); letter-spacing: 0.12em; text-transform: uppercase; color: var(--a);
  }}
  .eyebrow::after {{ content: ""; flex: 1 1 40px; height: 1px; background: linear-gradient(90deg, rgba(34,211,238,0.32), transparent); }}
  h1 {{ margin: 0 0 10px; font-size: clamp(30px, 8vw, 44px); line-height: 1.12; letter-spacing: -0.025em; }}
  h2 {{ margin: 0 0 10px; font-size: clamp(19px, 4.6vw, 22px); letter-spacing: -0.02em; }}
  p {{ margin: 0 0 14px; }}
  .lede {{ color: var(--text-2); max-width: 62ch; }}
  .grid {{ display: grid; gap: 10px; grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  @media (min-width: 900px) {{ .grid {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }} }}
  .stat {{ background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 14px 15px; }}
  .stat .n {{ font: 650 clamp(21px, 6vw, 26px)/1.05 var(--mono); letter-spacing: -0.035em; font-variant-numeric: tabular-nums; }}
  .stat .k {{ margin-top: 7px; font: 500 10.5px/1.2 var(--mono); letter-spacing: 0.09em; text-transform: uppercase; color: var(--dim); }}
  .stat.lead {{ border-color: rgba(34,211,238,0.3); background: linear-gradient(180deg, rgba(34,211,238,0.12), transparent 70%), var(--surface); }}
  .stat.lead .n {{ color: var(--a); }}
  .card {{ background: var(--surface); border: 1px solid var(--line); border-radius: 14px; padding: 18px; }}
  @media (min-width: 720px) {{ .card {{ padding: 22px 24px; }} }}
  ul.items {{ list-style: none; margin: 0; padding: 0; }}
  ul.items li {{ display: grid; grid-template-columns: 1fr; gap: 4px; padding: 11px 0; border-top: 1px solid var(--line); }}
  @media (min-width: 640px) {{ ul.items li {{ grid-template-columns: 66px minmax(0, 1fr); gap: 12px; align-items: baseline; }} }}
  .meta {{ display: block; font: 500 11.5px/1.5 var(--mono); color: var(--dim); }}
  @media (min-width: 640px) {{ .meta {{ display: inline; margin-left: 8px; }} }}
  .tag {{
    display: inline-block; padding: 4px 7px; border-radius: 5px; border: 1px solid rgba(255,255,255,0.13);
    background: #0e1013; color: var(--muted); font: 600 10px/1 var(--mono); letter-spacing: 0.06em; text-transform: uppercase;
  }}
  .tag.commit {{ color: #6aa6ff; border-color: rgba(106,166,255,0.3); }}
  .tag.pr {{ color: #4ade80; border-color: rgba(74,222,128,0.3); }}
  .tag.issue {{ color: #f87171; border-color: rgba(248,113,113,0.3); }}
  .tag.review {{ color: #a78bfa; border-color: rgba(167,139,250,0.3); }}
  .social-row {{ display: flex; flex-wrap: wrap; gap: 8px; }}
  .social {{
    display: inline-flex; align-items: center; gap: 9px; min-height: 42px; padding: 9px 14px 9px 12px;
    border-radius: 999px; border: 1px solid rgba(255,255,255,0.13); background: var(--surface);
    color: var(--text-2); font: 500 13px/1 var(--mono);
  }}
  .social:hover {{ color: var(--text); border-color: rgba(34,211,238,0.32); background: var(--surface-2); }}
  .social .ico {{ display: inline-flex; width: 18px; height: 18px; color: var(--a); }}
  .social .ico svg {{ width: 18px; height: 18px; display: block; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
  td {{ padding: 9px 8px; border-bottom: 1px solid var(--line); }}
  td:last-child {{ text-align: right; font-family: var(--mono); }}
  tr:last-child td {{ border-bottom: 0; }}
  footer {{ border-top: 1px solid var(--line); padding: 26px 0 44px; color: var(--dim); font-size: 12px; font-family: var(--mono); }}
</style>
</head>
<body>
<header>
  <div class="wrap">
    <a class="brand" href="/"><i></i>{BOT}</a>
    <nav aria-label="Sections">
      {"".join(f'<a href="{esc(url)}">{esc(label)}</a>' for url, label in nav_links)}
    </nav>
  </div>
</header>

<main class="wrap">
  <section>
    <p class="eyebrow">Machine account</p>
    <h1>{BOT}</h1>
    <p class="lede">
      Automation for <a href="{MAIN_PROFILE}">{MAIN}</a>'s repositories: CI, dependency and release
      chores, pull-request review. Not a person — it does not read or reply to messages.
    </p>
  </section>

  <section>
    <p class="eyebrow">Last 12 months</p>
    <div class="grid">
      <div class="stat lead"><div class="n">{bot['totals']['contributions']}</div><div class="k">contributions</div></div>
      <div class="stat"><div class="n">{bot['totals']['commits']}</div><div class="k">commits</div></div>
      <div class="stat"><div class="n">{bot['totals']['prs']}</div><div class="k">pull requests</div></div>
      <div class="stat"><div class="n">{bot['totals']['reviews']}</div><div class="k">reviews</div></div>
    </div>
    <div class="card" style="margin-top:10px">
      <table>
        <tr><td>this week ({esc(week['week'])})</td><td>{bot_week}</td></tr>
        <tr><td>repositories touched</td><td>{len(repos)}</td></tr>
        <tr><td>public repositories</td><td>{len(bot['repos'])}</td></tr>
        <tr><td>account created</td><td>{bot['profile']['created_at'][:10]}</td></tr>
      </table>
    </div>
  </section>

  <section>
    <p class="eyebrow">Recent activity</p>
    <div class="card">
      <ul class="items">
        {rows}
      </ul>
      <p style="margin:16px 0 0;font:500 13px/1 var(--mono)">
        <a href="{MAIN_SITE}/contributions/?source={BOT}">All {len(items)} items in the log →</a>
      </p>
    </div>
  </section>

  <section>
    <p class="eyebrow">Where to go</p>
    <div class="social-row">
      {social_html}
    </div>
  </section>
</main>

<footer>
  <div class="wrap">
    generated {generated} · data from the GitHub API · rebuilt weekly ·
    <a href="{MAIN_SITE}/data/index.json">json</a>
  </div>
</footer>
</body>
</html>
"""
    (out / "index.html").write_text(page)
    print(f"rendered bot site -> {out / 'index.html'}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--target", choices=["profile", "site"], required=True)
    parser.add_argument("--site-root", default=str(Path(__file__).resolve().parent.parent))
    args = parser.parse_args()

    site_root = Path(args.site_root).resolve()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    data, bot, items = load(site_root)
    social = parse_social(site_root / "data" / "social.md")

    if args.target == "profile":
        render_profile(out, data, bot, items, social)
    else:
        render_site(out, data, bot, items, social)


if __name__ == "__main__":
    main()
