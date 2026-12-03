"""Auto-updates the FEATURED and RECENT sections of README.md from the GitHub API."""
import json
import os
import re
import urllib.request
from datetime import datetime

USERNAME = "Rutuja-0508"
PROFILE_REPO = USERNAME.lower()
README = "README.md"
FEATURED_TOPIC = "featured"
RECENT_COUNT = 6


def fetch_repos():
    url = f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=pushed"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        repos = json.load(resp)
    return [r for r in repos if not r["fork"] and r["name"].lower() != PROFILE_REPO]


def clean(text):
    return (text or "No description yet.").replace("|", "\\|").replace("\n", " ")


def month(iso):
    return datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").strftime("%b %Y")


def featured_block(repos):
    picks = [r for r in repos if FEATURED_TOPIC in r.get("topics", [])]
    if not picks:  # fallback: most starred / most recent
        picks = sorted(repos, key=lambda r: (r["stargazers_count"], r["pushed_at"]), reverse=True)[:3]
    out = []
    for r in picks:
        lang = r["language"] or "—"
        topics = " ".join(f"`{t}`" for t in r.get("topics", []) if t != FEATURED_TOPIC)
        live = f" · [🔗 Live Demo]({r['homepage']})" if r.get("homepage") else ""
        out.append(
            f"### 📌 [{r['name']}]({r['html_url']})\n"
            f"{clean(r['description'])}\n\n"
            f"**Language:** {lang} · ⭐ {r['stargazers_count']}{live}  \n"
            f"{topics}\n"
        )
    return "\n".join(out) if out else "_Projects coming soon._"


def recent_block(repos):
    rows = ["| Repository | Description | Language | Updated |", "| --- | --- | --- | --- |"]
    for r in repos[:RECENT_COUNT]:
        rows.append(
            f"| [{r['name']}]({r['html_url']}) | {clean(r['description'])} "
            f"| {r['language'] or '—'} | {month(r['pushed_at'])} |"
        )
    return "\n".join(rows)


def replace(content, tag, new):
    pattern = re.compile(rf"(<!--{tag}:START-->)(.*?)(<!--{tag}:END-->)", re.DOTALL)
    return pattern.sub(lambda m: f"{m.group(1)}\n{new}\n{m.group(3)}", content)


def main():
    repos = fetch_repos()
    with open(README, encoding="utf-8") as f:
        content = f.read()
    content = replace(content, "FEATURED", featured_block(repos))
    content = replace(content, "RECENT", recent_block(repos))
    with open(README, "w", encoding="utf-8") as f:
        f.write(content)


if __name__ == "__main__":
    main()
