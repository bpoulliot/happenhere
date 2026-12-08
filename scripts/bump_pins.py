#!/usr/bin/env python3
"""Move the CI and image pins forward in one dated PR (roadmap 37, ~/docker I320).

`.github/workflows/bump-pins.yml` runs this once a day:

    python3 scripts/bump_pins.py run

1. An open "bump pins" PR (head branch `bump/pins-*`) is handled first, and no
   second one is opened beside it: every check green on its head SHA (the
   required checks present, every check run `success`, `skipped` or `neutral`)
   -> merged, pinned to that SHA, and `main` is re-read to confirm it moved; any
   check red -> left for the operator; still running -> waited on, then left for
   the next run.
2. Otherwise a bump is DUE on the 1st of the month (UTC), on a manual dispatch
   (`--force`), or when `pip-audit` finds a known vulnerability in what
   `uv.lock` pins. Not due -> nothing happens.
3. Due: every pin in PINS and every pinned action is re-resolved, the files are
   rewritten, `uv lock --upgrade` runs with the NEW uv, and if anything changed
   the job commits it to `bump/pins-<date>`, opens the PR, and waits for it as
   in 1.

What it moves (and nothing else): uv (version + installer sha256), the gitleaks
and Trivy releases (version + the linux tarball's sha256, read from the
release's own checksums file), every `uses: owner/repo@<sha> # vX.Y.Z` action
(the commit of the newest release within the major the pin already follows),
the python base image's digest (the tag in the Dockerfile's comment), the
BuildKit builder image's digest (the tag in the comment beside it), and
`uv.lock`. Hand bumps, because they can change what runs rather than only its
version: a new action major, a new python minor, the runner label
(`ubuntu-26.04`), and anything whose output is measured (nothing in this repo
is).

Pushing the branch, opening the PR and merging it need a token whose events
start CI (the workflow's own GITHUB_TOKEN's do not, and it may not edit
workflow files), read from the env var named by `--token-env` (default
PIN_BUMP_TOKEN, a repo Actions secret). Without one a due bump prints its plan
and exits 1, so the scheduled run is red until the secret exists.

`plan` prints the pins as they are and as they would be, writes nothing. `run
--force --dry-run` does the whole bump in the working tree, prints the diff and
stops (no commit, push, PR or merge); the workflow's dispatch input `dry_run`.
Stdlib only: the job runs it with the runner's own python3.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]

WORKFLOW_DIR = ".github/workflows"
CI = f"{WORKFLOW_DIR}/ci.yml"
BUMP = f"{WORKFLOW_DIR}/bump-pins.yml"
DOCKERFILE = "Dockerfile"

BRANCH_PREFIX = "bump/pins-"
# main's ruleset requires these four by name (gh api repos/bpoulliot/happenhere/rules/branches/main).
REQUIRED = ("Lint & Security", "Tests (Python 3.12)", "CodeQL", "Docker Build & Scan")
OK_STATES = {"success", "skipped", "neutral"}

HEX40 = r"[0-9a-f]{40}"
HEX64 = r"[0-9a-f]{64}"
ACTION_RX = rf"uses: ([\w.-]+/[\w.-]+)((?:/[\w./-]+)?)@({HEX40}) # (v\d+\.\d+\.\d+)$"


def workflow_files(root: Path) -> list[str]:
    return sorted(str(p.relative_to(root)) for p in (root / WORKFLOW_DIR).glob("*.yml"))


# ---- the pins: where each value is written ----------------------------------


class Site(NamedTuple):
    """One place a pin is written: `pattern` has ONE group, the value."""

    path: str
    pattern: str


# The tag the BuildKit digest follows (the comment beside it). The builder image is
# moby/buildkit:buildx-stable-1, which setup-buildx-action pulls by default.
BUILDKIT = ("moby/buildkit", "moby/buildkit:buildx-stable-1")

PINS: dict[str, tuple[Site, ...]] = {
    "uv_version": (
        *(Site(p, r'^  UV_VERSION: "([0-9][0-9.]*)"$') for p in (CI, BUMP)),
        Site(DOCKERFILE, r"^ARG UV_VERSION=([0-9][0-9.]*)$"),
    ),
    "uv_installer_sha256": (
        *(Site(p, rf'^  UV_INSTALLER_SHA256: "({HEX64})"$') for p in (CI, BUMP)),
        Site(DOCKERFILE, rf"^ARG UV_INSTALLER_SHA256=({HEX64})$"),
    ),
    "gitleaks_release": (Site(CI, r'^          GITLEAKS_RELEASE: "([0-9][0-9.]*)"$'),),
    "gitleaks_tarball_sha256": (Site(CI, rf'^          GITLEAKS_TARBALL_SHA256: "({HEX64})"$'),),
    "trivy_release": (Site(CI, r'^          TRIVY_RELEASE: "([0-9][0-9.]*)"$'),),
    "trivy_tarball_sha256": (Site(CI, rf'^          TRIVY_TARBALL_SHA256: "({HEX64})"$'),),
    "python_digest": (Site(DOCKERFILE, rf"^FROM python@sha256:({HEX64})$"),),
    # the setup-buildx-action builder image, in the check job and the publish job
    "buildkit_digest": (
        Site(
            CI,
            rf"^          driver-opts: image=moby/buildkit@sha256:({HEX64})  # {re.escape(BUILDKIT[1])}$",
        ),
    ),
}

# The tag the python digest follows (the comment above the FROM). Moving to a new
# python minor is a hand change: it can change what runs, not only its version.
PYTHON_TAG = ("library/python", "3.12-slim")

ACTION_PREFIX = "action:"


def read_actions(root: Path) -> dict[str, str]:
    """`action:<owner/repo>` -> "<sha> <tag>" for every pinned `uses:` line.

    Raises when two uses of one repo disagree (a half-bumped workflow).
    """
    seen: dict[str, set[str]] = {}
    for rel in workflow_files(root):
        for repo, _sub, sha, tag in re.findall(
            ACTION_RX, (root / rel).read_text(), flags=re.MULTILINE
        ):
            seen.setdefault(repo, set()).add(f"{sha} {tag}")
    for repo, values in seen.items():
        if len(values) != 1:
            raise ValueError(f"action {repo} disagrees with itself: {sorted(values)}")
    return {f"{ACTION_PREFIX}{repo}": values.pop() for repo, values in sorted(seen.items())}


def read_pins(root: Path) -> dict[str, str]:
    """Every pin's value. Raises if a site is missing or two sites disagree."""
    out: dict[str, str] = {}
    for name, sites in PINS.items():
        seen: set[str] = set()
        for site in sites:
            text = (root / site.path).read_text()
            found = re.findall(site.pattern, text, flags=re.MULTILINE)
            if not found:
                raise ValueError(f"{site.path}: no `{name}` pin (pattern {site.pattern!r})")
            seen.update(found)
        if len(seen) != 1:
            raise ValueError(f"`{name}` disagrees with itself: {sorted(seen)}")
        out[name] = seen.pop()
    out.update(read_actions(root))
    return out


def _sub_group(rx: re.Pattern[str], text: str, value: str) -> str:
    """Replace group 1 of every match with `value`, leaving the rest of the match."""
    return rx.sub(
        lambda m: m.group(0)[: m.start(1) - m.start(0)]
        + value
        + m.group(0)[m.end(1) - m.start(0) :],
        text,
    )


def rewrite(root: Path, new: dict[str, str]) -> list[str]:
    """Write `new`'s values into every site; return the files that changed.

    Each site must match at least once (a pattern that stopped matching is a
    loud error, never a silent no-op). Each file is computed whole, then
    replaced through a temp file.
    """
    texts: dict[str, str] = {}
    for name, value in new.items():
        if name.startswith(ACTION_PREFIX):
            repo = name.removeprefix(ACTION_PREFIX)
            sha, tag = value.split()
            rx = re.compile(
                rf"(uses: {re.escape(repo)}(?:/[\w./-]+)?@){HEX40} # v\d+\.\d+\.\d+$", re.MULTILINE
            )
            hit = False
            for rel in workflow_files(root):
                text = texts.get(rel, (root / rel).read_text())
                if rx.search(text):
                    hit = True
                    texts[rel] = rx.sub(lambda m, s=sha, t=tag: f"{m.group(1)}{s} # {t}", text)
            if not hit:
                raise ValueError(f"no `uses: {repo}@<sha> # vX.Y.Z` line to rewrite")
            continue
        for site in PINS[name]:
            text = texts.get(site.path, (root / site.path).read_text())
            rx = re.compile(site.pattern, flags=re.MULTILINE)
            if not rx.search(text):
                raise ValueError(f"{site.path}: no `{name}` pin to rewrite")
            texts[site.path] = _sub_group(rx, text, value)
    changed = []
    for rel, text in texts.items():
        path = root / rel
        if path.read_text() != text:
            tmp = path.with_suffix(path.suffix + ".tmp")
            tmp.write_text(text)
            os.chmod(tmp, path.stat().st_mode)
            os.replace(tmp, path)
            changed.append(rel)
    return sorted(changed)


# ---- resolving what is newest (network) -------------------------------------


def _get(url: str, headers: dict[str, str] | None = None, method: str = "GET"):
    if not url.startswith("https://"):
        raise ValueError(f"not an https URL: {url}")
    req = urllib.request.Request(url, headers=headers or {}, method=method)  # noqa: S310
    req.add_header("User-Agent", "happenhere-bump-pins")
    return urllib.request.urlopen(req, timeout=60)  # noqa: S310


def _json(url: str) -> dict:
    with _get(url, {"Accept": "application/json"}) as r:
        return json.load(r)


def _latest_release(repo: str) -> str:
    return _json(f"https://api.github.com/repos/{repo}/releases/latest")["tag_name"]


def resolve_uv() -> tuple[str, str]:
    ver = _latest_release("astral-sh/uv")
    with _get(f"https://astral.sh/uv/{ver}/install.sh") as r:
        installer = r.read()
    # Self-check: the installer must carry the tarball sha256 the release
    # publishes, or it is not the installer for this release.
    base = f"https://github.com/astral-sh/uv/releases/download/{ver}"
    tar = "uv-x86_64-unknown-linux-gnu.tar.gz"
    with _get(f"{base}/{tar}.sha256") as r:
        want = r.read().decode().split()[0]
    if want.encode() not in installer:
        raise ValueError(f"uv {ver}: install.sh does not carry {tar}'s sha256 {want}")
    return ver, hashlib.sha256(installer).hexdigest()


def _release_tarball_sha256(repo: str, version: str, tarball: str, checksums: str) -> str:
    """The sha256 a release's own checksums file gives for `tarball` (HTTPS from the release)."""
    with _get(f"https://github.com/{repo}/releases/download/v{version}/{checksums}") as r:
        text = r.read().decode()
    found = [ln.split()[0] for ln in text.splitlines() if ln.split()[-1:] == [tarball]]
    if len(found) != 1 or not re.fullmatch(HEX64, found[0]):
        raise ValueError(f"{repo} {version}: {checksums} has no single sha256 for {tarball}")
    return found[0]


def resolve_gitleaks() -> tuple[str, str]:
    ver = _latest_release("gitleaks/gitleaks").removeprefix("v")
    tar = f"gitleaks_{ver}_linux_x64.tar.gz"
    return ver, _release_tarball_sha256(
        "gitleaks/gitleaks", ver, tar, f"gitleaks_{ver}_checksums.txt"
    )


def resolve_trivy() -> tuple[str, str]:
    ver = _latest_release("aquasecurity/trivy").removeprefix("v")
    tar = f"trivy_{ver}_Linux-64bit.tar.gz"
    return ver, _release_tarball_sha256(
        "aquasecurity/trivy", ver, tar, f"trivy_{ver}_checksums.txt"
    )


def _tag_refs(repo: str) -> dict[str, str]:
    """tag -> commit for a GitHub repo (an annotated tag's commit wins over its object)."""
    out = subprocess.run(
        ["git", "ls-remote", "--tags", f"https://github.com/{repo}"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    refs: dict[str, str] = {}
    for line in out.splitlines():
        sha, ref = line.split()
        tag = ref.removeprefix("refs/tags/")
        if tag.endswith("^{}"):
            refs[tag[:-3]] = sha
        else:
            refs.setdefault(tag, sha)
    return refs


def newest_in_major(tags: list[str], current_tag: str) -> str:
    """The highest exact `vX.Y.Z` tag in `tags` sharing `current_tag`'s major version."""
    major = current_tag.removeprefix("v").split(".")[0]
    cand = [
        t
        for t in tags
        if re.fullmatch(r"v\d+\.\d+\.\d+", t) and t.removeprefix("v").split(".")[0] == major
    ]
    if not cand:
        raise ValueError(f"no vX.Y.Z tag in major {major} (pin follows {current_tag})")
    return max(cand, key=lambda t: tuple(int(x) for x in t.removeprefix("v").split(".")))


def resolve_action(repo: str, current: str) -> str:
    """ "<sha> <tag>": the newest release of `repo` within the major `current` ("<sha> <tag>") follows."""
    refs = _tag_refs(repo)
    tag = newest_in_major(list(refs), current.split()[1])
    return f"{refs[tag]} {tag}"


def resolve_digest(repo: str, tag: str) -> str:
    """The index digest Docker Hub serves for `repo:tag` (what `docker pull` takes)."""
    tok = _json(
        f"https://auth.docker.io/token?service=registry.docker.io&scope=repository:{repo}:pull"
    )["token"]
    accept = (
        "application/vnd.oci.image.index.v1+json, "
        "application/vnd.docker.distribution.manifest.list.v2+json"
    )
    with _get(
        f"https://registry-1.docker.io/v2/{repo}/manifests/{tag}",
        {"Authorization": f"Bearer {tok}", "Accept": accept},
        method="HEAD",
    ) as r:
        return r.headers["Docker-Content-Digest"].removeprefix("sha256:")


def resolve_all(root: Path | None = None) -> dict[str, str]:
    root = root or ROOT
    uv_v, uv_sha = resolve_uv()
    gl_v, gl_sha = resolve_gitleaks()
    tr_v, tr_sha = resolve_trivy()
    new = {
        "uv_version": uv_v,
        "uv_installer_sha256": uv_sha,
        "gitleaks_release": gl_v,
        "gitleaks_tarball_sha256": gl_sha,
        "trivy_release": tr_v,
        "trivy_tarball_sha256": tr_sha,
        "python_digest": resolve_digest(*PYTHON_TAG),
        "buildkit_digest": resolve_digest(BUILDKIT[0], BUILDKIT[1].split(":", 1)[1]),
    }
    for name, current in read_actions(root).items():
        new[name] = resolve_action(name.removeprefix(ACTION_PREFIX), current)
    return new


# ---- the PR side: GitHub's API ---------------------------------------------


class GitHub:
    def __init__(self, api: str, repo: str, token: str | None):
        self.api, self.repo, self.token = api.rstrip("/"), repo, token

    def call(self, method: str, path: str, body: dict | None = None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(
            f"{self.api}/repos/{self.repo}{path}", data=data, method=method
        )  # noqa: S310
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("X-GitHub-Api-Version", "2022-11-28")
        req.add_header("User-Agent", "happenhere-bump-pins")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        if self.token:
            req.add_header("Authorization", f"Bearer {self.token}")
        with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310
            raw = r.read()
        return json.loads(raw) if raw.strip() else None

    def open_bump_prs(self) -> list[dict]:
        prs = self.call("GET", "/pulls?state=open&per_page=50") or []
        return [p for p in prs if p["head"]["ref"].startswith(BRANCH_PREFIX)]

    def statuses(self, sha: str) -> dict[str, str]:
        """check name -> 'pending', 'success', 'skipped', ... for one head SHA."""
        d = self.call("GET", f"/commits/{sha}/check-runs?per_page=100") or {}
        out = {}
        for c in d.get("check_runs") or []:
            out[c["name"]] = c["conclusion"] if c["status"] == "completed" else "pending"
        return out

    def pull(self, number: int) -> dict:
        return self.call("GET", f"/pulls/{number}")

    def branch_sha(self, name: str) -> str:
        return self.call("GET", f"/branches/{name}")["commit"]["sha"]

    def commit_parents(self, sha: str) -> list[str]:
        return [p["sha"] for p in self.call("GET", f"/commits/{sha}")["parents"]]

    def merge(self, number: int, head_sha: str) -> None:
        self.call("PUT", f"/pulls/{number}/merge", {"sha": head_sha, "merge_method": "merge"})

    def create_pr(self, title: str, body: str, head: str, base: str) -> dict:
        return self.call(
            "POST", "/pulls", {"title": title, "body": body, "head": head, "base": base}
        )


def checks_state(statuses: dict[str, str | None]) -> str:
    """'green', 'red' or 'pending' for one head SHA's check runs.

    Green needs every required check PRESENT and every check success, skipped or
    neutral: an absent check is not a passing one, and an empty list is CI not
    started. A completed run with any other conclusion (failure, cancelled,
    timed_out, action_required, stale) is red.
    """
    if any(s != "pending" and s not in OK_STATES for s in statuses.values()):
        return "red"
    if any(s == "pending" for s in statuses.values()):
        return "pending"
    if not statuses or any(c not in statuses for c in REQUIRED):
        return "pending"
    return "green"


def settle(gh: GitHub, pr: dict, base: str, wait_s: float, poll_s: float, sleep=time.sleep) -> str:
    """Wait (up to `wait_s`) for `pr`'s checks, then merge it if green.

    Returns 'merged', 'red' or 'pending'. The merge is pinned to the head SHA
    whose checks were read, after re-reading the PR (head and base) and the
    checks directly; `base` is re-read afterwards and must have moved to a
    merge commit whose parents include that SHA.
    """
    number = pr["number"]
    deadline = time.monotonic() + wait_s
    while True:
        cur = gh.pull(number)
        sha = cur["head"]["sha"]
        state = checks_state(gh.statuses(sha))
        print(f"PR #{number} head {sha}: {state}", flush=True)
        if state != "pending" or time.monotonic() >= deadline:
            break
        sleep(poll_s)
    if state != "green":
        if state == "red":
            print(
                f"::warning::PR #{number} is red: it waits for the operator; "
                "no new bump opens beside it."
            )
        return state
    cur = gh.pull(number)
    if cur["head"]["sha"] != sha or checks_state(gh.statuses(sha)) != "green":
        print(f"PR #{number} moved or changed state since it was read; next run.")
        return "pending"
    if cur["base"]["ref"] != base:
        raise SystemExit(f"PR #{number} targets {cur['base']['ref']}, not {base}: not merging")
    before = gh.branch_sha(base)
    gh.merge(number, sha)
    after = gh.branch_sha(base)
    if after == before or sha not in gh.commit_parents(after):
        raise SystemExit(f"PR #{number} reported merged but {base} is {after} (was {before})")
    print(f"PR #{number} merged at {sha}; {base} moved {before[:10]} -> {after[:10]}")
    return "merged"


# ---- the run ---------------------------------------------------------------


def sh(*cmd: str, cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    print("+", " ".join(cmd), flush=True)
    return subprocess.run(cmd, cwd=cwd or ROOT, check=check, text=True)  # noqa: S603


def audit_finding(root: Path) -> bool:
    """True when pip-audit finds a known vulnerability in what uv.lock pins.

    The same two commands CI's Lint & Security job runs (the runtime set, as the
    pre-uv `pip-audit -r requirements.txt` did).
    """
    sh("uv", "sync", "--frozen", "--no-default-groups", "--group", "lint", cwd=root)
    with tempfile.TemporaryDirectory() as d:
        reqs = str(Path(d) / "audit-requirements.txt")
        sh(
            "uv",
            "export",
            "--frozen",
            "--no-emit-project",
            "--no-hashes",
            "--no-default-groups",
            "-o",
            reqs,
            cwd=root,
        )
        found = sh(
            "uv", "run", "--no-sync", "pip-audit", "--no-deps", "--disable-pip", "-r", reqs,
            cwd=root, check=False,
        )  # fmt: skip
    return found.returncode != 0


def install_uv(version: str, installer_sha: str, dest: Path) -> Path:
    env = {**os.environ, "UV_VERSION": version, "UV_INSTALLER_SHA256": installer_sha}
    subprocess.run(  # noqa: S603
        ["sh", str(ROOT / "scripts" / "install_uv.sh"), str(dest)],
        env=env,
        check=True,  # noqa: S607
    )
    return dest / "uv"


def describe(old: dict[str, str], new: dict[str, str]) -> list[str]:
    return [f"- `{k}`: `{old[k]}` -> `{new[k]}`" for k in new if old[k] != new[k]]


def cmd_plan(args) -> int:
    old = read_pins(ROOT)
    new = resolve_all()
    for k in new:
        print(f"{k:42} {old[k]:60} {'->  ' + new[k] if new[k] != old[k] else '(current)'}")
    return 0


def cmd_run(args, today: dt.date | None = None) -> int:
    today = today or dt.datetime.now(dt.UTC).date()
    token = os.environ.get(args.token_env) or None
    gh = GitHub(args.api, args.repo, token)

    open_prs = [] if args.dry_run else gh.open_bump_prs()
    if open_prs:
        pr = max(open_prs, key=lambda p: p["number"])
        print(
            f"open bump PR #{pr['number']} ({pr['head']['ref']}): settling it, not opening another"
        )
        if not token:
            print(f"no token in ${args.token_env}: cannot merge", file=sys.stderr)
            return 1
        settle(gh, pr, args.base, args.wait_minutes * 60, args.poll_seconds)
        return 0

    why = []
    if args.force:
        why.append("dispatched by hand")
    if today.day == 1:
        why.append("the monthly bump")
    if not why and audit_finding(ROOT):
        why.append("pip-audit found a known vulnerability in uv.lock")
    if not why:
        print("not due: not the 1st, no dispatch, pip-audit clean")
        return 0
    print("bump due:", "; ".join(why))

    old = read_pins(ROOT)
    new = resolve_all()
    rewrite(ROOT, new)
    with tempfile.TemporaryDirectory() as d:
        uv = install_uv(new["uv_version"], new["uv_installer_sha256"], Path(d))
        sh(str(uv), "lock", "--upgrade")
    diff = subprocess.run(  # noqa: S603
        ["git", "diff", "--stat"],  # noqa: S607
        cwd=ROOT, capture_output=True, text=True, check=True,
    )  # fmt: skip
    if not diff.stdout.strip():
        print("nothing moved: every pin and the lock are current")
        return 0
    print(diff.stdout)
    lines = describe(old, new) or ["- the pins are current; `uv.lock` moved"]
    print("\n".join(lines))
    if args.dry_run:
        print("dry run: nothing committed, pushed or opened")
        return 0
    if not token:
        print(
            f"\nA bump is due but ${args.token_env} is empty: the repo needs an Actions secret "
            f"{args.token_env} (a token that can push branches and workflow files, open and "
            "merge PRs here).",
            file=sys.stderr,
        )
        return 1

    branch = f"{BRANCH_PREFIX}{today:%Y%m%d}"
    title = f"bump pins {today:%Y-%m-%d}"
    sh("git", "checkout", "-b", branch)
    sh("git", "add", "-A")
    sh("git", "commit", "-q", "-m", f"{title} (roadmap 37)\n\n" + "\n".join(lines))
    sh("git", "push", "origin", f"HEAD:refs/heads/{branch}")
    body = (
        f"Scheduled pin bump ({'; '.join(why)}), opened by `scripts/bump_pins.py` "
        "(`.github/workflows/bump-pins.yml`, roadmap 37, ~/docker I320).\n\n"
        + "\n".join(lines)
        + "\n\n`uv.lock`: `uv lock --upgrade` with the new uv (see the diff).\n\n"
        "This job merges the PR itself when every check is green on its head SHA. "
        "A red bump waits for the operator, and no other bump opens beside it.\n"
    )
    pr = gh.create_pr(title, body, branch, args.base)
    print(f"opened PR #{pr['number']}")
    settle(gh, pr, args.base, args.wait_minutes * 60, args.poll_seconds)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan", help="print each pin and what it would move to; write nothing")
    run = sub.add_parser("run", help="settle an open bump PR, or open one when due")
    run.add_argument("--api", default=os.environ.get("GITHUB_API_URL"))
    run.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"))
    run.add_argument("--base", default="main")
    run.add_argument("--token-env", default="PIN_BUMP_TOKEN")
    run.add_argument("--force", action="store_true", help="bump now (a manual dispatch)")
    run.add_argument(
        "--dry-run",
        action="store_true",
        help="with --force: rewrite the working tree and run `uv lock --upgrade`, print the "
        "diff, and stop: no commit, push, PR or merge",
    )
    run.add_argument("--wait-minutes", type=float, default=45)
    run.add_argument("--poll-seconds", type=float, default=60)
    args = ap.parse_args(argv)
    if args.cmd == "plan":
        return cmd_plan(args)
    if not args.api or not args.repo:
        ap.error("run needs --api and --repo (or GITHUB_API_URL and GITHUB_REPOSITORY)")
    return cmd_run(args)


if __name__ == "__main__":
    sys.exit(main())
