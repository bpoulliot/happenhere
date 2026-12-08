#!/usr/bin/env python3
"""Measure what an Eventbrite private token reads (roadmap 16, question 2).

The open question: does `GET /v3/venues/{id}/events/` (or `/v3/organizations/{id}/events/`)
return public events of venues and organizations the token's own account does NOT own? If it
does, an `eventbrite_venue` source type could follow the `ticketmaster_venue` pattern
(roadmap 12). If it only returns the account's own events, the API is no path for a regional
or per-venue reader and only the distribution partner program remains.

This script only measures; it adds no source type and writes no application state.

    python3 scripts/measure_eventbrite_api.py --self-test
    python3 scripts/measure_eventbrite_api.py --token-file PATH --out DIR \\
        [--venue-id ID ...] [--organization-id ID ...] [--delay SECONDS]

* The token is read from `--token-file` (or `$EVENTBRITE_TOKEN_FILE`): one line, never printed,
  never logged, never in the report. An operator creates the file; nothing here does.
* Requests, in order and one at a time: `users/me/` (the token works, whose it is),
  `users/me/organizations/` (the organizations the account OWNS), then one `events/` call per
  venue id and per organization id given (at most `MAX_IDS` ids in all; no paging, no retry).
  A 429 stops the run. At most `MAX_IDS + 2` requests in all, `--delay` apart.
* An event is **foreign** when its `organization_id` is not among the organizations the account
  owns. The verdict is `reads_foreign` only with at least one foreign event in a 200 answer;
  `owned_only` when every returned event is owned; `denied` when every events call was refused;
  otherwise `inconclusive` (no events came back, or the calls disagree). Pick venue ids whose
  organizers are NOT the account's own.
* **The report names venues and events: `--out` must be outside this repository** (the
  deployment's run-output directory); the script refuses a path inside it. It records status
  codes, counts, field names and the verdict, and the ids you gave, never an event title.
* `--self-test` runs the classifier and the report writer against synthetic answers and must
  fail in BOTH directions; a live run does it first and refuses to report if it fails.
* Only api host: eventbriteapi.com, no browser, no scraping.

Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

API = "https://www.eventbriteapi.com/v3"
MAX_IDS = 8
ROOT = Path(__file__).resolve().parents[1]

# fetch(path, token) -> (HTTP status, decoded JSON body or None)
Fetch = Callable[[str, str], tuple[int, dict | None]]


class Refused(Exception):
    """Something is wrong with the inputs; the message says what (never includes the token)."""


def read_token(path: str) -> str:
    p = Path(path).expanduser()
    if not p.is_file():
        raise Refused(f"token file {str(p)!r} does not exist: an operator creates it")
    lines = [ln.strip() for ln in p.read_text().splitlines() if ln.strip()]
    if len(lines) != 1 or " " in lines[0]:
        raise Refused("token file must hold exactly one line, the token")
    return lines[0]


def check_out_dir(out: Path) -> Path:
    out = out.expanduser().resolve()
    if out == ROOT or ROOT in out.parents:
        raise Refused("--out is inside this repository: the report names venues and events")
    return out


def http_fetch(path: str, token: str) -> tuple[int, dict | None]:
    req = urllib.request.Request(  # noqa: S310 — a fixed https API host
        f"{API}/{path.lstrip('/')}",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:  # noqa: S310  # nosec B310
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"null")
        except ValueError:
            return e.code, None


def classify(owned_orgs: set[str], calls: list[dict]) -> str:
    """The verdict over the events calls: `reads_foreign`, `owned_only`, `denied`, `inconclusive`."""
    if not calls:
        return "inconclusive"
    if any(c["status"] == 200 and c["foreign"] > 0 for c in calls):
        return "reads_foreign"
    if all(c["status"] in (401, 403, 404) for c in calls):
        return "denied"
    returned = [c for c in calls if c["status"] == 200 and c["events"] > 0]
    ok = [c for c in calls if c["status"] == 200]
    if returned and len(ok) == len(calls) and all(c["foreign"] == 0 for c in returned):
        return "owned_only"
    return "inconclusive"


def _events_call(kind: str, id_: str, owned: set[str], fetch: Fetch, token: str) -> dict:
    status, body = fetch(f"{kind}/{id_}/events/", token)
    events = (body or {}).get("events") if status == 200 and isinstance(body, dict) else None
    events = events if isinstance(events, list) else []
    foreign = sum(1 for e in events if str(e.get("organization_id", "")) not in owned)
    fields = sorted({k for e in events for k in e}) if events else []
    return {
        "kind": kind,
        "id": id_,
        "status": status,
        "events": len(events),
        "foreign": foreign,
        "fields": fields,
    }


def measure(
    fetch: Fetch, token: str, venues: list[str], orgs: list[str], delay: float = 1.0
) -> dict:
    if not venues and not orgs:
        raise Refused("give at least one --venue-id or --organization-id")
    if len(venues) + len(orgs) > MAX_IDS:
        raise Refused(f"at most {MAX_IDS} ids in one run")
    me_status, me = fetch("users/me/", token)
    if me_status != 200:
        return {"token_ok": False, "me_status": me_status, "verdict": "token_rejected", "calls": []}
    time.sleep(delay)
    o_status, o_body = fetch("users/me/organizations/", token)
    owned = {
        str(o.get("id"))
        for o in ((o_body or {}).get("organizations") or [])
        if o_status == 200 and isinstance(o, dict)
    }
    calls: list[dict] = []
    for kind, ids in (("venues", venues), ("organizations", orgs)):
        for id_ in ids:
            time.sleep(delay)
            call = _events_call(kind, id_, owned, fetch, token)
            calls.append(call)
            if call["status"] == 429:
                break
        if calls and calls[-1]["status"] == 429:
            break
    return {
        "token_ok": True,
        "me_status": me_status,
        "owned_organizations": len(owned),
        "organizations_status": o_status,
        "calls": calls,
        "verdict": classify(owned, calls),
    }


def self_test() -> None:
    """The classifier against synthetic answers: each verdict must be reachable AND each different."""

    def ev(org: str) -> dict:
        return {"id": "1", "organization_id": org, "name": {"text": "synthetic"}}

    def run(answers: dict[str, tuple[int, dict | None]], venues=("v1",), orgs=()) -> dict:
        def fake(path: str, token: str):
            assert token == "synthetic-token"
            return answers.get(path, (404, None))

        return measure(fake, "synthetic-token", list(venues), list(orgs), delay=0)

    base = {
        "users/me/": (200, {"id": "9"}),
        "users/me/organizations/": (200, {"organizations": [{"id": "100"}]}),
    }
    cases = {
        "reads_foreign": {**base, "venues/v1/events/": (200, {"events": [ev("100"), ev("555")]})},
        "owned_only": {**base, "venues/v1/events/": (200, {"events": [ev("100")]})},
        "denied": {**base, "venues/v1/events/": (403, {"error": "NOT_AUTHORIZED"})},
        "inconclusive": {**base, "venues/v1/events/": (200, {"events": []})},
        "token_rejected": {"users/me/": (401, {"error": "INVALID_AUTH"})},
    }
    got = {want: run(answers)["verdict"] for want, answers in cases.items()}
    wrong = {w: g for w, g in got.items() if w != g}
    if wrong:
        raise AssertionError(f"self-test: wanted verdict -> got {wrong}")
    if len(set(got.values())) != len(cases):  # things that must differ, differ
        raise AssertionError("self-test: two different answers gave one verdict")
    # a 429 stops the run: the second venue is never asked
    asked: list[str] = []

    def stop(path: str, token: str):
        asked.append(path)
        return (200, {"id": "9"}) if path == "users/me/" else (429, None)

    measure(stop, "synthetic-token", ["v1", "v2"], [], delay=0)
    if any("v2" in a for a in asked):
        raise AssertionError("self-test: a 429 did not stop the run")
    for bad in ((), ("a",) * (MAX_IDS + 1)):  # degenerate input is refused, not reported
        try:
            run(base, venues=bad)
        except Refused:
            continue
        raise AssertionError("self-test: degenerate ids were accepted")


def write_report(out: Path, result: dict) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"eventbrite-api-{time.strftime('%Y%m%d-%H%M%S')}.json"
    path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return path


def main(argv: list[str] | None = None, fetch: Fetch = http_fetch) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--token-file", default=os.environ.get("EVENTBRITE_TOKEN_FILE"))
    ap.add_argument("--out", type=Path)
    ap.add_argument("--venue-id", action="append", default=[])
    ap.add_argument("--organization-id", action="append", default=[])
    ap.add_argument("--delay", type=float, default=1.0)
    args = ap.parse_args(argv)
    try:
        self_test()
        if args.self_test:
            print(
                "self-test: ok (every verdict reached, all different, 429 stops, degenerate refused)"
            )
            return 0
        if not args.token_file or args.out is None:
            raise Refused("--token-file (or $EVENTBRITE_TOKEN_FILE) and --out are required")
        out = check_out_dir(args.out)
        token = read_token(args.token_file)
        result = measure(fetch, token, args.venue_id, args.organization_id, args.delay)
        path = write_report(out, result)
    except Refused as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    except AssertionError as e:
        print(f"self-test FAILED, nothing measured: {e}", file=sys.stderr)
        return 3
    print(f"verdict: {result['verdict']} ({len(result['calls'])} events calls); report: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
