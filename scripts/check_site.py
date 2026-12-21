"""Make sure the site about to be published is whole, before it goes live.

Runs in the Publish dashboard workflow. Every page must be there, and every
data file in site/data must be readable JSON with something in it. When a data
file is missing, empty or broken, the last version of it that was good is put
back from the repository's history and the publish carries on with a warning,
so a bad data update never blanks a page on the live site. If a page or a data
file can't be put right, this fails, and the site keeps its last good version,
since nothing is deployed.

Needs the checkout to hold some history (fetch-depth in pages.yml).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
PAGES = ["index.html", "jobs.html", "budget.html", "votes.html", "grants.html", "staff.html", "sources.html"]
DATA = ["jobs_summary.json", "postings.json", "budget.json", "votes.json", "grants.json", "workforce.json", "status.json", "news.json"]
LOOK_BACK = 50  # commits


def problem(text: str | None, name: str = "") -> str | None:
    """Why this data file can't be published, or None when it is fine."""
    if text is None:
        return "missing"
    if not text.strip():
        return "empty"
    try:
        value = json.loads(text)
    except ValueError as e:
        return f"not valid JSON ({e})"
    if value in ({}, [], None):
        return "has no data"
    if name == "votes.json":
        return votes_problem(value)
    return None


def votes_problem(d: dict) -> str | None:
    """Every vote must say who voted how."""
    try:
        F = {f: i for i, f in enumerate(d["fields"])}
        blank = [m for m in d["motions"] if not (m[F["yes"]] or m[F["no"]] or m[F["absent"]])]
    except (KeyError, TypeError, IndexError):
        return "not in the votes format"
    if not d["motions"]:
        return "has no votes"
    if blank:
        return f"missing names on {len(blank)} votes (latest {max(m[F['date']] for m in blank)})"
    return None


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def last_good(rel: str) -> tuple[str, str] | None:
    """The newest committed version of rel that passes problem(), and its commit."""
    log = git("log", f"-{LOOK_BACK}", "--format=%h", "--", rel)
    for commit in log.stdout.split():
        shown = git("show", f"{commit}:{rel}")
        if shown.returncode == 0 and problem(shown.stdout, Path(rel).name) is None:
            return shown.stdout, commit
    return None


def main() -> int:
    failed = []
    for page in PAGES:
        if not (SITE / page).is_file() or not (SITE / page).read_text().strip():
            failed.append(f"site/{page} is missing or empty")
    for name in DATA:
        path = SITE / "data" / name
        why = problem(path.read_text() if path.is_file() else None, name)
        if why is None:
            continue
        good = last_good(f"site/data/{name}")
        if good is None:
            failed.append(f"site/data/{name} is {why}, and no good copy was found")
            continue
        path.write_text(good[0])
        print(f"::warning::site/data/{name} is {why}; publishing its last good copy, from commit {good[1]}")
    for f in failed:
        print(f"::error::{f}")
    if failed:
        print("Not publishing: the live site keeps its last good version.")
        return 1
    print("Site checked: all pages and data files are in place.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
