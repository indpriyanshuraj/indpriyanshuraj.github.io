#!/usr/bin/env python3
"""Commit the collected data with a GitHub-signed commit.

Uses GraphQL createCommitOnBranch so the commit is signed by GitHub, and adds
the standard trailers (co-authors + sign-off from the bot account).

    python scripts/commit_data.py
"""
from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = ["src/data/site.json"]

CO_AUTHORS = [
    "Co-authored-by: Sarvam Agents <330910099+sarvam-agents[bot]@users.noreply.github.com>",
    "Co-authored-by: Priyanshu Raj <243560345+indpriyanshuraj@users.noreply.github.com>",
]
SIGN_OFF = "Signed-off-by: Priyanshu Raj (bot) <351790193+indpriyanshuraj-bot@users.noreply.github.com>"


def gh(args: list[str], stdin: str | None = None):
    res = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True)
    if res.returncode != 0:
        sys.stderr.write(res.stderr)
        raise SystemExit(1)
    return json.loads(res.stdout) if res.stdout.strip() else {}


def main() -> None:
    repo = os.environ.get("GITHUB_REPOSITORY") or "indpriyanshuraj/indpriyanshuraj.github.io"
    branch = os.environ.get("GITHUB_REF_NAME") or "main"

    data = json.loads((ROOT / "src/data/site.json").read_text())
    headline = "chore(data): weekly contribution sync"
    body = (
        f"Collected {data['combined']['items']} items and "
        f"{data['combined']['contributions']} counted contributions across "
        f"{data['accounts']['main']['login']} and {data['accounts']['bot']['login']}.\n\n"
        + "\n".join(CO_AUTHORS)
        + "\n"
        + SIGN_OFF
    )

    head = gh(["api", f"repos/{repo}/git/ref/heads/{branch}"])
    oid = head.get("object", {}).get("sha")

    additions = [
        {
            "path": path,
            "contents": base64.b64encode((ROOT / path).read_bytes()).decode(),
        }
        for path in FILES
    ]

    payload = {
        "query": """
        mutation($input: CreateCommitOnBranchInput!) {
          createCommitOnBranch(input: $input) {
            commit { oid url committedDate }
          }
        }
        """,
        "variables": {
            "input": {
                "branch": {"repositoryNameWithOwner": repo, "branchName": branch},
                "message": {"headline": headline, "body": body},
                "fileChanges": {"additions": additions},
                "expectedHeadOid": oid,
            }
        },
    }

    result = gh(["api", "graphql", "--input", "-"], stdin=json.dumps(payload))
    commit = (result.get("data") or {}).get("createCommitOnBranch", {}).get("commit")
    if not commit:
        print(json.dumps(result, indent=1), file=sys.stderr)
        raise SystemExit("commit failed")
    print(f"committed {commit['oid']} {commit['url']}")


if __name__ == "__main__":
    main()
