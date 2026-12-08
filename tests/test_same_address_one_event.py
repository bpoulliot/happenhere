"""Item 32: one batch listing one show under two venue NAMES of one building is one event.

A ticketing platform can hold two venue records for one building (two names of one theater):
the same street address line and postal code, another name and another coordinate. Item 28
merges two ids only when the dedup hash (title + day + venue name) matches, so another venue
name was another event. Every source here is a fake scraper over a synthetic batch on
``example.com`` hosts; the address is invented.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from app import db
from app.config import Config
from app.dedup import normalise_postal, normalise_street, upsert_events
from app.jobs import run_single_scraper
from app.models import Event, Source
from app.scrapers import registry, ticketmaster
from app.scrapers.base import BaseScraper, EventData

DAY = (datetime.now() + timedelta(days=12)).replace(second=0, microsecond=0)
EARLY, LATE = DAY.replace(hour=19, minute=0), DAY.replace(hour=21, minute=30)
TICKETS = "https://tickets.example.com/events"
BATCHES: dict[str, list[EventData]] = {}
FIRST, SECOND = "Example Theater", "Example Theatre-NY"


class _Fake(BaseScraper):
    SOURCE_TYPE = "fake_item32"

    def __init__(self, config, source_url: str = "", venue_name: str = ""):
        super().__init__(config)
        self.url = source_url

    def scrape(self) -> list[EventData]:
        return list(BATCHES[self.url])


@pytest.fixture
def run(monkeypatch, tmp_path):
    db.init_db(tmp_path / "same_address.db")
    monkeypatch.setattr("app.jobs.get_config", lambda: Config())
    monkeypatch.setattr("app.jobs._backfill_pexels_images", lambda: None)
    registry.register_type("fake_item32", _Fake, "Fake")
    yield
    registry.unregister_type("fake_item32")
    BATCHES.clear()


def _add_source(name: str = "tickets", url: str = TICKETS) -> int:
    with db.get_session() as s:
        src = Source(name=name, display_name=name, type="fake_item32", url=url, enabled=True)
        s.add(src)
        s.commit()
        return src.id


def _show(
    start,
    uid,
    venue=FIRST,
    street="12 W. Example Street",
    postal="01234",
    title="Synthetic Comic",
):
    return EventData(
        title=title,
        start_dt=start,
        venue_name=venue,
        venue_street=street,
        venue_postal=postal,
        url=f"{TICKETS}/e/{uid}",
        source_uid=uid,
    )


def _shown() -> list[tuple]:
    with db.get_session() as s:
        return sorted(
            (e.title, e.start_dt, e.venue_name)
            for e in s.query(Event).filter(Event.retired_at.is_(None))
        )


def _upsert(events):
    src_id = _add_source()
    with db.get_session() as s:
        return upsert_events(s, events, src_id)


def test_two_venue_names_one_address_one_start_are_one_row(run):
    new, updated = _upsert(
        [_show(EARLY, "A1"), _show(EARLY, "B2", venue=SECOND, street="12 West Example St")]
    )
    assert (new, updated) == (1, 1)
    assert _shown() == [("Synthetic Comic", EARLY, FIRST)]  # the first name is kept


def test_the_same_address_at_another_start_is_another_show(run):
    new, _ = _upsert([_show(EARLY, "A1"), _show(LATE, "B2", venue=SECOND)])
    assert new == 2


def test_the_same_title_and_start_at_two_addresses_are_two_events(run):
    new, _ = _upsert(
        [
            _show(EARLY, "A1"),
            _show(EARLY, "B2", venue="Other Hall", street="99 Other Avenue"),
            _show(EARLY, "C3", venue="Third Hall", postal="55555"),  # same street, another ZIP
        ]
    )
    assert new == 3


def test_the_same_address_and_start_with_another_title_is_another_event(run):
    new, _ = _upsert([_show(EARLY, "A1"), _show(EARLY, "B2", venue=SECOND, title="Other Comic")])
    assert new == 2


@pytest.mark.parametrize("street,postal", [("", "01234"), (None, "01234"), ("12 W Example St", "")])
def test_an_empty_address_never_merges(run, street, postal):
    new, _ = _upsert(
        [
            _show(EARLY, "A1", street=street, postal=postal),
            _show(EARLY, "B2", venue=SECOND, street=street, postal=postal),
        ]
    )
    assert new == 2


def test_a_second_run_of_the_batch_adds_nothing_and_retires_nothing(run):
    _add_source()
    BATCHES[TICKETS] = [_show(EARLY, "A1"), _show(EARLY, "B2", venue=SECOND)]
    assert run_single_scraper("tickets")["new"] == 1
    result = run_single_scraper("tickets")
    assert (result["new"], result["retired"]) == (0, 0)
    assert _shown() == [("Synthetic Comic", EARLY, FIRST)]


def test_a_second_run_in_the_other_order_adds_nothing(run):
    """The API may list the two venue records in either order; the stored row is the first run's."""
    _add_source()
    first, second = _show(EARLY, "A1"), _show(EARLY, "B2", venue=SECOND)
    BATCHES[TICKETS] = [first, second]
    assert run_single_scraper("tickets")["new"] == 1
    BATCHES[TICKETS] = [second, first]
    result = run_single_scraper("tickets")
    assert (result["new"], result["retired"]) == (0, 0)
    assert _shown() == [("Synthetic Comic", EARLY, FIRST)]


def test_a_second_run_that_returns_only_the_second_id_retires_the_first(run):
    """Across runs the old row retires on the next successful run (item 25), as in item 28."""
    _add_source()
    BATCHES[TICKETS] = [_show(EARLY, "A1"), _show(EARLY, "B2", venue=SECOND)]
    run_single_scraper("tickets")
    BATCHES[TICKETS] = [_show(EARLY, "B2", venue=SECOND), _show(LATE, "C3")]
    run_single_scraper("tickets")
    assert _shown() == [
        ("Synthetic Comic", EARLY, SECOND),
        ("Synthetic Comic", LATE, FIRST),
    ]


# --- the normalisation, and the Ticketmaster parser that fills the fields -----------------------


@pytest.mark.parametrize(
    "a,b",
    [
        ("12 W. Example St.", "12 west example street"),
        ("  3  Main   Ave ", "3 MAIN AVENUE"),
        ("7 N Example Blvd, Suite 2", "7 north example boulevard suite 2"),
    ],
)
def test_street_abbreviations_and_punctuation_normalise_alike(a, b):
    assert normalise_street(a) == normalise_street(b) != ""


def test_different_streets_normalise_differently():
    assert normalise_street("12 W Example St") != normalise_street("12 E Example St")
    assert normalise_street("12 Example St") != normalise_street("12 Example Ave")


def test_postal_codes():
    assert normalise_postal(" 01234 ") == normalise_postal("01234-5678") == "01234"
    assert normalise_postal("") == normalise_postal(None) == ""


def test_the_ticketmaster_parser_fills_street_and_postal():
    raw = {
        "id": "vvSyntheticEv1",
        "name": "Synthetic Comic",
        "dates": {"start": {"dateTime": "2031-03-02T02:30:00Z"}},
        "_embedded": {
            "venues": [
                {
                    "name": FIRST,
                    "address": {"line1": "12 W. Example Street"},
                    "postalCode": "01234",
                    "city": {"name": "Exampleton"},
                    "state": {"stateCode": "EX"},
                }
            ]
        },
    }
    ev = ticketmaster._parse_event(raw)
    assert (ev.venue_street, ev.venue_postal) == ("12 W. Example Street", "01234")
    assert ev.venue_addr == "12 W. Example Street, Exampleton, EX"
    del raw["_embedded"]["venues"][0]["postalCode"]
    assert not ticketmaster._parse_event(raw).venue_postal
