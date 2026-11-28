#!/usr/bin/env python3
"""Refresh the profile README with public commits authored by nicogouet5."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import json
import os
import re

OWNER = "nicogouet5"
REPOS = ("roguelike-fantasy-2d", "Data-Kahoo", "Color-Play", "Agyx-Site-")
README = Path("README.md")
START = "<!-- ACTIVITY:START -->"
END = "<!-- ACTIVITY:END -->"


def fetch_commits(repo: str, since: str, until: str) -> list[dict]:
    commits = []
    page = 1
    while True:
        query = urlencode({"since": since, "until": until, "per_page": 100, "page": page})
        request = Request(
            f"https://api.github.com/repos/{OWNER}/{repo}/commits?{query}",
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "nicogouet5-profile-activity",
            },
        )
        try:
            with urlopen(request, timeout=30) as response:
                batch = json.load(response)
        except HTTPError as error:
            raise RuntimeError(f"GitHub API failed for {OWNER}/{repo}: HTTP {error.code}") from error
        if not batch:
            break
        commits.extend(
            item for item in batch
            if (item.get("author") or {}).get("login", "").lower() == OWNER.lower()
        )
        if len(batch) < 100:
            break
        page += 1
    return commits


def main() -> None:
    now = datetime.now(timezone.utc)
    since = now - timedelta(days=365)
    totals = {repo: len(fetch_commits(repo, since.isoformat(), now.isoformat())) for repo in REPOS}
    total = sum(totals.values())
    lines = [
        f"**Public commits authored by @{OWNER}: {total} in the last 365 days** (through {now:%Y-%m-%d} UTC).",
        "",
        "| Repository | Public commits |",
        "|---|---:|",
    ]
    lines.extend(f"| [{repo}](https://github.com/{OWNER}/{repo}) | {count} |" for repo, count in totals.items())
    lines.extend(("", f"_Generated {now:%Y-%m-%d %H:%M UTC} from GitHub's public commits API._"))
    text = README.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.DOTALL)
    replacement = START + "\n" + "\n".join(lines) + "\n" + END
    updated, count = pattern.subn(lambda _: replacement, text, count=1)
    if count != 1:
        raise RuntimeError("Expected exactly one activity marker pair in README.md")
    README.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
