"""Rewrite the open source section of README.md from merged PRs to other people's repos.

Runs daily in .github/workflows/oss.yml. Locally: python scripts/oss.py
Set GITHUB_TOKEN for higher API limits.
"""
import json
import os
import re
import urllib.request
from pathlib import Path

USER = "vivekkushalch"
MAX_REPOS = 3
README = Path(__file__).resolve().parent.parent / "README.md"
START, END = "<!-- OSS:START -->", "<!-- OSS:END -->"


def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-readme"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", f"Bearer {os.environ['GITHUB_TOKEN']}")
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def stars(n):
    return f"{n / 1000:.1f}k".replace(".0k", "k") if n >= 1000 else str(n)


def main():
    q = f"author:{USER}+type:pr+is:merged+-user:{USER}"
    items = get(f"https://api.github.com/search/issues?q={q}&sort=updated&per_page=100")["items"]
    repos = {}
    for pr in items:
        name = pr["repository_url"].split("/repos/")[1]
        merged = (pr.get("pull_request") or {}).get("merged_at") or pr["closed_at"]
        repos.setdefault(name, []).append((merged, pr["title"], pr["html_url"]))
    ranked = sorted(repos.items(), key=lambda kv: max(p[0] for p in kv[1]), reverse=True)[:MAX_REPOS]
    links = []
    for name, _ in ranked:
        star = stars(get(f"https://api.github.com/repos/{name}")["stargazers_count"])
        links.append(f"[{name}](https://github.com/{name}/pulls?q=is%3Apr+author%3A{USER}) <sub>★ {star}</sub>")
    every = f"https://github.com/search?q=is%3Apr+author%3A{USER}+is%3Amerged+-user%3A{USER}&type=pullrequests"
    line = "Merged into " + " · ".join(links) + f" · [all {len(items)} PRs →]({every})"
    block = f"{START}\n{line}\n{END}"
    text = README.read_text(encoding="utf-8")
    new = re.sub(re.escape(START) + ".*?" + re.escape(END), lambda _: block, text, flags=re.S)
    if new != text:
        README.write_text(new, encoding="utf-8")
        print("README updated")
    else:
        print("no change")


if __name__ == "__main__":
    main()
