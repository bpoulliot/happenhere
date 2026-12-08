"""Roadmap 08 (c): a release is a version-bump PR, and the tag follows the merge.

`main` refuses a direct push, so `release.yml` may never push to it. `scripts/release.py`
holds every decision (next version, refusals); the workflow only calls it. No test here
touches git, GitHub or the network.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("release", ROOT / "scripts" / "release.py")
release = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(release)

WF = (ROOT / ".github" / "workflows" / "release.yml").read_text()


# ---- the version arithmetic ---------------------------------------------------


@pytest.mark.parametrize(
    "old,bump,new",
    [
        ("0.1.0", "patch", "0.1.1"),
        ("0.1.9", "minor", "0.2.0"),
        ("1.2.3", "major", "2.0.0"),
        ("0.9.9", "patch", "0.9.10"),
    ],
)
def test_next_version(old, bump, new):
    assert release.next_version(old, bump) == new


@pytest.mark.parametrize("old", ["", "1.2", "v1.2.3", "1.2.3-rc1", "1.2.x", "a.b.c"])
def test_a_malformed_version_file_is_refused(old):
    with pytest.raises(ValueError):
        release.next_version(old, "patch")


def test_an_unknown_bump_is_refused():
    with pytest.raises(ValueError):
        release.next_version("1.2.3", "huge")


# ---- the plan for the version-bump PR -------------------------------------------


def test_plan_names_branch_tag_and_title():
    p = release.plan("0.1.0", "minor", tags=[])
    assert p == {
        "old": "0.1.0",
        "new": "0.2.0",
        "tag": "v0.2.0",
        "branch": "release/v0.2.0",
        "title": "chore: release v0.2.0",
    }


def test_plan_refuses_a_version_whose_tag_exists():
    with pytest.raises(release.Refused, match="v0.1.1"):
        release.plan("0.1.0", "patch", tags=["v0.1.0", "v0.1.1"])


def test_plan_refuses_a_version_below_the_latest_tag():
    # VERSION lags the tags (a hand-tagged release): bumping it would open a PR for a
    # release that is older than one already out.
    with pytest.raises(release.Refused, match="v1.0.0"):
        release.plan("0.1.0", "patch", tags=["v1.0.0"])


def test_non_version_tags_are_ignored():
    p = release.plan("0.1.0", "patch", tags=["latest", "v1", "nightly-2026"])
    assert p["new"] == "0.1.1"


# ---- tagging after the merge ----------------------------------------------------


def test_tag_is_wanted_for_a_version_no_tag_has():
    assert release.tag_wanted("0.2.0", tags=["v0.1.0"]) == "v0.2.0"
    assert release.tag_wanted("0.1.0", tags=[]) == "v0.1.0"


def test_no_tag_when_it_exists_so_a_rerun_is_a_no_op():
    assert release.tag_wanted("0.2.0", tags=["v0.2.0"]) is None


def test_no_tag_when_version_went_backwards():
    # a revert of the VERSION file, or an edit that lowers it, tags nothing
    assert release.tag_wanted("0.1.0", tags=["v0.2.0"]) is None


# ---- a real run only from main ----------------------------------------------------


def test_a_real_run_off_main_is_refused_but_a_dry_run_is_not():
    with pytest.raises(release.Refused, match="main"):
        release.check_ref("item-08-release", dry_run=False)
    release.check_ref("item-08-release", dry_run=True)
    release.check_ref("main", dry_run=False)


# ---- the workflow: main is never pushed to ------------------------------------------


def test_the_workflow_never_pushes_to_main():
    assert not re.search(r"git push[^\n]*\bmain\b", WF)
    assert not re.search(r"git commit", WF)  # the script commits, on the release branch only


def test_the_workflow_has_a_dry_run_and_the_tag_trigger_is_the_version_file_on_main():
    assert re.search(r"^      dry_run:", WF, re.MULTILINE)
    assert re.search(r"^  push:\n    branches: \[main\]\n    paths: \[VERSION\]$", WF, re.MULTILINE)


def test_the_workflow_calls_the_script_for_both_halves():
    assert "scripts/release.py open" in WF
    assert "scripts/release.py tag" in WF


def test_ci_runs_on_a_release_tag_so_the_versioned_image_is_published():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text()
    assert re.search(r"^  push:\n    branches: \[main\]\n    tags: \[\"v\*\"\] ", ci, re.MULTILINE)
