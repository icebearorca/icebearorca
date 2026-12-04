#!/usr/bin/env python3
"""Update the public projects table inside the GitHub profile README.md."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from pathlib import Path

START_MARKER = "<!-- PROJECTS-LIST:START -->"
END_MARKER = "<!-- PROJECTS-LIST:END -->"
OWNER = os.environ.get("GITHUB_REPOSITORY_OWNER", "icebearorca")


def fetch_public_repos(owner: str) -> list[dict]:
    url = f"https://api.github.com/users/{owner}/repos?type=owner&sort=pushed&per_page=20"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{owner}-profile-updater",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        repos = json.loads(resp.read().decode("utf-8"))

    return [
        r
        for r in repos
        if not r.get("private")
        and not r.get("fork")
        and r.get("name", "").lower() != owner.lower()
    ][:10]


def build_table(repos: list[dict]) -> str:
    if not repos:
        return "_No public repositories found yet._"

    lines = [
        "| Repository | Description | Language | Last Updated |",
        "| --- | --- | --- | --- |",
    ]
    for repo in repos:
        name = repo["name"]
        url = repo["html_url"]
        desc = (repo.get("description") or "-").replace("|", "\\|").strip()
        lang = repo.get("language") or "-"
        pushed = (repo.get("pushed_at") or "")[:10] or "-"
        lines.append(f"| [{name}]({url}) | {desc} | {lang} | {pushed} |")
    return "\n".join(lines)


def update_readme(readme_path: Path) -> bool:
    existing = readme_path.read_text(encoding="utf-8")
    table = build_table(fetch_public_repos(OWNER))
    block = f"{START_MARKER}\n{table}\n{END_MARKER}"

    if START_MARKER in existing and END_MARKER in existing:
        updated = re.sub(
            rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
            lambda _: block,
            existing,
            flags=re.DOTALL,
        )
    else:
        updated = existing.rstrip() + "\n\n### Recent Public Projects\n\n" + block + "\n"

    if updated == existing:
        return False
    readme_path.write_text(updated, encoding="utf-8")
    return True


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    changed = update_readme(root / "README.md")
    print("Profile README updated." if changed else "Profile README already up to date.")
