#!/usr/bin/env python3
"""A release is a version-bump PR, and the tag follows the merge (roadmap 08, option c).

`main` accepts a pull request only, so nothing here pushes to it. Two halves, called by
`.github/workflows/release.yml`:

    release.py open --bump patch|minor|major [--dry-run]
        Reads VERSION, plans the next version, and (unless --dry-run) commits it on a
        `release/vX.Y.Z` branch, pushes that branch and opens a PR against main. A
        dry run prints the plan and the diff and changes nothing. A real run is only
        from `main`.

    release.py tag [--dry-run]
        Runs when VERSION changed on main (the merged release PR). Tags the pushed commit
        `vX.Y.Z` and creates the GitHub release with generated notes. A tag that exists, or
        a VERSION below the latest tag, tags nothing: a re-run is a no-op.

The tag push and the PR must come from a token whose events start CI (the job's own
GITHUB_TOKEN's do not): the repo Actions secret PIN_BUMP_TOKEN, the same one bump-pins.yml
uses. CI runs on the pushed `v*` tag and publishes the versioned image.

Standard library only; git and gh come from the runner.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION_FILE = ROOT / "VERSION"
_SEMVER = re.compile(r"(\d+)\.(\d+)\.(\d+)")
_TAG = re.compile(r"v(\d+)\.(\d+)\.(\d+)")


class Refused(Exception):
    """A rule says not to go on; the message says which."""


def _parse(version: str) -> tuple[int, int, int]:
    m = _SEMVER.fullmatch(version.strip())
    if not m:
        raise ValueError(f"not an X.Y.Z version: {version!r}")
    return int(m[1]), int(m[2]), int(m[3])


def next_version(old: str, bump: str) -> str:
    major, minor, patch = _parse(old)
    if bump == "major":
        return f"{major + 1}.0.0"
    if bump == "minor":
        return f"{major}.{minor + 1}.0"
    if bump == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise ValueError(f"bump must be patch, minor or major, not {bump!r}")


def _latest(tags: list[str]) -> tuple[int, int, int] | None:
    found = [tuple(map(int, m.groups())) for t in tags if (m := _TAG.fullmatch(t))]
    return max(found) if found else None


def plan(old: str, bump: str, tags: list[str]) -> dict[str, str]:
    new = next_version(old, bump)
    tag = f"v{new}"
    if tag in tags:
        raise Refused(f"tag {tag} already exists")
    latest = _latest(tags)
    if latest is not None and _parse(new) <= latest:
        raise Refused(
            f"{tag} is not above the latest tag v{'.'.join(map(str, latest))}: "
            "VERSION is behind the tags"
        )
    return {
        "old": old.strip(),
        "new": new,
        "tag": tag,
        "branch": f"release/{tag}",
        "title": f"chore: release {tag}",
    }


def tag_wanted(version: str, tags: list[str]) -> str | None:
    """The tag to create for `version`, or None when it exists or VERSION went backwards."""
    tag = f"v{version.strip()}"
    if tag in tags:
        return None
    latest = _latest(tags)
    if latest is not None and _parse(version) <= latest:
        return None
    return tag


def check_ref(ref: str, dry_run: bool) -> None:
    if not dry_run and ref != "main":
        raise Refused(f"a real release starts from main, not {ref!r} (dry run is allowed anywhere)")


# ---- the side effects (not unit-tested: the dry run exercises them) ---------------


def _run(*cmd: str) -> str:
    return subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True, text=True).stdout


def _remote_tags() -> list[str]:
    out = _run("git", "ls-remote", "--tags", "--refs", "origin")
    return [line.split("refs/tags/", 1)[1] for line in out.splitlines() if "refs/tags/" in line]


def _remote_branch_exists(branch: str) -> bool:
    return bool(_run("git", "ls-remote", "--heads", "origin", f"refs/heads/{branch}").strip())


def cmd_open(bump: str, dry_run: bool) -> int:
    ref = (
        os.environ.get("GITHUB_REF_NAME")
        or _run("git", "rev-parse", "--abbrev-ref", "HEAD").strip()
    )
    check_ref(ref, dry_run)
    p = plan(VERSION_FILE.read_text(), bump, _remote_tags())
    print(f"release plan: {p['old']} -> {p['new']} ({bump}), branch {p['branch']}, tag {p['tag']}")
    if _remote_branch_exists(p["branch"]):
        raise Refused(f"branch {p['branch']} already exists: a release PR is open or was abandoned")
    if dry_run:
        print(f"--- VERSION\n-{p['old']}\n+{p['new']}\n(dry run: no branch, commit, push or PR)")
        return 0
    _run("git", "switch", "-c", p["branch"])
    VERSION_FILE.write_text(p["new"] + "\n")
    _run("git", "add", "VERSION")
    _run("git", "commit", "-m", p["title"])
    _run("git", "push", "origin", p["branch"])
    body = (
        f"Version bump {p['old']} to {p['new']} ({bump}). Merging this PR tags {p['tag']} on main "
        "and creates the GitHub release (release.yml); CI then publishes the versioned image."
    )
    print(
        _run(
            "gh",
            "pr",
            "create",
            "--base",
            "main",
            "--head",
            p["branch"],
            "--title",
            p["title"],
            "--body",
            body,
        )
    )
    return 0


def cmd_tag(dry_run: bool) -> int:
    version = VERSION_FILE.read_text().strip()
    sha = os.environ.get("GITHUB_SHA") or _run("git", "rev-parse", "HEAD").strip()
    tag = tag_wanted(version, _remote_tags())
    if tag is None:
        print(f"nothing to tag for VERSION {version}: its tag exists or it is below the latest tag")
        return 0
    print(f"tagging {sha[:12]} as {tag}")
    if dry_run:
        print("(dry run: no tag, push or release)")
        return 0
    _run("git", "tag", tag, sha)
    _run("git", "push", "origin", f"refs/tags/{tag}")
    print(_run("gh", "release", "create", tag, "--title", tag, "--generate-notes", "--verify-tag"))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    op = sub.add_parser("open", help="open the version-bump PR")
    op.add_argument("--bump", required=True, choices=["patch", "minor", "major"])
    op.add_argument("--dry-run", action="store_true")
    tg = sub.add_parser("tag", help="tag the merged version")
    tg.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "open":
            return cmd_open(args.bump, args.dry_run)
        return cmd_tag(args.dry_run)
    except (Refused, ValueError) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
