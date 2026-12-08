"""Roadmap 16: the token measurement script. No network: the transport is injected."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "mea", ROOT / "scripts" / "measure_eventbrite_api.py"
)
mea = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mea)

SECRET = "SYNTHETICTOKEN123"


def _fetch(events):
    seen = []

    def fetch(path, token):
        assert token == SECRET
        seen.append(path)
        if path == "users/me/":
            return 200, {"id": "9"}
        if path == "users/me/organizations/":
            return 200, {"organizations": [{"id": "100"}]}
        return events.get(path, (404, None))

    fetch.seen = seen
    return fetch


def _token(tmp_path, text=f"{SECRET}\n"):
    p = tmp_path / "token"
    p.write_text(text)
    return p


def test_the_built_in_self_test_passes():
    mea.self_test()


def test_the_self_test_fails_when_the_classifier_is_broken(monkeypatch):
    monkeypatch.setattr(mea, "classify", lambda owned, calls: "inconclusive")
    with pytest.raises(AssertionError):
        mea.self_test()
    monkeypatch.setattr(mea, "classify", lambda owned, calls: "reads_foreign")
    with pytest.raises(AssertionError):
        mea.self_test()


def test_a_run_writes_a_report_without_the_token_or_titles(tmp_path, capsys):
    ev = {"id": "1", "organization_id": "555", "name": {"text": "Synthetic Show Title"}}
    fetch = _fetch({"venues/77/events/": (200, {"events": [ev]})})
    out = tmp_path / "out"
    rc = mea.main(
        [
            "--token-file",
            str(_token(tmp_path)),
            "--out",
            str(out),
            "--venue-id",
            "77",
            "--delay",
            "0",
        ],
        fetch=fetch,
    )
    assert rc == 0
    (report,) = out.glob("eventbrite-api-*.json")
    text = report.read_text()
    assert json.loads(text)["verdict"] == "reads_foreign"
    assert SECRET not in text and "Synthetic Show Title" not in text
    assert SECRET not in capsys.readouterr().out
    assert fetch.seen == ["users/me/", "users/me/organizations/", "venues/77/events/"]


def test_a_rejected_token_makes_no_events_call(tmp_path):
    seen = []

    def fetch(path, token):
        seen.append(path)
        return 401, None

    rc = mea.main(
        [
            "--token-file",
            str(_token(tmp_path)),
            "--out",
            str(tmp_path / "o"),
            "--venue-id",
            "1",
            "--delay",
            "0",
        ],
        fetch=fetch,
    )
    assert rc == 0 and seen == ["users/me/"]
    (report,) = (tmp_path / "o").glob("*.json")
    assert json.loads(report.read_text())["verdict"] == "token_rejected"


def test_a_missing_token_file_is_refused_without_a_request(tmp_path, capsys):
    def fetch(path, token):
        pytest.fail("requested")

    rc = mea.main(
        ["--token-file", str(tmp_path / "nope"), "--out", str(tmp_path / "o"), "--venue-id", "1"],
        fetch=fetch,
    )
    assert rc == 2 and "does not exist" in capsys.readouterr().err


@pytest.mark.parametrize("text", ["", "two\nlines\n", "has space\n"])
def test_a_malformed_token_file_is_refused(tmp_path, text):
    with pytest.raises(mea.Refused):
        mea.read_token(str(_token(tmp_path, text)))


def test_the_report_may_not_be_written_inside_the_repository():
    with pytest.raises(mea.Refused):
        mea.check_out_dir(ROOT / "docs" / "measurements")
    assert mea.check_out_dir(Path("/tmp/somewhere-else")) == Path("/tmp/somewhere-else").resolve()


def test_no_ids_or_too_many_ids_are_refused(tmp_path):
    with pytest.raises(mea.Refused):
        mea.measure(_fetch({}), SECRET, [], [], delay=0)
    with pytest.raises(mea.Refused):
        mea.measure(_fetch({}), SECRET, [str(i) for i in range(mea.MAX_IDS + 1)], [], delay=0)


def test_a_429_stops_the_run(tmp_path):
    fetch = _fetch({"venues/1/events/": (429, None), "venues/2/events/": (200, {"events": []})})
    result = mea.measure(fetch, SECRET, ["1", "2"], [], delay=0)
    assert "venues/2/events/" not in fetch.seen
    assert result["calls"][-1]["status"] == 429 and result["verdict"] == "inconclusive"
