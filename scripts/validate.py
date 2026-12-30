"""Check index.json before it is published. Standard library only.

    python scripts/validate.py            # shape and rules (index.json and examples/)
    python scripts/validate.py --online   # also: each listed repo is public and has fanscut.json

The rules match FansCut's own reader (fanscut/community.py), which drops a bad
entry instead of failing: here a bad entry fails the check, so it never ships.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KINDS = {"merge", "supercut", "order", "canon", "character", "chronological", "cut"}
REPO = re.compile(r"^https://github\.com/([A-Za-z0-9-]+)/([A-Za-z0-9._-]+?)(?:\.git)?/?$")
TOP = {"schema", "updated", "cuts", "joined"}
JOINED = re.compile(r"joined/([a-z0-9][a-z0-9-]{0,39})\.json")
WHOLE = 0.5  # seconds: an end this close to the file's own is no cut
CUT = {"name", "repo", "kind", "category", "tagline", "poster", "variants", "sources",
       "season", "tag_rules"}
SEASONS = {"christmas", "halloween"}
TAG_RULE_KEYS = {"tags_any", "tags_all", "status", "found_by", "min_segment", "max_segment"}
STATUSES = {"accepted", "proposed", "rejected", "any"}
SOURCE = {"tmdb", "tvdb", "title", "edition", "episodes", "optional"}


def text(v: object, limit: int, what: str, errors: list[str], required: bool = False) -> None:
    if v is None and not required:
        return
    if not isinstance(v, str) or (required and not v.strip()):
        errors.append(f"{what}: expected text")
    elif len(v) > limit:
        errors.append(f"{what}: over {limit} characters")
    elif any(ord(c) < 32 for c in v):
        errors.append(f"{what}: control characters")


def check_cut(i: int | str, cut: object, errors: list[str]) -> str | None:
    where = f"cuts[{i}]" if isinstance(i, int) else str(i)
    if not isinstance(cut, dict):
        errors.append(f"{where}: expected an object")
        return None
    for k in sorted(set(cut) - CUT):
        errors.append(f"{where}: unknown field {k!r}")
    text(cut.get("name"), 120, f"{where}.name", errors, required=True)
    m = REPO.match(str(cut.get("repo", "")))
    if not m or ".." in str(cut.get("repo")):
        errors.append(f"{where}.repo: want https://github.com/<owner>/<name>")
    if cut.get("kind", "cut") not in KINDS:
        errors.append(f"{where}.kind: one of {', '.join(sorted(KINDS))}")
    text(cut.get("category"), 40, f"{where}.category", errors)
    text(cut.get("tagline"), 80, f"{where}.tagline", errors)
    if cut.get("poster") is not None and not str(cut["poster"]).startswith("https://"):
        errors.append(f"{where}.poster: must be https")
    variants = cut.get("variants", [])
    if not isinstance(variants, list) or len(variants) > 20:
        errors.append(f"{where}.variants: a list of up to 20 names")
    else:
        for j, v in enumerate(variants):
            text(v, 60, f"{where}.variants[{j}]", errors, required=True)
    sources = cut.get("sources")
    if not isinstance(sources, list) or not 1 <= len(sources) <= 200:
        errors.append(f"{where}.sources: a list of 1 to 200 sources")
        sources = []
    for j, s in enumerate(sources):
        sw = f"{where}.sources[{j}]"
        if not isinstance(s, dict):
            errors.append(f"{sw}: expected an object")
            continue
        for k in sorted(set(s) - SOURCE):
            errors.append(f"{sw}: unknown field {k!r}")
        ids = [k for k in ("tmdb", "tvdb") if k in s]
        if len(ids) != 1:
            errors.append(f"{sw}: exactly one of tmdb / tvdb")
        for k in ids:
            if not isinstance(s[k], int) or isinstance(s[k], bool) or s[k] < 1:
                errors.append(f"{sw}.{k}: a positive whole number")
        text(s.get("title"), 200, f"{sw}.title", errors, required=True)
        text(s.get("edition"), 50, f"{sw}.edition", errors)
        if "episodes" in s and (not isinstance(s["episodes"], int) or s["episodes"] < 1):
            errors.append(f"{sw}.episodes: a positive whole number")
        if "optional" in s and not isinstance(s["optional"], bool):
            errors.append(f"{sw}.optional: true or false")
    season = cut.get("season")
    if season is not None and season not in SEASONS:
        errors.append(f"{where}.season: one of {', '.join(sorted(SEASONS))}")
    if "tag_rules" in cut:
        check_tag_rules(f"{where}.tag_rules", cut["tag_rules"], errors)
    return f"{m.group(1)}/{m.group(2)}".lower() if m else None


def check_tag_rules(where: str, raw: object, errors: list[str]) -> None:
    """Optional hint for a themed supercut. The cut repo's fanscut.json is the recipe."""
    if not isinstance(raw, dict):
        errors.append(f"{where}: expected an object")
        return
    for k in sorted(set(raw) - TAG_RULE_KEYS):
        errors.append(f"{where}: unknown field {k!r}")
    any_tags, all_tags = raw.get("tags_any"), raw.get("tags_all")
    if not (isinstance(any_tags, list) and any_tags) and not (isinstance(all_tags, list) and all_tags):
        errors.append(f"{where}: needs tags_any or tags_all")
    for key in ("tags_any", "tags_all"):
        tags = raw.get(key)
        if tags is None:
            continue
        if not isinstance(tags, list) or not 1 <= len(tags) <= 20:
            errors.append(f"{where}.{key}: a list of 1 to 20 tags")
            continue
        for j, tag in enumerate(tags):
            text(tag, 40, f"{where}.{key}[{j}]", errors, required=True)
    if "status" in raw and raw["status"] not in STATUSES:
        errors.append(f"{where}.status: one of {', '.join(sorted(STATUSES))}")
    text(raw.get("found_by"), 40, f"{where}.found_by", errors)
    for key in ("min_segment", "max_segment"):
        if key not in raw:
            continue
        n = raw[key]
        if isinstance(n, bool) or not isinstance(n, int | float) or n < 0:
            errors.append(f"{where}.{key}: a number 0 or greater")
    if (isinstance(raw.get("min_segment"), int | float) and not isinstance(raw.get("min_segment"), bool)
            and isinstance(raw.get("max_segment"), int | float) and not isinstance(raw.get("max_segment"), bool)
            and raw["max_segment"] < raw["min_segment"]):
        errors.append(f"{where}: max_segment is shorter than min_segment")


def check_joined(listed: object, errors: list[str]) -> int:
    """The joined movies: each file is listed once, says what it plays by id and not by name,
    and has a fingerprint wherever something is cut. Returns how many there are."""
    if not isinstance(listed, list) or len(listed) > 50:
        errors.append("joined: a list of up to 50")
        return 0
    files = []
    for i, entry in enumerate(listed):
        where = f"joined[{i}]"
        if not isinstance(entry, dict) or set(entry) != {"file", "about"}:
            errors.append(f"{where}: want file and about, and nothing else")
            continue
        text(entry["about"], 200, f"{where}.about", errors, required=True)
        name = str(entry["file"])
        if not JOINED.fullmatch(name):
            errors.append(f"{where}.file: want joined/<name>.json")
            continue
        files.append(name)
        try:
            check_joined_file(name, json.loads((ROOT / name).read_text(encoding="utf-8")), errors)
        except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
            errors.append(f"{name}: {exc.__class__.__name__}: {exc}")
    there = {f"joined/{p.name}" for p in (ROOT / "joined").glob("*.json")}
    for name in sorted(there - set(files)):
        errors.append(f"{name}: not in index.json")
    if len(set(files)) < len(files):
        errors.append("joined: a file is listed twice")
    return len(files)


def check_joined_file(name: str, cut: dict, errors: list[str]) -> None:
    sources, parts = cut["sources"], cut["parts"]
    segments = parts[0]["segments"]
    if cut["schema"] != 2 or cut["kind"] != "timeline" or len(parts) != 1 or len(segments) < 2:
        errors.append(f"{name}: want one part with two films or more")
    if len({s["src"] for s in segments}) < len(segments):
        errors.append(f"{name}: plays one of them twice")
    for src, s in sources.items():
        if s.get("title") or s.get("note"):
            errors.append(f"{name}: {src} has a name. Leave it out, the id says what it is")
        if not (s.get("tmdb") if s.get("kind") == "movie" else cut["series"].get("tvdb_id")):
            errors.append(f"{name}: {src} has no id")
        if not s.get("duration"):
            errors.append(f"{name}: {src} has no duration")
    for s in segments:
        cut_at = {"start"} if s["start"] > 0 else set()
        if s["end"] < sources[s["src"]]["duration"] - WHOLE:
            cut_at.add("end")
        if cut_at != set(s.get("anchors", {})):
            errors.append(f"{name}: {s['src']} needs a fingerprint at its cuts, and only there")


def check_examples(errors: list[str]) -> None:
    """Shape-check documentation examples. They are not published, so no --online."""
    folder = ROOT / "examples"
    if not folder.is_dir():
        return
    for path in sorted(folder.glob("*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            errors.append(f"examples/{path.name}: {exc}")
            continue
        check_cut(f"examples/{path.name}", raw, errors)


def check_online(slug: str, errors: list[str]) -> None:
    """The repo must be public (FansCut installs it without a token) with a recipe."""
    url = f"https://api.github.com/repos/{slug}/contents/fanscut.json"
    headers = {"User-Agent": "fanscut-community-ci", "Accept": "application/vnd.github+json"}
    # GitHub answers few questions without a token. The one CI has only opens this repo, so
    # somebody's private repo stays "not public".
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20):
            pass
    except urllib.error.HTTPError as exc:
        why = ("not public, or no fanscut.json at its root" if exc.code == 404
               else f"GitHub said HTTP {exc.code}")
        errors.append(f"{slug}: {why}")
    except urllib.error.URLError as exc:
        errors.append(f"{slug}: could not reach GitHub ({exc.reason})")


def main(argv: list[str]) -> int:
    errors: list[str] = []
    try:
        doc = json.loads((ROOT / "index.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"index.json: {exc}")
        return 1
    if not isinstance(doc, dict) or doc.get("schema") != 1 or not isinstance(doc.get("cuts"), list):
        print('index.json: want {"schema": 1, "cuts": [...]}')
        return 1
    for k in sorted(set(doc) - TOP):
        errors.append(f"unknown top-level field {k!r}")
    slugs: list[str] = []
    for i, cut in enumerate(doc["cuts"]):
        slug = check_cut(i, cut, errors)
        if slug:
            if slug in slugs:
                errors.append(f"cuts[{i}]: {slug} is listed twice")
            slugs.append(slug)
    joined = check_joined(doc.get("joined", []), errors)
    check_examples(errors)
    if "--online" in argv:
        for slug in slugs:
            check_online(slug, errors)
    for e in errors:
        print(e)
    n = len(doc["cuts"])
    print(f"{'FAIL' if errors else 'ok'}: {n} cut{'' if n == 1 else 's'}, {joined} joined, "
          f"{len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
