#!/usr/bin/env python3
"""Collect GitHub + addon data for indpriyanshuraj.github.io.

Writes src/data/site.json. Uses the `gh` CLI for authentication so the same
script works locally and on GitHub Actions (gh is preinstalled there).

    python scripts/collect.py            # full run
    python scripts/collect.py --fast     # skip per-repo commit walks
"""
from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "data" / "site.json"
EXTERNAL = ROOT / "data" / "external.json"

ACCOUNTS = {
    "main": "indpriyanshuraj",
    "bot": "indpriyanshuraj-bot",
}
BOT_LOGIN = ACCOUNTS["bot"]
WINDOW_DAYS = 366


def gh(path: str):
    """GET an api path via the gh CLI and return parsed JSON."""
    res = subprocess.run(
        ["gh", "api", path], capture_output=True, text=True, check=False
    )
    if res.returncode != 0:
        return None
    if not res.stdout.strip():
        return None
    try:
        return json.loads(res.stdout)
    except json.JSONDecodeError:
        return None


def graphql(query: str, **variables):
    args = ["gh", "api", "graphql", "-f", f"query={query}"]
    for key, value in variables.items():
        args += ["-F", f"{key}={value}"]
    res = subprocess.run(args, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        sys.stderr.write(res.stderr)
        return None
    try:
        return json.loads(res.stdout).get("data")
    except json.JSONDecodeError:
        return None


CONTRIB_QUERY = """
query($login:String!, $from:DateTime!, $to:DateTime!) {
  user(login:$login) {
    contributionsCollection(from:$from, to:$to) {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { firstDay contributionDays { date contributionCount } }
      }
      pullRequestContributions(first:100) {
        nodes { occurredAt pullRequest { number title url state merged repository { nameWithOwner } } }
      }
      issueContributions(first:100) {
        nodes { occurredAt issue { number title url state repository { nameWithOwner } } }
      }
      pullRequestReviewContributions(first:100) {
        nodes { occurredAt pullRequest { number title url repository { nameWithOwner } } }
      }
    }
    repositoriesContributedTo(first:100, contributionTypes:[COMMIT, PULL_REQUEST, ISSUE, PULL_REQUEST_REVIEW], includeUserRepositories:true) {
      totalCount
      nodes { nameWithOwner isFork stargazerCount primaryLanguage { name } }
    }
  }
}
"""


def iso_week(d: date) -> str:
    year, week, _ = d.isocalendar()
    return f"{year}-W{week:02d}"


def repo_commits(full_name: str, login: str, since: str, limit: int = 100):
    """Commits authored by `login` in `full_name` since `since`."""
    rows = []
    page = 1
    while len(rows) < limit:
        batch = gh(
            f"repos/{full_name}/commits?author={login}&since={since}"
            f"&per_page=100&page={page}"
        )
        if not batch:
            break
        for c in batch:
            commit = c.get("commit", {})
            author = commit.get("author") or {}
            msg = (commit.get("message") or "").splitlines()[0].strip()
            rows.append(
                {
                    "sha": c.get("sha", "")[:7],
                    "date": author.get("date"),
                    "message": msg,
                    "url": c.get("html_url"),
                }
            )
        if len(batch) < 100:
            break
        page += 1
    return rows


def collect_account(role: str, login: str, since_dt: datetime, fast: bool):
    print(f"[collect] {login}", file=sys.stderr)
    profile = gh(f"users/{login}") or {}
    repos = gh(f"users/{login}/repos?per_page=100&sort=pushed") or []

    contrib = graphql(
        CONTRIB_QUERY,
        login=login,
        **{
            "from": since_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "to": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
    )
    user = (contrib or {}).get("user") or {}
    cc = user.get("contributionsCollection") or {}
    contributed = (user.get("repositoriesContributedTo") or {}).get("nodes") or []

    items = []
    for node in (cc.get("pullRequestContributions") or {}).get("nodes") or []:
        pr = node.get("pullRequest") or {}
        items.append(
            {
                "date": node.get("occurredAt"),
                "type": "pr",
                "repo": (pr.get("repository") or {}).get("nameWithOwner"),
                "title": pr.get("title"),
                "url": pr.get("url"),
                "meta": "merged" if pr.get("merged") else (pr.get("state") or "").lower(),
                "number": pr.get("number"),
            }
        )
    for node in (cc.get("issueContributions") or {}).get("nodes") or []:
        issue = node.get("issue") or {}
        items.append(
            {
                "date": node.get("occurredAt"),
                "type": "issue",
                "repo": (issue.get("repository") or {}).get("nameWithOwner"),
                "title": issue.get("title"),
                "url": issue.get("url"),
                "meta": (issue.get("state") or "").lower(),
                "number": issue.get("number"),
            }
        )
    for node in (cc.get("pullRequestReviewContributions") or {}).get("nodes") or []:
        pr = node.get("pullRequest") or {}
        items.append(
            {
                "date": node.get("occurredAt"),
                "type": "review",
                "repo": (pr.get("repository") or {}).get("nameWithOwner"),
                "title": pr.get("title"),
                "url": pr.get("url"),
                "meta": "review",
                "number": pr.get("number"),
            }
        )

    if not fast:
        own = {r.get("full_name") for r in repos if r.get("full_name")}
        targets = list(own)
        for node in contributed:
            name = node.get("nameWithOwner")
            if name and name not in own:
                targets.append(name)
        targets = targets[:110]
        since = since_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

        def work(full):
            return full, repo_commits(full, login, since)

        with ThreadPoolExecutor(max_workers=6) as pool:
            for full, rows in pool.map(work, targets):
                for row in rows:
                    items.append(
                        {
                            "date": row["date"],
                            "type": "commit",
                            "repo": full,
                            "title": row["message"],
                            "url": row["url"],
                            "meta": row["sha"],
                            "number": None,
                        }
                    )

    for item in items:
        item["account"] = login
        item["source"] = login
        if item.get("repo"):
            item["org"] = item["repo"].split("/")[0]
    items = [i for i in items if i.get("date")]

    days = {}
    for week in (cc.get("contributionCalendar") or {}).get("weeks") or []:
        for day in week.get("contributionDays") or []:
            days[day["date"]] = day["contributionCount"]

    return {
        "role": role,
        "login": login,
        "profile": {
            "name": profile.get("name"),
            "bio": profile.get("bio"),
            "company": profile.get("company"),
            "blog": profile.get("blog"),
            "location": profile.get("location"),
            "followers": profile.get("followers"),
            "following": profile.get("following"),
            "public_repos": profile.get("public_repos"),
            "created_at": profile.get("created_at"),
            "hireable": profile.get("hireable"),
            "avatar": profile.get("avatar_url"),
            "html_url": profile.get("html_url"),
        },
        "repos": [
            {
                "name": r.get("name"),
                "full_name": r.get("full_name"),
                "description": r.get("description"),
                "url": r.get("html_url"),
                "homepage": r.get("homepage"),
                "language": r.get("language"),
                "stars": r.get("stargazers_count"),
                "forks": r.get("forks_count"),
                "fork": r.get("fork"),
                "archived": r.get("archived"),
                "topics": r.get("topics") or [],
                "pushed_at": r.get("pushed_at"),
                "created_at": r.get("created_at"),
                "size": r.get("size"),
                "license": (r.get("license") or {}).get("spdx_id"),
            }
            for r in repos
        ],
        "contributed_to": [
            {
                "name": node.get("nameWithOwner"),
                "stars": node.get("stargazerCount"),
                "language": (node.get("primaryLanguage") or {}).get("name"),
            }
            for node in contributed
        ],
        "totals": {
            "commits": cc.get("totalCommitContributions") or 0,
            "prs": cc.get("totalPullRequestContributions") or 0,
            "issues": cc.get("totalIssueContributions") or 0,
            "reviews": cc.get("totalPullRequestReviewContributions") or 0,
            "restricted": cc.get("restrictedContributionsCount") or 0,
            "contributions": (cc.get("contributionCalendar") or {}).get("totalContributions") or 0,
        },
        "calendar": days,
        "items": items,
    }


def open_items(login: str):
    """Open issues and pull requests across an account, via the search API."""
    rows = []
    for kind, qualifier in (("issue", "is:issue"), ("pr", "is:pull-request")):
        page = 1
        while page <= 5:
            batch = gh(
                f"search/issues?q=is:open+{qualifier}+user:{login}"
                f"&per_page=100&page={page}&sort=created&order=desc"
            )
            if not batch or not batch.get("items"):
                break
            for item in batch["items"]:
                repo = (item.get("repository_url") or "").replace(
                    "https://api.github.com/repos/", ""
                )
                rows.append(
                    {
                        "number": item.get("number"),
                        "title": item.get("title"),
                        "url": item.get("html_url"),
                        "repo": repo,
                        "created_at": item.get("created_at"),
                        "comments": item.get("comments"),
                        "kind": kind,
                        "labels": [label.get("name") for label in item.get("labels") or []],
                        "account": login,
                    }
                )
            if len(batch["items"]) < 100:
                break
            page += 1
    return rows


def main():
    fast = "--fast" in sys.argv
    now = datetime.now(timezone.utc)
    since_dt = now - timedelta(days=WINDOW_DAYS)

    accounts = {}
    for role, login in ACCOUNTS.items():
        accounts[role] = collect_account(role, login, since_dt, fast)

    items = []
    for role, data in accounts.items():
        for item in data.pop("items"):
            items.append(item)

    external = {"addons": [], "links": {}, "updated": None}
    if EXTERNAL.exists():
        external = json.loads(EXTERNAL.read_text())

    for addon in external.get("addons", []):
        for key in ("published", "updated"):
            if addon.get(key):
                items.append(
                    {
                        "date": addon[key],
                        "type": "release",
                        "repo": addon["name"],
                        "org": "addons",
                        "title": f"{addon['name']} — {addon.get('version', 'release')}",
                        "url": addon.get("curseforge"),
                        "meta": f"{addon.get('downloads', 0)} downloads",
                        "number": None,
                        "account": "indpriyanshuraj",
                        "source": "addons",
                    }
                )

    for item in items:
        d = item["date"][:10]
        item["day"] = d
        item["week"] = iso_week(date.fromisoformat(d))
        item["id"] = f"{item['source']}-{item['type']}-{d}-{abs(hash((item.get('url') or '', item.get('title') or ''))) % 10**8}"
    items.sort(key=lambda i: (i["day"], i["source"], i["type"]), reverse=True)

    calendar = {}
    for role, data in accounts.items():
        for day, count in data["calendar"].items():
            calendar.setdefault(day, {"date": day, "main": 0, "bot": 0})[role] = count
    for day in calendar.values():
        day["total"] = day["main"] + day["bot"]

    weeks = {}
    for item in items:
        w = weeks.setdefault(
            item["week"], {"week": item["week"], "count": 0, "by_source": {}, "by_type": {}, "days": set()}
        )
        w["count"] += 1
        w["by_source"][item["source"]] = w["by_source"].get(item["source"], 0) + 1
        w["by_type"][item["type"]] = w["by_type"].get(item["type"], 0) + 1
        w["days"].add(item["day"])
    for w in weeks.values():
        w["days"] = sorted(w["days"])
        w["start"] = w["days"][0]
        w["end"] = w["days"][-1]
    week_list = sorted(weeks.values(), key=lambda w: w["week"], reverse=True)

    open_rows = []
    for role, login in ACCOUNTS.items():
        open_rows.extend(open_items(login))
    open_rows.sort(key=lambda r: (r["repo"], r["kind"], -(r["number"] or 0)))

    all_repos = [r for d in accounts.values() for r in d["repos"]]
    combined = {
        "contributions": sum(d["totals"]["contributions"] for d in accounts.values()),
        "commits": sum(d["totals"]["commits"] for d in accounts.values()),
        "prs": sum(d["totals"]["prs"] for d in accounts.values()),
        "issues": sum(d["totals"]["issues"] for d in accounts.values()),
        "reviews": sum(d["totals"]["reviews"] for d in accounts.values()),
        "stars": sum(r["stars"] for r in all_repos),
        "repos": len(all_repos),
        "original": len([r for r in all_repos if not r["fork"]]),
        "forks": len([r for r in all_repos if r["fork"]]),
        "downloads": sum(a.get("downloads", 0) for a in external.get("addons", [])),
        "items": len(items),
    }

    languages = {}
    for repo in all_repos:
        if repo["language"]:
            languages[repo["language"]] = languages.get(repo["language"], 0) + 1

    payload = {
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "window_days": WINDOW_DAYS,
        "accounts": accounts,
        "external": external,
        "combined": combined,
        "languages": dict(sorted(languages.items(), key=lambda kv: -kv[1])),
        "calendar": sorted(calendar.values(), key=lambda d: d["date"]),
        "weeks": week_list,
        "open_items": open_rows,
        "items": items,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=1, sort_keys=False) + "\n")
    print(
        f"[collect] {len(items)} items, {len(week_list)} weeks, "
        f"{combined['contributions']} contributions -> {OUT.relative_to(ROOT)}",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
