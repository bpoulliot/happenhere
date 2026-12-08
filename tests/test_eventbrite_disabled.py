"""Roadmap 16 (decided by the owner 2026-12-06): the `eventbrite` type stays, disabled, with a warning.

Eventbrite's Terms of Service 13.1 forbid scraping; the type is a scraper of its search pages.
Nothing here fetches a live site: the scraper is refused before any browser, and the rest is
the admin form, the toggle and the import file.
"""

from __future__ import annotations

import socket
from contextlib import nullcontext

import pytest
import yaml
from fastapi.testclient import TestClient

from app import auth, config, db, netguard, oidc
from app import sources as sio
from app.config import Config
from app.main import app
from app.models import Source
from app.scrapers import eventbrite
from app.scrapers.base import SearchArea


@pytest.fixture(autouse=True)
def dns(monkeypatch):
    """Every host is public (the toggle test of another type resolves its venue URL)."""

    def fake(host, port, *a, **kw):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port))]

    monkeypatch.setattr(netguard.socket, "getaddrinfo", fake)


@pytest.fixture
def client(monkeypatch, tmp_path):
    db.init_db(tmp_path / "app.db")
    cfg = Config()
    cfg.secret_key = "k" * 64
    cfg.password_hash = auth.hash_password("pw")
    monkeypatch.setattr(config, "_cfg", cfg)
    monkeypatch.setattr(config, "load_config", lambda: cfg)
    import app.main as main

    monkeypatch.setattr(main, "load_config", lambda: cfg)
    c = TestClient(app, base_url="https://testserver", follow_redirects=False)
    c.cookies.set(
        oidc.SESSION_COOKIE, auth.create_session("admin", cfg.secret_key, cfg.password_hash)
    )
    return nullcontext(c)


def _row(name="eventbrite") -> Source:
    with db.get_session() as s:
        row = s.query(Source).filter_by(name=name).one()
        s.expunge(row)
        return row


def _set_enabled(value: bool) -> None:
    with db.get_session() as s:
        s.query(Source).filter_by(name="eventbrite").one().enabled = value
        s.commit()


def _form(enabled="off", url=""):
    return {
        "display_name": "Eventbrite",
        "scraper_type": "eventbrite",
        "url": url,
        "enabled": enabled,
    }


# ---- the admin form and the toggle --------------------------------------------------------


def test_the_toggle_refuses_to_enable_the_eventbrite_type(client):
    assert _row().enabled is False  # the seeded regional source
    with client as c:
        r = c.post("/admin/sources/eventbrite/toggle")
    assert r.status_code == 400
    assert "terms" in r.text.lower() and "scrape" in r.text.lower()
    assert _row().enabled is False


def test_the_toggle_still_disables_an_enabled_eventbrite_source(client):
    _set_enabled(True)  # enabled before this rule: turning it off must work
    with client as c:
        r = c.post("/admin/sources/eventbrite/toggle")
    assert r.status_code == 200 and r.json() == {"enabled": False}


def test_the_edit_form_refuses_enabling_but_saves_it_disabled(client):
    with client as c:
        bad = c.post("/admin/sources/eventbrite/update", data=_form(enabled="on"))
        ok = c.post("/admin/sources/eventbrite/update", data={**_form(), "categories": "Music"})
    assert bad.status_code == 400 and "terms" in bad.text.lower()
    assert ok.status_code == 302
    row = _row()
    assert row.enabled is False and row.categories == '["Music"]'


def test_the_create_form_refuses_an_enabled_eventbrite_source_but_stores_a_disabled_one(client):
    with client as c:
        bad = c.post("/admin/sources", data={**_form(enabled="on"), "display_name": "EB two"})
        ok = c.post("/admin/sources", data={**_form(), "display_name": "EB three"})
    assert bad.status_code == 400
    assert ok.status_code == 302
    with db.get_session() as s:
        assert s.query(Source).filter_by(display_name="EB two").first() is None
        assert s.query(Source).filter_by(display_name="EB three").one().enabled is False


def test_other_types_enable_as_before(client):
    with db.get_session() as s:
        s.add(
            Source(
                name="x",
                display_name="X",
                type="ical",
                url="https://venue.example.com/e.ics",
                enabled=False,
            )
        )
        s.commit()
    with client as c:
        r = c.post("/admin/sources/x/toggle")
    assert r.status_code == 200 and r.json() == {"enabled": True}


def test_the_add_and_edit_pages_carry_the_warning(client):
    with client as c:
        new = c.get("/admin/sources/new")
        edit = c.get("/admin/sources/eventbrite/edit")
    for page in (new, edit):
        assert page.status_code == 200
        assert "forbid scraping" in page.text
        assert "disabled" in page.text.lower()


# ---- the import file ------------------------------------------------------------------------


def _doc(enabled: bool) -> str:
    return yaml.safe_dump(
        {
            "sources": [
                {
                    "name": "eb",
                    "display_name": "EB",
                    "type": "eventbrite",
                    "url": "",
                    "enabled": enabled,
                }
            ]
        }
    )


def test_an_import_with_an_enabled_eventbrite_entry_is_refused(client):
    with db.get_session() as s, pytest.raises(sio.ImportRefused) as exc:
        sio.run_import(s, _doc(True), apply=True)
    assert "terms" in str(exc.value).lower()
    with db.get_session() as s:
        assert s.query(Source).filter_by(name="eb").first() is None


def test_an_import_with_a_disabled_eventbrite_entry_is_accepted_without_a_warning(client):
    with db.get_session() as s:
        plan = sio.run_import(s, _doc(False), apply=True)
        assert [e["name"] for e in plan.added] == ["eb"] and not plan.warnings
        row = s.query(Source).filter_by(name="eb").one()
        assert row.enabled is False and row.last_error is None


# ---- the scraper -------------------------------------------------------------------------------


AREA = SearchArea(
    id=1, label="Here", lat=40.0, lon=-73.0, radius=25, unit="miles", city="Sample City", state="CA"
)


def test_the_scraper_refuses_before_any_browser_starts(monkeypatch):
    monkeypatch.setattr(
        eventbrite.EventbriteScraper, "_get_page", lambda self: pytest.fail("Chromium started")
    )
    monkeypatch.setattr(eventbrite.EventbriteScraper, "_run", lambda self: pytest.fail("ran"))
    with pytest.raises(ValueError, match="forbid scraping"):
        eventbrite.EventbriteScraper(Config(), location=AREA).scrape()
