#!/usr/bin/env python3
"""Render the profile README and its SVG cards from src/data/site.json.

    python scripts/render_profile.py <output-dir>

Writes header.svg, stats.svg, heatmap.svg, latest.svg, stack.svg and README.md.
Everything is drawn from the collected data — no third-party badge services.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://indpriyanshuraj.github.io"
REPO = "https://github.com/indpriyanshuraj"

BG = "#0a0b0d"
PANEL = "#12151a"
LINE = "#23272e"
TEXT = "#eceff3"
MUTED = "#8b95a3"
DIM = "#616b78"
ACCENT = "#6aa6ff"
BOT = "#22d3ee"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
W = 880


def esc(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


NOISE = (
    "vibe cod", "not recommend", "don't use in production", "not for production",
    "may have many bugs", "made by ai", "made with ai", "using ai", "experimental project",
)


def clean(text: str) -> str:
    if not text:
        return ""
    import re
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", " ".join(text.split()))]
    kept = [s for s in sentences if not any(noise in s.lower() for noise in NOISE)]
    return " ".join(kept).strip()


def clip(text: str, limit: int) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def parse_social(path: Path):
    """Read data/social.md: `## Name` blocks with one markdown link and one <svg>."""
    if not path.exists():
        return []
    text = path.read_text()
    links = []
    for block in re.split(r"^##\s+", text, flags=re.M)[1:]:
        lines = block.splitlines()
        name = lines[0].strip()
        body = "\n".join(lines[1:])
        link = re.search(r"\[([^\]]+)\]\(([^)\s]+)\)", body)
        icon = re.search(r"<svg[\s\S]*?</svg>", body)
        if not (name and link and icon):
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        links.append(
            {
                "name": name,
                "url": link.group(2),
                "label": link.group(1),
                "slug": slug,
                "icon": " ".join(icon.group(0).split()),
            }
        )
    return links


ICON_TINT = "#9aa4b2"


def write_icons(links, out_dir: Path):
    """Write one standalone SVG per link, with currentColor resolved for <img> use."""
    icons = out_dir / "assets" / "icons"
    icons.mkdir(parents=True, exist_ok=True)
    for link in links:
        svg = link["icon"].replace("currentColor", ICON_TINT)
        if 'xmlns=' not in svg:
            svg = svg.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
        (icons / f"{link['slug']}.svg").write_text(svg + "\n")
    return len(links)


def card(height: int, body: str, title: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-label="{esc(title)}">
  <rect x="0.5" y="0.5" width="{W - 1}" height="{height - 1}" rx="14" fill="{BG}" stroke="{LINE}"/>
{body}
</svg>
"""


def label(x: int, y: int, text: str, size: int = 11, fill: str = DIM, spacing: str = "0.14em") -> str:
    return (
        f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" font-weight="600" '
        f'fill="{fill}" letter-spacing="{spacing}">{esc(text.upper())}</text>'
    )


def header(data) -> str:
    main = data["accounts"]["main"]["profile"]
    combined = data["combined"]
    updated = data["generated_at"][:10]
    body = f"""  <rect x="1" y="1" width="{W - 2}" height="4" fill="{ACCENT}" rx="2"/>
  {label(34, 44, 'Minecraft bedrock tooling · termux · india')}
  <text x="34" y="92" font-family="{SANS}" font-size="40" font-weight="700" fill="{TEXT}" letter-spacing="-1">Priyanshu Raj</text>
  <text x="34" y="122" font-family="{MONO}" font-size="13" fill="{MUTED}">github.com/indpriyanshuraj · indpriyanshuraj.github.io</text>
  <text x="{W - 34}" y="44" text-anchor="end" font-family="{MONO}" font-size="11" font-weight="600" fill="{ACCENT}" letter-spacing="0.1em">OPEN TO WORK</text>
  <text x="{W - 34}" y="92" text-anchor="end" font-family="{MONO}" font-size="12" fill="{MUTED}">{combined['contributions']} contributions / 12mo</text>
  <text x="{W - 34}" y="112" text-anchor="end" font-family="{MONO}" font-size="12" fill="{DIM}">{combined['repos']} repos · {combined['stars']} stars · {combined['downloads']:,} downloads</text>
  <text x="{W - 34}" y="132" text-anchor="end" font-family="{MONO}" font-size="11" fill="{DIM}">updated {updated}</text>"""
    return card(150, body, "Priyanshu Raj — header")


def stats(data) -> str:
    c = data["combined"]
    cells = [
        ("contributions", c["contributions"]),
        ("commits", c["commits"]),
        ("pull requests", c["prs"]),
        ("reviews", c["reviews"]),
        ("stars", c["stars"]),
        ("downloads", c["downloads"]),
    ]
    width = (W - 40) / len(cells)
    body = []
    for i, (key, value) in enumerate(cells):
        x = 20 + i * width
        if i:
            body.append(f'<line x1="{x:.0f}" y1="18" x2="{x:.0f}" y2="86" stroke="{LINE}"/>')
        colour = ACCENT if i == 0 else TEXT
        body.append(
            f'<text x="{x + width / 2:.0f}" y="52" text-anchor="middle" font-family="{MONO}" '
            f'font-size="26" font-weight="700" fill="{colour}" letter-spacing="-1">{value:,}</text>'
        )
        body.append(
            f'<text x="{x + width / 2:.0f}" y="74" text-anchor="middle" font-family="{MONO}" '
            f'font-size="10" font-weight="600" fill="{DIM}" letter-spacing="0.1em">{key.upper()}</text>'
        )
    return card(104, "\n  ".join(body), "Contribution counters")


def heatmap(data) -> str:
    days = {d["date"]: d["total"] for d in data["calendar"]}
    ordered = sorted(days)
    if not ordered:
        return card(80, "", "Contribution heatmap")
    first = date.fromisoformat(ordered[0])
    last = date.fromisoformat(ordered[-1])
    start = date.fromordinal(first.toordinal() - (first.weekday() + 1) % 7)
    pitch, size = 14, 10
    top, left = 44, 24
    cols = []
    cursor = start
    col_index = 0
    while cursor <= last:
        for row in range(7):
            key = cursor.isoformat()
            total = days.get(key, 0)
            if cursor > last:
                fill = "none"
            elif total == 0:
                fill = "#171c22"
            elif total <= 2:
                fill = "#1f5136"
            elif total <= 5:
                fill = "#2a7a4f"
            elif total <= 9:
                fill = "#3aa96b"
            else:
                fill = "#4ade80"
            cols.append(
                f'<rect x="{left + col_index * pitch}" y="{top + row * pitch}" width="{size}" '
                f'height="{size}" rx="2" fill="{fill}"/>'
            )
            cursor = date.fromordinal(cursor.toordinal() + 1)
        col_index += 1

    months = []
    seen_months = set()
    for key in ordered:
        day = date.fromisoformat(key)
        stamp = day.strftime("%Y-%m")
        if day.day <= 7 and stamp not in seen_months:
            seen_months.add(stamp)
            week_start = date.fromordinal(day.toordinal() - (day.weekday() + 1) % 7)
            offset = (week_start - start).days // 7
            months.append(
                f'<text x="{left + offset * pitch}" y="{top - 8}" font-family="{MONO}" '
                f'font-size="10" fill="{DIM}">{day.strftime("%b")}</text>'
            )

    height = top + 7 * pitch + 26
    body = label(left, 26, "last 12 months · both accounts")
    body += "\n  " + "\n  ".join(months)
    body += "\n  " + "\n  ".join(cols)
    body += (
        f'\n  <text x="{W - 24}" y="{height - 10}" text-anchor="end" font-family="{MONO}" '
        f'font-size="10" fill="{DIM}">less</text>'
    )
    for i, fill in enumerate(["#171c22", "#1f5136", "#2a7a4f", "#3aa96b", "#4ade80"]):
        body += (
            f'\n  <rect x="{W - 80 + i * 13}" y="{height - 20}" width="10" height="10" rx="2" fill="{fill}"/>'
        )
    return card(height, body, "Contribution heatmap")


def latest(data) -> str:
    rows = [i for i in data["items"] if i["type"] == "commit"][:5]
    lines = []
    y = 52
    for item in rows:
        repo = (item.get("repo") or "").split("/")[-1]
        lines.append(
            f'<text x="26" y="{y}" font-family="{MONO}" font-size="11" fill="#4ade80">{(item["meta"] or "")[:7]}</text>'
            f'<text x="96" y="{y}" font-family="{MONO}" font-size="12" fill="{TEXT}">{esc(clip(item["title"], 48))}</text>'
            f'<text x="500" y="{y}" font-family="{MONO}" font-size="11" fill="{DIM}">{esc(clip(repo, 26))}</text>'
            f'<text x="{W - 26}" y="{y}" text-anchor="end" font-family="{MONO}" font-size="11" fill="{DIM}">{item["day"]}</text>'
        )
        y += 26
    height = 34 + 26 * max(len(rows), 1) + 14
    body = (
        f'  <rect x="1" y="1" width="{W - 2}" height="28" rx="13" fill="#07090b"/>'
        f'<circle cx="22" cy="15" r="4" fill="#3f2a2a"/><circle cx="38" cy="15" r="4" fill="#3f3a24"/>'
        f'<circle cx="54" cy="15" r="4" fill="#24402c"/>'
        f'<text x="{W / 2:.0f}" y="19" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{DIM}">~/indpriyanshuraj — last commits</text>\n  '
        + "\n  ".join(lines)
    )
    return card(height, body, "Latest commits")


LANG_COLORS = {
    "C++": "#f34b7d", "C": "#555555", "Java": "#b07219", "Rust": "#dea584",
    "Python": "#3572a5", "TypeScript": "#3178c6", "JavaScript": "#f1e05a",
    "Shell": "#89e051", "HTML": "#e34c26", "Astro": "#ff5a03", "Kotlin": "#a97bff",
}


def stack(data) -> str:
    langs = list(data["languages"].items())[:6]
    total = sum(data["languages"].values()) or 1
    rows = []
    y = 46
    for name, count in langs:
        width = max(int((count / total) * 560), 6)
        rows.append(
            f'<text x="26" y="{y}" font-family="{MONO}" font-size="12" fill="{TEXT}">{esc(name)}</text>'
            f'<rect x="150" y="{y - 10}" width="560" height="8" rx="4" fill="#161f2a"/>'
            f'<rect x="150" y="{y - 10}" width="{width}" height="8" rx="4" fill="{LANG_COLORS.get(name, ACCENT)}"/>'
            f'<text x="{W - 26}" y="{y}" text-anchor="end" font-family="{MONO}" font-size="11" fill="{DIM}">{count}</text>'
        )
        y += 24
    height = y + 8
    body = label(26, 26, "stack · repos by primary language") + "\n  " + "\n  ".join(rows)
    return card(height, body, "Language stack")


def readme(data) -> str:
    main = data["accounts"]["main"]
    bot = data["accounts"]["bot"]
    c = data["combined"]
    addons = data["external"]["addons"]
    weeks = data["weeks"]
    this_week = weeks[0]
    updated = data["generated_at"][:10]

    repo_index = {r["name"]: r for r in main["repos"]}
    featured_names = ["LeviLamroid", "Playback", "LeviLaunchroid", "BedrockTools", "Kryth", "Nexil"]
    featured_file = ROOT / "data" / "featured.json"
    if featured_file.exists():
        featured_names = json.loads(featured_file.read_text()).get("repos", featured_names)
    featured = []
    for name in featured_names:
        repo = repo_index.get(name)
        if not repo or not repo.get("description"):
            continue
        blurb = clean(repo["description"])
        featured.append(
            f"- **[`{name}`]({repo['url']})** — {clip(blurb, 138)} "
            f"`{repo['language'] or 'mixed'}` · {repo['stars']}★"
        )
        if len(featured) == 4:
            break

    social_links = parse_social(ROOT / "data" / "social.md")
    social_row = " · ".join(
        f'<a href="{link["url"]}"><img src="./assets/icons/{link["slug"]}.svg" width="15" height="15" '
        f'alt="" /> {link["name"]}</a>'
        for link in social_links
    )
    email = next((link for link in social_links if link["url"].startswith("mailto:")), None)

    addon_lines = []
    for addon in addons:
        addon_lines.append(
            f"- **[{addon['name']}]({addon['curseforge']})** — {addon['summary']} "
            f"[CurseForge]({addon['curseforge']}) · [MCPEDL]({addon['mcpedl']}) · `{addon['downloads']} downloads`"
        )

    week_sources = " · ".join(
        f"{src} {count}" for src, count in sorted(this_week["by_source"].items(), key=lambda kv: -kv[1])
    )

    return f"""<div align="center">

<img src="./assets/header.svg" alt="Priyanshu Raj — Minecraft Bedrock tooling, Termux, India" width="880" />

<a href="{SITE}/contributions/"><img src="./assets/stats.svg" alt="Contribution counters" width="880" /></a>

<a href="{SITE}/"><img src="./assets/heatmap.svg" alt="Contribution heatmap, last 12 months" width="880" /></a>

</div>

I build Minecraft Bedrock addons, native mods and the tooling around them — on an Android phone
through Termux, with C++, Java, Rust, TypeScript and Python. Every commit, pull request, review,
issue and addon release from both of my accounts is logged, filterable, at
**[indpriyanshuraj.github.io]({SITE})**.

<div align="center">

[**contribution log**]({SITE}/contributions/) · [**projects**]({SITE}/projects/) · [**addons**]({SITE}/addons/) · [**setup**]({SITE}/uses/) · [**atom feed**]({SITE}/atom.xml)

</div>

## This week · {this_week['week']}

`{this_week['count']} contributions` — {week_sources} · [open the week]({SITE}/week/{this_week['week']}/)

## Projects

{chr(10).join(featured)}

## Addons

{chr(10).join(addon_lines)}

<sub>CurseForge has no public API without a key and MCPEDL has none, so download counts are read by hand — last checked {data['external']['downloads_as_of']}.</sub>

## Both accounts

| | [`indpriyanshuraj`]({REPO}) | [`indpriyanshuraj-bot`](https://github.com/indpriyanshuraj-bot) |
|---|---|---|
| role | everything I build | CI, dependency and release chores, PR review |
| contributions (12mo) | {main['totals']['contributions']} | {bot['totals']['contributions']} |
| commits | {main['totals']['commits']} | {bot['totals']['commits']} |
| pull requests | {main['totals']['prs']} | {bot['totals']['prs']} |
| reviews | {main['totals']['reviews']} | {bot['totals']['reviews']} |
| public repos | {len(main['repos'])} | {len(bot['repos'])} |

<sub>The bot is a machine account — it does not read messages. Anything that needs a human belongs here. [What it does →]({SITE}/bot/)</sub>

## Stack

<div align="center">

<img src="./assets/stack.svg" alt="Languages by repository count" width="880" />

</div>

`C++` · `Java` · `C` · `Rust` · `Python` · `TypeScript` · `Shell` — plus Termux, git, clang, CMake and the Bedrock Script API.

## Latest commits

<div align="center">

<a href="{SITE}/contributions/"><img src="./assets/latest.svg" alt="Latest commits" width="880" /></a>

</div>

## Elsewhere

<p align="center">
{social_row}
</p>

<p align="center">
<sub>Built from <span class="mono">data/social.md</span> — {len(social_links)} links{", contact " + email["url"].replace("mailto:", "") if email else ""}.</sub>
</p>

<sub>README and every card above are generated from the GitHub API by a weekly workflow — {c['items']} items logged, last updated {updated}.</sub>
"""


def main() -> None:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "build" / "profile")
    assets = out / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    data = json.loads((ROOT / "src/data/site.json").read_text())

    (assets / "header.svg").write_text(header(data))
    (assets / "stats.svg").write_text(stats(data))
    (assets / "heatmap.svg").write_text(heatmap(data))
    (assets / "latest.svg").write_text(latest(data))
    (assets / "stack.svg").write_text(stack(data))
    (out / "README.md").write_text(readme(data))
    written = write_icons(parse_social(ROOT / "data" / "social.md"), out)
    print(f"rendered profile -> {out} ({written} icons)")


if __name__ == "__main__":
    main()
