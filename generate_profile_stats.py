#!/usr/bin/env python3
"""Generate a compact, self-hosted SVG of public GitHub profile metrics."""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "Tripathiatharvv")
TOKEN = os.environ.get("GITHUB_TOKEN")
API = "https://api.github.com"


def github_get(path: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "atharv-profile-metrics-generator",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    request = urllib.request.Request(f"{API}{path}", headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            return json.load(response), response.headers
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"GitHub API returned HTTP {exc.code}: {detail}") from exc


def main() -> None:
    user, _ = github_get(f"/users/{USERNAME}")
    repos = []
    page = 1
    while True:
        batch, _ = github_get(f"/users/{USERNAME}/repos?type=owner&per_page=100&page={page}")
        if not isinstance(batch, list) or not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1

    # Keep the counts scoped to public repositories owned by the profile.
    public_repos = int(user.get("public_repos", len(repos)))
    stars = sum(int(repo.get("stargazers_count", 0)) for repo in repos)
    followers = int(user.get("followers", 0))
    gists = int(user.get("public_gists", 0))

    metrics = [
        ("PUBLIC REPOSITORIES", public_repos),
        ("REPOSITORY STARS", stars),
        ("FOLLOWERS", followers),
        ("PUBLIC GISTS", gists),
    ]
    positions = [32, 274, 516, 758]
    cards = []
    for (label, value), x in zip(metrics, positions):
        cards.append(f"""<g transform="translate({x},65)">
  <rect width="210" height="72" rx="10" fill="#101B2E" stroke="#263A57"/>
  <text x="16" y="27" fill="#8FA8C8" font-family="Arial,Helvetica,sans-serif" font-size="10" letter-spacing="1.1">{label}</text>
  <text x="16" y="57" fill="#F1F5F9" font-family="Arial,Helvetica,sans-serif" font-size="25" font-weight="700">{value:,}</text>
</g>""")

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 165" width="1000" height="165" role="img" aria-label="Public GitHub profile metrics for {USERNAME}">
<title>Public GitHub profile metrics for {USERNAME}</title>
<rect width="1000" height="165" rx="14" fill="#0B1220" stroke="#24344D"/>
<text x="32" y="35" fill="#93C5FD" font-family="Arial,Helvetica,sans-serif" font-size="12" letter-spacing="2">GITHUB PROFILE / PUBLIC METRICS</text>
{''.join(cards)}
</svg>"""
    output = Path("profile/stats.svg")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(svg, encoding="utf-8")
    print(f"Updated {output} for {USERNAME}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Failed to generate profile metrics: {exc}", file=sys.stderr)
        sys.exit(1)
