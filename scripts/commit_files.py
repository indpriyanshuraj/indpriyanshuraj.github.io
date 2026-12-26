#!/usr/bin/env python3
"""Commit files with a GitHub-signed commit (GraphQL createCommitOnBranch).

Every commit carries the standard co-author trailers and a sign-off from the
bot account, so history stays attributable.

    python scripts/commit_files.py <owner/repo> <branch> "<headline>" <path>...

Paths may be files or directories (directories are walked). Binary files are
base64-encoded as-is.
"""
from __future__ import annotations

import base64
import json
import subprocess
import sys
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "dist", ".astro", ".output", ".venv", "__pycache__"}
CO_AUTHORS = [
    "Co-authored-by: Sarvam Agents <330910099+sarvam-agents[bot]@users.noreply.github.com>",
    "Co-authored-by: Priyanshu Raj <243560345+indpriyanshuraj@users.noreply.github.com>",
]
ASSISTED_BY = "Assisted-by: Sarvam Agents <330910099+sarvam-agents[bot]@users.noreply.github.com>"
SIGN_OFF = "Signed-off-by: Priyanshu Raj (bot) <351790193+indpriyanshuraj-bot@users.noreply.github.com>"


def gh(args, stdin=None):
    res = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True)
    if res.returncode != 0:
        sys.stderr.write(res.stderr or res.stdout)
        raise SystemExit(1)
    return json.loads(res.stdout) if res.stdout.strip() else {}


def gather(paths):
    files = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            for child in sorted(path.rglob("*")):
                rel = child.relative_to(path.parent)
                if any(part in SKIP_DIRS for part in rel.parts) or not child.is_file():
                    continue
                files.append((rel.as_posix(), child))
        elif path.is_file():
            files.append((path.as_posix(), path))
        else:
            raise SystemExit(f"missing path: {raw}")
    return files


def main():
    if len(sys.argv) < 5:
        raise SystemExit(__doc__)
    repo, branch, headline, *paths = sys.argv[1:]
    body = headline if "\n" in headline else headline
    message_body = "\n".join(CO_AUTHORS + [ASSISTED_BY, SIGN_OFF])

    additions = [
        {"path": rel, "contents": base64.b64encode(path.read_bytes()).decode()}
        for rel, path in gather(paths)
    ]
    print(f"{len(additions)} file(s) -> {repo}@{branch}", file=sys.stderr)

    oid = None
    head = subprocess.run(
        ["gh", "api", f"repos/{repo}/git/ref/heads/{branch}"], capture_output=True, text=True
    )
    if head.returncode == 0 and head.stdout.strip():
        oid = json.loads(head.stdout).get("object", {}).get("sha")

    payload = {
        "query": """
        mutation($input: CreateCommitOnBranchInput!) {
          createCommitOnBranch(input: $input) { commit { oid url } }
        }
        """,
        "variables": {
            "input": {
                "branch": {"repositoryNameWithOwner": repo, "branchName": branch},
                "message": {"headline": headline.splitlines()[0], "body": message_body},
                "fileChanges": {"additions": additions},
                **({"expectedHeadOid": oid} if oid else {}),
            }
        },
    }
    result = gh(["api", "graphql", "--input", "-"], stdin=json.dumps(payload))
    commit = (result.get("data") or {}).get("createCommitOnBranch", {}).get("commit")
    if not commit:
        print(json.dumps(result, indent=1), file=sys.stderr)
        raise SystemExit("commit failed")
    print(commit["oid"], commit["url"])


if __name__ == "__main__":
    main()
