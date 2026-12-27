"""Count the GitHub stars of every listed cut. Standard library only.

    GITHUB_TOKEN=... python scripts/stars.py > stars.json

.github/workflows/stars.yml runs it once a day and keeps the result on the
`stars` branch. The website reads it there and puts the most starred cuts first.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request
from datetime import date

from validate import REPO, ROOT

AT_ONCE = 100  # repos in one question


def ask(query: str) -> dict:
    req = urllib.request.Request(
        os.environ.get("GITHUB_GRAPHQL_URL", "https://api.github.com/graphql"),
        data=json.dumps({"query": query}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                 "Content-Type": "application/json", "User-Agent": "fanscut-community"})
    with urllib.request.urlopen(req, timeout=30) as answer:
        return json.load(answer)


def question(slugs: list[str]) -> str:
    """One question about many repos. They all match REPO, so nothing needs escaping."""
    lines = [f'r{i}: repository(owner: "{owner}", name: "{name}") {{ stargazerCount isPrivate }}'
             for i, (owner, name) in enumerate(s.split("/") for s in slugs)]
    return "{ " + " ".join(lines) + " }"


def count(slugs: list[str]) -> dict[str, int]:
    """{"owner/repo": stars}. A repo that is gone or private is left out."""
    stars: dict[str, int] = {}
    for at in range(0, len(slugs), AT_ONCE):
        some = slugs[at:at + AT_ONCE]
        doc = ask(question(some))
        wrong = [e for e in doc.get("errors") or [] if e.get("type") != "NOT_FOUND"]
        if wrong or not isinstance(doc.get("data"), dict):
            raise SystemExit(f"GitHub didn't count them: {json.dumps(wrong or doc)[:300]}")
        for i, slug in enumerate(some):
            repo = doc["data"].get(f"r{i}")
            if repo and not repo["isPrivate"]:
                stars[slug] = repo["stargazerCount"]
    return stars


def main() -> int:
    cuts = json.loads((ROOT / "index.json").read_text(encoding="utf-8"))["cuts"]
    found = [REPO.match(str(c.get("repo", ""))) for c in cuts]
    slugs = sorted({f"{m.group(1)}/{m.group(2)}".lower() for m in found if m})
    doc = {"schema": 1, "updated": date.today().isoformat(), "stars": count(slugs)}
    print(json.dumps(doc, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
