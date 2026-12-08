"""`scripts/bump_pins.py`: the scheduled "bump pins" PR (roadmap 37, ~/docker I320).

Hermetic: the files are copies of the real ones in `tmp_path`, the resolvers and
GitHub are fakes, and `uv lock --upgrade` is a stand-in script that edits a fixture
lock. What the network answers is checked by the script itself at run time (the uv
resolver cross-checks the installer against the release's own sha256); this file
holds what it DOES with the answers.
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

_spec = importlib.util.spec_from_file_location("bump_pins", ROOT / "scripts" / "bump_pins.py")
bp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bp)

FILES = sorted(
    {s.path for sites in bp.PINS.values() for s in sites}
    | {str(p.relative_to(ROOT)) for p in (ROOT / bp.WORKFLOW_DIR).glob("*.yml")}
)
SHA = "a" * 40


def real_actions() -> dict[str, str]:
    return bp.read_actions(ROOT)


def new_values() -> dict[str, str]:
    """A value for every pin the real tree has, all different from today's."""
    new = {
        "uv_version": "9.9.9",
        "uv_installer_sha256": "1" * 64,
        "gitleaks_release": "9.8.0",
        "gitleaks_tarball_sha256": "2" * 64,
        "trivy_release": "9.1.0",
        "trivy_tarball_sha256": "3" * 64,
        "python_digest": "6" * 64,
        "buildkit_digest": "7" * 64,
    }
    for i, name in enumerate(real_actions()):
        new[name] = f"{i:02x}".rjust(40, "e") + " v99.0.0"
    return new


NEW = new_values()


def git(repo: Path, *args: str) -> str:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.invalid",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.invalid",
    }
    return subprocess.run(
        ["git", *args], cwd=repo, env=env, capture_output=True, text=True, check=True
    ).stdout


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    """A git repo holding copies of every file the script reads, plus a lock."""
    for rel in FILES:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, tmp_path / rel)
    (tmp_path / "uv.lock").write_text('version = 1\n[[package]]\nname = "ruff"\nversion = "1.0"\n')
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "fixture")
    return tmp_path


def snapshot(root: Path) -> dict[str, bytes]:
    return {rel: (root / rel).read_bytes() for rel in FILES}


# ---- the rewrite ------------------------------------------------------------


def test_every_real_pin_has_a_new_value_in_the_fixture():
    assert set(NEW) == set(bp.read_pins(ROOT))


def test_rewriting_the_current_values_changes_nothing(tree):
    before = snapshot(tree)
    assert bp.rewrite(tree, bp.read_pins(tree)) == []
    assert snapshot(tree) == before


def test_rewriting_new_values_moves_every_copy_and_nothing_else(tree):
    before = snapshot(tree)
    old = bp.read_pins(tree)
    changed = bp.rewrite(tree, NEW)
    assert bp.read_pins(tree) == NEW
    after = snapshot(tree)
    assert set(changed) == {rel for rel in FILES if after[rel] != before[rel]}
    # every changed line is a pin line: the old value gone, the new one in its place
    for rel in changed:
        a, b = before[rel].decode().splitlines(), after[rel].decode().splitlines()
        assert len(a) == len(b), rel
        for x, y in zip(a, b, strict=True):
            if x != y:
                assert any(old[k].split()[0] in x and NEW[k].split()[0] in y for k in NEW), (
                    rel,
                    x,
                    y,
                )
    assert bp.rewrite(tree, NEW) == []  # idempotent


def test_an_action_used_twice_moves_in_every_file(tree):
    uses = {k for k in NEW if k.startswith(bp.ACTION_PREFIX)}
    assert "action:actions/checkout" in uses
    bp.rewrite(tree, NEW)
    new_sha = NEW["action:actions/checkout"].split()[0]
    hits = [
        rel
        for rel in bp.workflow_files(tree)
        if f"actions/checkout@{new_sha} # v99.0.0" in (tree / rel).read_text()
    ]
    assert len(hits) >= 3, hits


def test_a_pin_that_stopped_matching_is_loud_not_a_no_op(tree):
    ci = tree / bp.CI
    ci.write_text(ci.read_text().replace("UV_VERSION:", "UV_VER:"))
    with pytest.raises(ValueError, match="uv_version"):
        bp.read_pins(tree)
    with pytest.raises(ValueError, match="uv_version"):
        bp.rewrite(tree, NEW)
    with pytest.raises(ValueError, match="no `uses: nobody/nothing"):
        bp.rewrite(tree, {"action:nobody/nothing": f"{SHA} v1.0.0"})


def test_copies_that_disagree_are_refused(tree):
    dockerfile = tree / bp.DOCKERFILE
    old = bp.read_pins(tree)["uv_version"]
    dockerfile.write_text(
        dockerfile.read_text().replace(f"ARG UV_VERSION={old}", "ARG UV_VERSION=0.0.1")
    )
    with pytest.raises(ValueError, match="disagrees"):
        bp.read_pins(tree)


def test_half_bumped_actions_are_refused(tree):
    ci = tree / bp.CI
    text = ci.read_text()
    sha = bp.read_actions(tree)["action:actions/checkout"].split()[0]
    ci.write_text(text.replace(sha, "b" * 40, 1))
    with pytest.raises(ValueError, match="actions/checkout disagrees"):
        bp.read_pins(tree)


# ---- which release an action moves to --------------------------------------


@pytest.mark.parametrize(
    ("tags", "current", "want"),
    [
        (["v7.0.1", "v7.1.0", "v7.1.0-rc1", "v8.0.0", "v7", "v6.9.9"], "v7.0.1", "v7.1.0"),
        (["v3.39.5", "v3.9.0", "v4.1.0", "v3"], "v3.39.5", "v3.39.5"),  # numeric, not lexical
        (["v0.36.0", "v0.9.0"], "v0.30.0", "v0.36.0"),
    ],
)
def test_newest_in_major(tags, current, want):
    assert bp.newest_in_major(tags, current) == want


def test_newest_in_major_with_no_candidate_is_an_error():
    with pytest.raises(ValueError, match="major 7"):
        bp.newest_in_major(["v8.0.0", "v7"], "v7.0.1")


def test_resolve_action_returns_the_commit_of_that_tag(monkeypatch):
    monkeypatch.setattr(
        bp, "_tag_refs", lambda repo: {"v7.0.1": "c" * 40, "v7.2.0": "d" * 40, "v8.0.0": "e" * 40}
    )
    assert bp.resolve_action("a/b", f"{'c' * 40} v7.0.1") == f"{'d' * 40} v7.2.0"


# ---- the release checksums (gitleaks, Trivy) ---------------------------------


class FakeResponse:
    def __init__(self, body: bytes):
        self.body = body

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_release_sha256_is_read_from_the_checksums_file_for_exactly_that_tarball(monkeypatch):
    sums = (
        f"{'a' * 64}  tool_1.2.3_linux_arm64.tar.gz\n"
        f"{'b' * 64}  tool_1.2.3_linux_x64.tar.gz\n"
        f"{'c' * 64}  tool_1.2.3_linux_x64.tar.gz.sigstore.json\n"
    )
    seen = []
    monkeypatch.setattr(
        bp, "_get", lambda url, *a, **k: seen.append(url) or FakeResponse(sums.encode())
    )
    got = bp._release_tarball_sha256(
        "o/tool", "1.2.3", "tool_1.2.3_linux_x64.tar.gz", "tool_1.2.3_checksums.txt"
    )
    assert got == "b" * 64
    assert seen == ["https://github.com/o/tool/releases/download/v1.2.3/tool_1.2.3_checksums.txt"]


@pytest.mark.parametrize(
    "sums", ["", f"{'a' * 64}  other.tar.gz\n", "nothex  tool_1.2.3_linux_x64.tar.gz\n"]
)
def test_a_checksums_file_without_the_tarball_is_an_error_not_a_guess(monkeypatch, sums):
    monkeypatch.setattr(bp, "_get", lambda url, *a, **k: FakeResponse(sums.encode()))
    with pytest.raises(ValueError, match="no single sha256"):
        bp._release_tarball_sha256(
            "o/tool", "1.2.3", "tool_1.2.3_linux_x64.tar.gz", "tool_1.2.3_checksums.txt"
        )


def test_gitleaks_and_trivy_resolve_the_tarballs_ci_downloads(monkeypatch):
    asked = []
    monkeypatch.setattr(bp, "_latest_release", lambda repo: "v4.5.6")
    monkeypatch.setattr(bp, "_release_tarball_sha256", lambda *a: asked.append(a) or "d" * 64)
    assert bp.resolve_gitleaks() == ("4.5.6", "d" * 64)
    assert bp.resolve_trivy() == ("4.5.6", "d" * 64)
    assert [a[2] for a in asked] == [
        "gitleaks_4.5.6_linux_x64.tar.gz",
        "trivy_4.5.6_Linux-64bit.tar.gz",
    ]
    ci = (ROOT / bp.CI).read_text()  # the names CI downloads are the names resolved here
    assert "gitleaks_${GITLEAKS_RELEASE}_linux_x64.tar.gz" in ci
    assert "trivy_${TRIVY_RELEASE}_Linux-64bit.tar.gz" in ci


# ---- the check gate ----------------------------------------------------------

GREEN = {c: "success" for c in bp.REQUIRED} | {"Docs-only detector": "skipped"}


@pytest.mark.parametrize(
    ("statuses", "want"),
    [
        (GREEN, "green"),
        ({}, "pending"),  # CI not started is not green
        ({c: "success" for c in bp.REQUIRED[:-1]}, "pending"),  # a required check absent
        (GREEN | {"CodeQL": "pending"}, "pending"),
        (GREEN | {"Tests (Python 3.12)": "failure"}, "red"),
        (GREEN | {"CodeQL": "cancelled"}, "red"),
        (GREEN | {"CodeQL": "action_required"}, "red"),
        (GREEN | {"Lint & Security": "pending", "CodeQL": "failure"}, "red"),
        (GREEN | {"Publish to GHCR": "skipped"}, "green"),  # a PR never publishes
    ],
)
def test_checks_state(statuses, want):
    assert bp.checks_state(statuses) == want


def test_check_runs_map_to_states():
    class Fake(bp.GitHub):
        def call(self, method, path, body=None):
            assert method == "GET" and path.startswith("/commits/abc/check-runs")
            return {
                "check_runs": [
                    {"name": "Tests (Python 3.12)", "status": "completed", "conclusion": "success"},
                    {"name": "CodeQL", "status": "in_progress", "conclusion": None},
                    {"name": "Docker Build & Scan", "status": "queued", "conclusion": None},
                    {"name": "Docs-only detector", "status": "completed", "conclusion": "skipped"},
                ]
            }

    assert Fake("https://x.invalid", "o/r", "t").statuses("abc") == {
        "Tests (Python 3.12)": "success",
        "CodeQL": "pending",
        "Docker Build & Scan": "pending",
        "Docs-only detector": "skipped",
    }


class FakeGitHub:
    def __init__(self, statuses, head=SHA, base="main", moves=True, prs=()):
        self.st, self.head, self.base, self.moves = statuses, head, base, moves
        self.prs = list(prs)
        self.main = "m" * 40
        self.merged: list[tuple[int, str]] = []
        self.created: list[dict] = []

    def open_bump_prs(self):
        return self.prs

    def pull(self, n):
        return {"number": n, "head": {"sha": self.head}, "base": {"ref": self.base}}

    def statuses(self, sha):
        st = self.st(sha) if callable(self.st) else self.st
        return dict(st)

    def branch_sha(self, name):
        return self.main

    def commit_parents(self, sha):
        return ["m" * 40, self.head]

    def merge(self, n, sha):
        self.merged.append((n, sha))
        if self.moves:
            self.main = "n" * 40

    def create_pr(self, title, body, head, base):
        self.created.append({"title": title, "body": body, "head": head, "base": base})
        return {"number": 7, "head": {"ref": head}}


def test_settle_merges_green_pinned_to_the_head_sha():
    g = FakeGitHub(GREEN)
    assert bp.settle(g, {"number": 5}, "main", 0, 0) == "merged"
    assert g.merged == [(5, SHA)]


def test_settle_leaves_red_and_pending():
    red = FakeGitHub(GREEN | {"Tests (Python 3.12)": "failure"})
    assert bp.settle(red, {"number": 5}, "main", 0, 0) == "red"
    pending = FakeGitHub({})
    assert bp.settle(pending, {"number": 5}, "main", 0, 0) == "pending"
    assert red.merged == pending.merged == []


def test_settle_waits_for_pending_then_merges():
    reads = iter([{}, {}, GREEN, GREEN])
    g = FakeGitHub(lambda sha: next(reads))
    naps = []
    assert bp.settle(g, {"number": 5}, "main", 3600, 1, sleep=naps.append) == "merged"
    assert naps == [1, 1] and g.merged == [(5, SHA)]


def test_settle_refuses_a_pr_off_main_and_a_merge_that_did_not_land():
    with pytest.raises(SystemExit, match="targets"):
        bp.settle(FakeGitHub(GREEN, base="feature"), {"number": 5}, "main", 0, 0)
    with pytest.raises(SystemExit, match="reported merged"):
        bp.settle(FakeGitHub(GREEN, moves=False), {"number": 5}, "main", 0, 0)


# ---- the run, with a fixture lock ------------------------------------------


@pytest.fixture
def run_env(tree, monkeypatch, tmp_path_factory):
    """`cmd_run` against the fixture tree: fake resolvers, GitHub and uv."""
    fake_uv = tmp_path_factory.mktemp("uvbin") / "uv"
    fake_uv.write_text(
        f"#!{sys.executable}\n"
        "import sys, pathlib\n"
        "assert sys.argv[1:] == ['lock', '--upgrade'], sys.argv\n"
        "p = pathlib.Path('uv.lock')\n"
        "p.write_text(p.read_text().replace('version = \"1.0\"', 'version = \"2.0\"'))\n"
    )
    fake_uv.chmod(0o755)
    monkeypatch.setattr(bp, "ROOT", tree)
    monkeypatch.setattr(bp, "resolve_all", lambda root=None: dict(NEW))
    monkeypatch.setattr(bp, "install_uv", lambda v, s, d: fake_uv)
    monkeypatch.setattr(bp, "audit_finding", lambda root: False)
    monkeypatch.delenv("PIN_BUMP_TOKEN", raising=False)
    # cmd_run commits; the workflow sets `git config user.*` first, and a CI
    # runner has no identity of its own (git refuses `root@<id>.(none)`).
    for var in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{var}_NAME", "t")
        monkeypatch.setenv(f"GIT_{var}_EMAIL", "t@example.invalid")
    gh = FakeGitHub(GREEN)
    monkeypatch.setattr(bp, "GitHub", lambda api, repo, token: gh)
    return tree, gh


def args(*extra: str):
    ns = argparse.Namespace(
        api="https://api.invalid",
        repo="o/r",
        base="main",
        token_env="PIN_BUMP_TOKEN",  # noqa: S106 - an env var NAME, not a secret
        force=False,
        dry_run=False,
        wait_minutes=0,
        poll_seconds=0,
    )
    for e in extra:
        setattr(ns, e, True)
    return ns


def test_not_due_does_nothing(run_env):
    tree, gh = run_env
    before = snapshot(tree)
    assert bp.cmd_run(args(), today=dt.date(2026, 12, 3)) == 0
    assert snapshot(tree) == before and gh.created == []


def test_due_without_a_token_is_a_red_dry_run(run_env, capsys):
    tree, gh = run_env
    assert bp.cmd_run(args(), today=dt.date(2027, 1, 1)) == 1
    out, err = capsys.readouterr()
    assert "PIN_BUMP_TOKEN" in err
    assert "`trivy_release`" in out and "uv.lock" in out
    assert 'version = "2.0"' in (tree / "uv.lock").read_text()  # the fixture lock moved
    assert gh.created == []
    assert git(tree, "rev-parse", "--abbrev-ref", "HEAD").strip() == "main"


def test_a_pip_audit_finding_makes_it_due(run_env, monkeypatch):
    monkeypatch.setattr(bp, "audit_finding", lambda root: True)
    assert bp.cmd_run(args(), today=dt.date(2026, 12, 3)) == 1  # due, no token


def test_dry_run_rewrites_the_tree_and_does_nothing_else(run_env, monkeypatch, capsys):
    tree, gh = run_env
    monkeypatch.setenv("PIN_BUMP_TOKEN", "t")  # even with a token
    assert bp.cmd_run(args("force", "dry_run"), today=dt.date(2026, 12, 3)) == 0
    out = capsys.readouterr().out
    assert "dry run: nothing committed, pushed or opened" in out and "`uv_version`" in out
    assert bp.read_pins(tree) == NEW and 'version = "2.0"' in (tree / "uv.lock").read_text()
    assert gh.created == [] and gh.merged == []
    assert git(tree, "rev-parse", "--abbrev-ref", "HEAD").strip() == "main"
    assert git(tree, "log", "--oneline").count("\n") == 1  # no commit was made


def test_due_with_a_token_opens_the_dated_pr_and_merges_it(run_env, monkeypatch, tmp_path_factory):
    tree, gh = run_env
    remote = tmp_path_factory.mktemp("remote")
    git(remote, "init", "-q", "--bare")
    git(tree, "remote", "add", "origin", str(remote))
    monkeypatch.setenv("PIN_BUMP_TOKEN", "t")
    assert bp.cmd_run(args("force"), today=dt.date(2026, 12, 9)) == 0
    (pr,) = gh.created
    assert pr["head"] == "bump/pins-20261209" and pr["base"] == "main"
    assert pr["title"] == "bump pins 2026-12-09"
    assert "dispatched by hand" in pr["body"] and "`python_digest`" in pr["body"]
    assert git(remote, "rev-parse", "bump/pins-20261209").strip()
    assert gh.merged == [(7, SHA)]


def test_an_open_bump_pr_is_settled_and_no_second_one_opens(run_env, monkeypatch):
    tree, gh = run_env
    gh.prs = [{"number": 3, "head": {"ref": "bump/pins-20261201"}}]
    monkeypatch.setenv("PIN_BUMP_TOKEN", "t")
    before = snapshot(tree)
    assert bp.cmd_run(args("force"), today=dt.date(2027, 1, 1)) == 0
    assert gh.merged == [(3, SHA)] and gh.created == []
    assert snapshot(tree) == before


def test_nothing_moved_opens_nothing(run_env, monkeypatch):
    tree, gh = run_env
    monkeypatch.setattr(bp, "resolve_all", lambda root=None: bp.read_pins(tree))
    (tree / "uv.lock").write_text('version = 1\n[[package]]\nname = "ruff"\nversion = "2.0"\n')
    git(tree, "commit", "-q", "-am", "lock current")
    monkeypatch.setenv("PIN_BUMP_TOKEN", "t")
    assert bp.cmd_run(args("force"), today=dt.date(2027, 1, 1)) == 0
    assert gh.created == []
