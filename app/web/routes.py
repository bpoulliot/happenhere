from __future__ import annotations

import hashlib
import json
import logging
import re
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote, urlparse

import httpx
from fastapi import APIRouter, Form, Query, Request, Response
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    JSONResponse,
    PlainTextResponse,
    RedirectResponse,
)
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import joinedload

from .. import areas as _areas
from .. import auth as _auth
from .. import daterange as _daterange
from .. import digest as _digest
from .. import locations as _locations
from .. import oidc as _oidc
from ..canary import conditions as canary_conditions
from ..config import Config, get_config, save_config_fields
from ..db import get_session
from ..ical_export import feed_rows, generate_ics
from ..jobs import run_single_scraper
from ..models import Event, SearchLocation, Source, shown_events
from ..netguard import REASONS, NonPublicURL
from ..plugins import get_report as get_plugin_report
from ..scrapers import ticketmaster_venue
from ..scrapers.registry import TYPE_LABELS, disabled_reason, is_location_aware, scraper_types
from ..sources import (
    _TAG_RE,
    GUARD_REFUSAL_MARK,
    LOCATION_IN_URL_MARK,
    check_source_url,
    is_check_error,
    location_refusal,
    source_tags,
    split_categories,
    split_tags,
)

router = APIRouter()
log = logging.getLogger(__name__)
_tpl_dir = Path(__file__).parent / "templates"
templates = Jinja2Templates(directory=str(_tpl_dir))

_APP_VERSION = "dev"


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------


def _get_user(request: Request) -> str | None:
    return _oidc.current_admin(request)


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, next: str | None = None):
    # Redirect targets here are fixed paths; the requested page travels in the
    # session, never in a redirect built from the query string.
    if _get_user(request):
        return RedirectResponse("/admin", status_code=302)
    if get_config().auth_mode == "oidc":
        request.session["oidc_next"] = _oidc.safe_next(next)
        return RedirectResponse("/auth/oidc/start", status_code=302)
    return templates.TemplateResponse(request, "login.html", {"error": None, "v": _APP_VERSION})


@router.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    cfg = get_config()
    if cfg.auth_mode != "local":
        return PlainTextResponse("Local sign-in is disabled.", status_code=403)
    if _auth.verify_password(password, cfg.password_hash) and username == cfg.username:
        resp = RedirectResponse("/", status_code=302)
        _oidc.set_session(resp, request, cfg.username)
        return resp
    return templates.TemplateResponse(
        request,
        "login.html",
        {"error": "Invalid username or password", "v": _APP_VERSION},
        status_code=401,
    )


@router.get("/logout")
async def logout():
    resp = RedirectResponse("/", status_code=302)
    resp.delete_cookie(_oidc.SESSION_COOKIE)
    return resp


# ---------------------------------------------------------------------------
# Event helpers
# ---------------------------------------------------------------------------


def _favicon_url(source_url: str = "") -> str:
    domain = urlparse(source_url).netloc if source_url else ""
    if not domain:
        return ""
    return f"https://www.google.com/s2/favicons?domain={domain}&sz=32"


def _logo_url(source_url: str = "") -> str:
    domain = urlparse(source_url).netloc if source_url else ""
    if not domain:
        return ""
    return f"https://logo.clearbit.com/{domain}"


_PEXELS = "https://images.pexels.com/photos/{id}/pexels-photo-{id}.jpeg?auto=compress&cs=tinysrgb&w=600&h=400&fit=crop"
_CATEGORY_PHOTOS: dict[str, str] = {
    "brewery": _PEXELS.format(id="1552630"),
    "beer": _PEXELS.format(id="1552630"),
    "live music": _PEXELS.format(id="1763075"),
    "concert": _PEXELS.format(id="1763075"),
    "music": _PEXELS.format(id="1699388"),
    "comedy": _PEXELS.format(id="713149"),
    "theater": _PEXELS.format(id="713149"),
    "arts": _PEXELS.format(id="1839919"),
    "movies": _PEXELS.format(id="7991579"),
    "fathom events": _PEXELS.format(id="7991579"),
    "gaming": _PEXELS.format(id="3165335"),
    "community": _PEXELS.format(id="1190298"),
    "festival": _PEXELS.format(id="1190298"),
    "education": _PEXELS.format(id="256431"),
    "library": _PEXELS.format(id="256431"),
    "live entertainment": _PEXELS.format(id="1763075"),
    "sports": _PEXELS.format(id="46798"),
    "trivia": _PEXELS.format(id="3405457"),
    "food": _PEXELS.format(id="1640777"),
    "outdoor": _PEXELS.format(id="417074"),
}
_DEFAULT_PHOTO = _PEXELS.format(id="1367192")  # generic city/event crowd


def _stock_photo(categories: list[str], title: str) -> str:
    combined = " ".join(categories + [title]).lower()
    for keyword, url in _CATEGORY_PHOTOS.items():
        if keyword in combined:
            return url
    return _DEFAULT_PHOTO


def _event_to_dict(ev: Event) -> dict:
    cats = []
    try:
        cats = json.loads(ev.categories or "[]")
    except Exception:
        pass
    src_url = ev.source.url if ev.source else ""
    return {
        "id": ev.id,
        "title": ev.title,
        "start_dt": ev.start_dt.isoformat() if ev.start_dt else None,
        "start_display": _fmt_dt(ev.start_dt),
        "end_dt": ev.end_dt.isoformat() if ev.end_dt else None,
        "venue_name": ev.venue_name or "",
        "venue_addr": ev.venue_addr or "",
        "url": ev.url or "",
        "image_url": ev.image_url or "",
        "description": (ev.description or "")[:300],
        "categories": cats,
        "source": ev.source.display_name if ev.source else "",
        "source_name": ev.source.name if ev.source else "",
        "source_type": ev.source.type if ev.source else "",
        "source_favicon": _favicon_url(src_url),
        "source_logo": _logo_url(src_url),
        "stock_photo": _stock_photo(cats, ev.title or ""),
        "first_seen": ev.first_seen.isoformat() if ev.first_seen else None,
    }


# Source-type priority for deduplication (lower = preferred)
_TYPE_PRIORITY: dict[str, int] = {
    "ticketmaster": 10,
    "jsonld": 20,
    "ical": 20,
    "squarespace": 30,
    "spothopper": 30,
    "playwright_jsonld": 40,
    "eventbrite": 50,
    "meetup": 50,
}
_STOP_WORDS = frozenset(
    {"the", "a", "an", "and", "or", "at", "in", "on", "of", "for", "with", "to", "by"}
)


def _dedup_key(title: str, dt_iso: str | None) -> str:
    words = re.sub(r"[^\w\s]", "", title.lower()).split()
    sig = [w for w in words if w not in _STOP_WORDS][:4]
    return f"{'_'.join(sig)}|{(dt_iso or '')[:10]}"


def _dedup_events(events: list[dict]) -> list[dict]:
    seen: dict[str, dict] = {}
    for ev in events:
        key = _dedup_key(ev["title"], ev.get("start_dt"))
        if key not in seen:
            seen[key] = ev
        else:
            existing = seen[key]
            ev_pri = _TYPE_PRIORITY.get(ev["source_type"], 99)
            ex_pri = _TYPE_PRIORITY.get(existing["source_type"], 99)
            if ev_pri < ex_pri:
                seen[key] = ev
            elif ev_pri == ex_pri:
                if bool(ev.get("image_url")) + bool(ev.get("description")) > bool(
                    existing.get("image_url")
                ) + bool(existing.get("description")):
                    seen[key] = ev
    return list(seen.values())


def _fmt_dt(dt: datetime | None) -> str:
    if not dt:
        return ""
    return dt.strftime("%a, %b %-d %Y · %-I:%M %p") if dt.hour else dt.strftime("%a, %b %-d %Y")


def _date_window(days: int, date_from: str, date_to: str) -> tuple[_daterange.Window, str]:
    """The listing's window (item 33) and, when the range cannot be used, the fixed notice
    text; the window is then the default one (the next ``days`` days)."""
    try:
        return _daterange.window(days, date_from, date_to), ""
    except _daterange.DateRangeInvalid as exc:
        return _daterange.window(days), _daterange.REASONS[exc.code]


def _query_events(
    session,
    win: _daterange.Window,
    category="",
    source="",
    search="",
    area_ids: list[int] | None = None,
) -> dict:
    q = _areas.in_areas(shown_events(session, win.start, win.end), area_ids)
    rows = q.options(joinedload(Event.source)).order_by(Event.start_dt).all()
    events = [_event_to_dict(e) for e in rows]
    events = _dedup_events(events)
    if category:
        events = [e for e in events if category.lower() in " ".join(e["categories"]).lower()]
    if source:
        events = [e for e in events if e["source_name"] == source]
    if search:
        sl = search.lower()
        events = [e for e in events if sl in e["title"].lower() or sl in e["venue_name"].lower()]
    events.sort(key=lambda e: e.get("start_dt") or "")
    return {"events": events, "total": len(events)}


def _all_categories(session) -> list[str]:
    rows = (
        shown_events(session)
        .filter(Event.categories.isnot(None))
        .with_entities(Event.categories)
        .all()
    )
    cats: set[str] = set()
    for (raw,) in rows:
        try:
            for c in json.loads(raw or "[]"):
                if c:
                    cats.add(c)
        except Exception:
            pass
    return sorted(cats)


# ---------------------------------------------------------------------------
# Public event routes
# ---------------------------------------------------------------------------


@router.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return RedirectResponse("/events", status_code=302)


def _area_names(session) -> str:
    """The search locations' labels, for headings ("" when there are none; item 30)."""
    return ", ".join(r.label for r in _locations.all_locations(session))


def _area_filter(session, wanted: list[str]) -> dict:
    """The page's area filter (item 31) from the ``area`` query values (slugs).

    ``ids`` is None (every area) when none of ``wanted`` names an area: an unknown or deleted
    slug in a bookmark is ignored rather than hiding everything. ``choices`` is what the filter
    form offers; it is empty, and the form hidden, while there are no areas.
    """
    rows = _locations.all_locations(session)
    chosen = _areas.pick(session, wanted)
    picked = {r.id for r in chosen}
    return {
        "ids": [r.id for r in chosen] or None,
        "slugs": [_areas.slug_of(r) for r in chosen],
        "labels": [r.label for r in chosen],
        "choices": [
            {"slug": _areas.slug_of(r), "label": r.label, "checked": r.id in picked} for r in rows
        ],
    }


@router.get("/events", response_class=HTMLResponse)
async def events_page(
    request: Request,
    days: int = 30,
    category: str = "",
    search: str = "",
    area: list[str] = Query([]),
    date_from: str = Query("", alias="from"),
    date_to: str = Query("", alias="to"),
):
    win, notice = _date_window(days, date_from, date_to)
    if notice:  # the fields go back blank: the notice says why, the input is never echoed
        date_from = date_to = ""
    with get_session() as session:
        flt = _area_filter(session, area)
        data = _query_events(session, win, category=category, search=search, area_ids=flt["ids"])
        categories = _all_categories(session)
        area_names = ", ".join(flt["labels"]) or _area_names(session)
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "request": request,
            "events": data["events"],
            "total": data["total"],
            "days": days,
            "category": category,
            "search": search,
            "categories": categories,
            "area_names": area_names,
            "area_choices": flt["choices"],
            "date_from": date_from,
            "date_to": date_to,
            "range_notice": notice,
            "form_action": "/events",
            "keep": {
                "days": days,
                "category": category,
                "search": search,
                "from": date_from,
                "to": date_to,
            },
        },
    )


@router.get("/partials/event-list", response_class=HTMLResponse)
async def event_list_partial(
    request: Request,
    days: int = 30,
    category: str = "",
    source: str = "",
    search: str = "",
    limit: int = 100,
    area: list[str] = Query([]),
    date_from: str = Query("", alias="from"),
    date_to: str = Query("", alias="to"),
):
    win, notice = _date_window(days, date_from, date_to)
    with get_session() as session:
        data = _query_events(
            session,
            win,
            category=category,
            source=source,
            search=search,
            area_ids=_area_filter(session, area)["ids"],
        )
    events = data["events"][:limit]
    return templates.TemplateResponse(
        request,
        "partials/event_list.html",
        {"request": request, "events": events, "range_notice": notice},
    )


@router.get("/events/calendar", response_class=HTMLResponse)
async def calendar_page(request: Request, month: str = "", area: list[str] = Query([])):
    import calendar as cal_mod

    try:
        first_day = datetime.strptime(month, "%Y-%m")
    except ValueError:
        first_day = datetime.now().replace(day=1)
    if first_day.month == 12:
        last_day = first_day.replace(year=first_day.year + 1, month=1, day=1) - timedelta(days=1)
    else:
        last_day = first_day.replace(month=first_day.month + 1, day=1) - timedelta(days=1)

    with get_session() as session:
        flt = _area_filter(session, area)
        rows = (
            _areas.in_areas(
                shown_events(session, first_day, last_day.replace(hour=23, minute=59)),
                flt["ids"],
            )
            .options(joinedload(Event.source))
            .order_by(Event.start_dt)
            .all()
        )
        events_by_day: dict[int, list[dict]] = {}
        for ev in rows:
            events_by_day.setdefault(ev.start_dt.day, []).append(_event_to_dict(ev))

    prev_month = (first_day - timedelta(days=1)).strftime("%Y-%m")
    next_month = (last_day + timedelta(days=1)).strftime("%Y-%m")
    cal = cal_mod.monthcalendar(first_day.year, first_day.month)
    today = datetime.now().day if datetime.now().month == first_day.month else -1

    return templates.TemplateResponse(
        request,
        "calendar.html",
        {
            "request": request,
            "month_label": first_day.strftime("%B %Y"),
            "month_str": first_day.strftime("%Y-%m"),
            "prev_month": prev_month,
            "next_month": next_month,
            "cal": cal,
            "events_by_day": events_by_day,
            "today": today,
            "area_choices": flt["choices"],
            "area_qs": "".join(f"&area={quote(s)}" for s in flt["slugs"]),
            "form_action": "/events/calendar",
            "keep": {"month": first_day.strftime("%Y-%m")},
        },
    )


# ---------------------------------------------------------------------------
# Feeds (item 03): /feed/all.ics, /feed/tags/<tag>[+<tag>...].ics, /feed/venue/<source>.ics
# ---------------------------------------------------------------------------

FEED_MAX_AGE = 900


def _calendar_name(selection: str = "") -> str:
    site = get_config().site_name or "HappenHere"
    return f"{site} — {selection}" if selection else site


def _etag_matches(header: str | None, etag: str) -> bool:
    if not header:
        return False
    if header.strip() == "*":
        return True
    return any(t.strip().removeprefix("W/") == etag for t in header.split(","))


def _feed_response(
    request: Request,
    session,
    filename: str,
    selection: str,
    source_ids: list[int] | None,
    area_ids: list[int] | None = None,
) -> Response:
    cfg = get_config()
    name = _calendar_name(selection)
    ics = generate_ics(
        session,
        name=name,
        description=f"Local events from {name}",
        source_ids=source_ids,
        area_ids=area_ids,
        lookahead_days=cfg.feed_lookahead_days,
    )
    etag = '"' + hashlib.sha256(ics).hexdigest()[:32] + '"'
    headers = {
        "ETag": etag,
        "Cache-Control": f"public, max-age={FEED_MAX_AGE}",
        "Content-Disposition": f'inline; filename="{filename}"',
    }
    if _etag_matches(request.headers.get("if-none-match"), etag):
        return Response(status_code=304, headers=headers)
    return Response(content=ics, media_type="text/calendar; charset=utf-8", headers=headers)


def _not_found(what: str) -> PlainTextResponse:
    return PlainTextResponse(f"No such feed: {what}", status_code=404)


def _tagged_sources(session) -> list[tuple[Source, list[str]]]:
    return [(s, source_tags(s)) for s in session.query(Source).order_by(Source.name).all()]


@router.get("/feed/all.ics")
@router.get("/feed/events.ics")  # the original URL, kept for existing subscriptions
async def feed_all(request: Request):
    with get_session() as session:
        return _feed_response(request, session, "all.ics", "", None)


@router.get("/feed/tags/{selection}.ics")
async def feed_tags(request: Request, selection: str):
    tags = list(dict.fromkeys(selection.split("+")))
    with get_session() as session:
        sources = _tagged_sources(session)
        known = {t for _, ts in sources for t in ts}
        for t in tags:
            if not _TAG_RE.match(t) or t not in known:
                return _not_found(f"tag {t!r}")
        # Intersection: a source must carry EVERY listed tag.
        ids = [s.id for s, ts in sources if set(tags) <= set(ts)]
        return _feed_response(request, session, f"{'+'.join(tags)}.ics", " + ".join(tags), ids)


@router.get("/feed/area/{selection}.ics")
async def feed_area(request: Request, selection: str):
    """Item 31: one area's events (``/feed/area/<slug>.ics``), or the union of several
    (``/feed/area/<slug>+<slug>.ics``). The UIDs are the ones every other feed has."""
    slugs = list(dict.fromkeys(selection.split("+")))
    with get_session() as session:
        known = _areas.by_slug(session)
        for s in slugs:
            if s not in known:
                return _not_found(f"area {s!r}")
        rows = [known[s] for s in slugs]
        return _feed_response(
            request,
            session,
            f"{'+'.join(slugs)}.ics",
            " + ".join(r.label for r in rows),
            None,
            [r.id for r in rows],
        )


@router.get("/feed/venue/{source_name}.ics")
async def feed_venue(request: Request, source_name: str):
    with get_session() as session:
        src = session.query(Source).filter_by(name=source_name).first()
        if src is None:
            return _not_found(f"source {source_name!r}")
        return _feed_response(
            request, session, f"{src.name}.ics", src.display_name or src.name, [src.id]
        )


def _feed_links(base: str, path: str) -> dict:
    http_url = f"{base}{path}"
    webcal = re.sub(r"^https?://", "webcal://", http_url)
    return {
        "url": http_url,
        "webcal": webcal,
        "google": "https://calendar.google.com/calendar/r?cid=" + quote(webcal, safe=""),
    }


@router.get("/feeds", response_class=HTMLResponse)
async def feeds_page(request: Request):
    """Every feed with at least one upcoming event, with subscribe links."""
    cfg = get_config()
    base = (cfg.public_url or str(request.base_url)).rstrip("/")
    with get_session() as session:
        rows = feed_rows(session, lookahead_days=cfg.feed_lookahead_days)
        per_source: dict[int, int] = {}
        for r in rows:
            per_source[r.source_id] = per_source.get(r.source_id, 0) + 1
        sources = _tagged_sources(session)
        area_counts = [  # item 31: (label, slug, upcoming events) per area
            (
                r.label,
                _areas.slug_of(r),
                len(feed_rows(session, area_ids=[r.id], lookahead_days=cfg.feed_lookahead_days)),
            )
            for r in _locations.all_locations(session)
        ]
    feeds: list[dict] = []
    if rows:
        feeds.append({"kind": "all", "label": "All events", "count": len(rows)})
        feeds[-1].update(_feed_links(base, "/feed/all.ics"))
    for label, slug, n in area_counts:
        if n:
            feeds.append({"kind": "area", "label": label, "count": n})
            feeds[-1].update(_feed_links(base, f"/feed/area/{quote(slug)}.ics"))
    tag_counts: dict[str, int] = {}
    for s, ts in sources:
        for t in ts:
            tag_counts[t] = tag_counts.get(t, 0) + per_source.get(s.id, 0)
    for t in sorted(tag_counts):
        if tag_counts[t]:
            feeds.append({"kind": "tag", "label": t, "count": tag_counts[t]})
            feeds[-1].update(_feed_links(base, f"/feed/tags/{quote(t)}.ics"))
    for s, _ in sorted(sources, key=lambda st: (st[0].display_name or st[0].name).lower()):
        if per_source.get(s.id):
            feeds.append(
                {"kind": "venue", "label": s.display_name or s.name, "count": per_source[s.id]}
            )
            feeds[-1].update(_feed_links(base, f"/feed/venue/{quote(s.name)}.ics"))
    return templates.TemplateResponse(
        request,
        "feeds.html",
        {
            "request": request,
            "feeds": feeds,
            "site_name": cfg.site_name or "HappenHere",
            "tag_example": _feed_links(base, "/feed/tags/<tag>+<tag>.ics")["url"],
            "lookahead_days": cfg.feed_lookahead_days,
        },
    )


@router.get("/api/events")
async def api_events(
    days: int = Query(30),
    category: str = Query(""),
    source: str = Query(""),
    search: str = Query(""),
    area: list[str] = Query([]),
    date_from: str = Query("", alias="from"),
    date_to: str = Query("", alias="to"),
):
    try:
        win = _daterange.window(days, date_from, date_to)
    except _daterange.DateRangeInvalid as exc:  # fixed text per reason, never str(exc)
        detail = "invalid date range: " + _daterange.REASONS[exc.code]
        return JSONResponse({"detail": detail}, status_code=400)
    with get_session() as session:
        return _query_events(
            session,
            win,
            category=category,
            source=source,
            search=search,
            area_ids=_area_filter(session, area)["ids"],
        )


# ---------------------------------------------------------------------------
# Admin — source management
# ---------------------------------------------------------------------------


def _src_to_dict(s: Source) -> dict:
    return {
        "location_aware": is_location_aware(s.type or ""),
        "location_ids": _locations.assigned_ids(s),
        "area_id": s.area_id,
        "name": s.name,
        "display_name": s.display_name or "",
        "type": s.type or "",
        "type_label": TYPE_LABELS.get(s.type or "", s.type or ""),
        "url": s.url or "",
        "categories": json.loads(s.categories or "[]"),
        "tags": source_tags(s),
        "enabled": s.enabled,
        "last_scraped": s.last_scraped.strftime("%Y-%m-%d %H:%M") if s.last_scraped else "Never",
        "error_count": s.error_count or 0,
        "last_error": (s.last_error or "")[:120],
        "guard_refused": s.last_error is not None and is_check_error(s.last_error),
        "canary": canary_conditions(s),
        "canary_pending": bool(canary_conditions(s)) and s.canary_alerted_at is None,
        "canary_alerted": (
            s.canary_alerted_at.strftime("%Y-%m-%d %H:%M") if s.canary_alerted_at else ""
        ),
    }


@router.get("/admin", response_class=HTMLResponse)
async def admin_page(request: Request):
    with get_session() as session:
        sources = session.query(Source).order_by(Source.display_name).all()
        total_events = session.query(Event).count()
        src_list = [_src_to_dict(s) for s in sources]
        area_names = _area_names(session)
    from ..scheduler import next_scrape_time

    return templates.TemplateResponse(
        request,
        "admin.html",
        {
            "request": request,
            "sources": src_list,
            "total_events": total_events,
            "next_scrape": next_scrape_time(),
            "area_names": area_names,
            "scraper_types": scraper_types(),
            "plugins": get_plugin_report(),
        },
    )


def _location_choices() -> list[dict]:
    with get_session() as session:
        return [{"id": r.id, "label": r.label} for r in _locations.all_locations(session)]


def _disabled_types() -> dict[str, str]:
    """Type key to the fixed warning, for every switched-off type (roadmap 16)."""
    return {k: r for k, _ in scraper_types() if (r := disabled_reason(k))}


def _location_aware_types() -> list[str]:
    return [k for k, _ in scraper_types() if is_location_aware(k)]


@router.get("/admin/sources/new", response_class=HTMLResponse)
async def source_new_page(request: Request):
    return templates.TemplateResponse(
        request,
        "admin_source.html",
        {
            "request": request,
            "scraper_types": scraper_types(),
            "source": None,
            "detection": None,
            "locations": _location_choices(),
            "location_aware_types": _location_aware_types(),
            "disabled_types": _disabled_types(),
        },
    )


@router.get("/admin/sources/{source_name}/edit", response_class=HTMLResponse)
async def source_edit_page(request: Request, source_name: str):
    with get_session() as session:
        src = session.query(Source).filter_by(name=source_name).first()
        if not src:
            return RedirectResponse("/admin", status_code=302)
        src_dict = _src_to_dict(src)
    return templates.TemplateResponse(
        request,
        "admin_source.html",
        {
            "request": request,
            "scraper_types": scraper_types(),
            "source": src_dict,
            "detection": None,
            "locations": _location_choices(),
            "location_aware_types": _location_aware_types(),
            "disabled_types": _disabled_types(),
        },
    )


@router.post("/admin/sources/detect")
async def detect_source(url: str = Form(...)):
    """Auto-detect the right scraper type for a given URL. Returns JSON."""
    from ..discovery import detect

    cfg = get_config()
    result = detect(url, config=cfg)
    return {
        "success": result.success,
        "scraper_type": result.scraper_type,
        "detected_url": result.detected_url,
        "ical_url": result.ical_url,
        "preview": result.preview,
        "notes": result.notes,
    }


def _ticketmaster_venue_url(url: str) -> tuple[str, PlainTextResponse | None]:
    """The Discovery URL to store for a ``ticketmaster_venue`` source (item 12), resolved once
    here so a scrape never searches; or the admin's 400 when it cannot be resolved."""
    try:
        return ticketmaster_venue.resolve_venue_url(url, get_config().ticketmaster_api_key), None
    except ticketmaster_venue.VenueNotFound as exc:
        reason = exc.reason if exc.reason in ticketmaster_venue.MESSAGES else "not_a_venue_url"
        return url, PlainTextResponse(ticketmaster_venue.MESSAGES[reason], status_code=400)
    except httpx.HTTPError:
        log.warning("Ticketmaster venue lookup failed", exc_info=True)
        return url, PlainTextResponse(
            "Ticketmaster venue lookup failed: check TICKETMASTER_API_KEY, or paste the "
            "Discovery URL with the venueId.",
            status_code=400,
        )


def _url_refusal(url: str) -> NonPublicURL | None:
    """The guard's refusal of ``url``, or None when it passes (item 24)."""
    try:
        check_source_url(url)
    except NonPublicURL as exc:
        log.warning("source URL refused (non-public or unresolvable): %s", url, exc_info=True)
        return exc
    return None


def _refused_to_enable(refusal: NonPublicURL) -> PlainTextResponse:
    """Fixed text per reason code, never the exception's own text (CodeQL stack-trace-exposure)."""
    reason = REASONS.get(refusal.code, REASONS["non_public"])
    return PlainTextResponse(
        f"Source URL refused: {reason}. A source can only be enabled once its URL passes this check.",
        status_code=400,
    )


def _type_disabled(scraper_type: str) -> PlainTextResponse | None:
    """A 400 when the type is switched off (roadmap 16: Eventbrite); the text is a class constant."""
    reason = disabled_reason(scraper_type)
    if reason:
        return PlainTextResponse(
            f"{reason}. A source of this type cannot be enabled.", status_code=400
        )
    return None


def _check_error(refusal: NonPublicURL | None, scraper_type: str, url: str) -> str | None:
    """The ``last_error`` a failed save check stores (item 24's guard, then item 22's location)."""
    if refusal:
        return f"{GUARD_REFUSAL_MARK}{refusal}"
    problem = location_refusal(scraper_type, url)
    return f"{LOCATION_IN_URL_MARK}{problem}" if problem else None


def _assign_from_form(session, src: Source, mode: str, ids: list[int]) -> None:
    """The source form's location choice (item 30): "all", "selected" (exactly ``ids`` that
    exist), or "" (an older form without the field: unchanged)."""
    if mode == "all":
        _locations.assign(src, None)
    elif mode == "selected":
        known = {r.id for r in session.query(SearchLocation.id).all()}
        _locations.assign(src, [i for i in ids if i in known])


# FastAPI reads an empty form value as absent and substitutes the default, so "no area" is its
# own word: the form field's default (``_AREA_KEPT``, an older form without the field) leaves the
# area alone, ``_AREA_NONE`` clears it.
_AREA_KEPT = "keep"
_AREA_NONE = "none"


def _area_from_form(session, value: str) -> tuple[bool, int | None, bool]:
    """The source form's area choice (item 31): (given, area id, valid). ``_AREA_KEPT`` = the
    form had no such field (an older form: leave the area alone); ``_AREA_NONE`` = no area; else a
    location id."""
    value = value.strip()
    if value in (_AREA_KEPT, ""):
        return False, None, True
    if value == _AREA_NONE:
        return True, None, True
    if (
        not value.isascii()
        or not value.isdigit()
        or session.get(SearchLocation, int(value)) is None
    ):
        return True, None, False
    return True, int(value), True


@router.post("/admin/sources")
async def source_create(
    display_name: str = Form(...),
    scraper_type: str = Form(...),
    url: str = Form(""),
    categories: str = Form(""),
    tags: str = Form(""),
    enabled: str = Form("off"),
    locations_mode: str = Form(""),
    location_ids: list[int] = Form([]),
    area_id: str = Form(_AREA_KEPT),
):
    name = _slugify(display_name)
    if scraper_type == "ticketmaster_venue":
        url, refused = _ticketmaster_venue_url(url)
        if refused:
            return refused
    if enabled == "on" and (off := _type_disabled(scraper_type)):
        return off
    refusal = _url_refusal(url)
    if refusal and enabled == "on":
        return _refused_to_enable(refusal)
    check_error = _check_error(refusal, scraper_type, url)
    if check_error and enabled == "on":
        return PlainTextResponse(location_refusal(scraper_type, url), status_code=400)
    cats = split_categories(categories)
    try:
        tag_list = split_tags(tags)
    except ValueError:
        return PlainTextResponse(
            "Tags refused: each tag is lowercase letters, digits and '-' (e.g. late-night).",
            status_code=400,
        )
    with get_session() as session:
        _, area, area_ok = _area_from_form(session, area_id)
        if not area_ok:
            return PlainTextResponse(_locations.MESSAGES["not_found"], status_code=400)
        # Ensure unique name
        base = name
        i = 1
        while session.query(Source).filter_by(name=name).first():
            name = f"{base}_{i}"
            i += 1
        src = Source(
            name=name,
            display_name=display_name,
            type=scraper_type,
            url=url,
            categories=json.dumps(cats),
            tags=json.dumps(tag_list),
            enabled=(enabled == "on"),
            last_error=check_error,
            area_id=area,
        )
        _assign_from_form(session, src, locations_mode or "all", location_ids)
        session.add(src)
        session.commit()
    return RedirectResponse("/admin", status_code=302)


@router.post("/admin/sources/{source_name}/update")
async def source_update(
    source_name: str,
    display_name: str = Form(...),
    scraper_type: str = Form(...),
    url: str = Form(""),
    categories: str = Form(""),
    tags: str = Form(""),
    enabled: str = Form("off"),
    locations_mode: str = Form(""),
    location_ids: list[int] = Form([]),
    area_id: str = Form(_AREA_KEPT),
):
    if scraper_type == "ticketmaster_venue":
        url, refused = _ticketmaster_venue_url(url)
        if refused:
            return refused
    if enabled == "on" and (off := _type_disabled(scraper_type)):
        return off
    refusal = _url_refusal(url)
    if refusal and enabled == "on":
        return _refused_to_enable(refusal)
    check_error = _check_error(refusal, scraper_type, url)
    if check_error and enabled == "on":
        return PlainTextResponse(location_refusal(scraper_type, url), status_code=400)
    cats = split_categories(categories)
    try:
        tag_list = split_tags(tags)
    except ValueError:
        return PlainTextResponse(
            "Tags refused: each tag is lowercase letters, digits and '-' (e.g. late-night).",
            status_code=400,
        )
    with get_session() as session:
        src = session.query(Source).filter_by(name=source_name).first()
        given, area, area_ok = _area_from_form(session, area_id)
        if not area_ok:
            return PlainTextResponse(_locations.MESSAGES["not_found"], status_code=400)
        if src:
            if given:
                src.area_id = area
            src.display_name = display_name
            src.type = scraper_type
            src.url = url
            src.categories = json.dumps(cats)
            src.tags = json.dumps(tag_list)
            src.enabled = enabled == "on"
            _assign_from_form(session, src, locations_mode, location_ids)
            if check_error:  # stored disabled, the refusal as its last_error (a scraper's is kept)
                src.last_error = check_error
            elif is_check_error(src.last_error):
                src.last_error = None
            session.commit()
    return RedirectResponse("/admin", status_code=302)


@router.post("/admin/sources/{source_name}/delete")
async def source_delete(source_name: str):
    with get_session() as session:
        src = session.query(Source).filter_by(name=source_name).first()
        if src:
            # Remove associated events first
            session.query(Event).filter_by(source_id=src.id).delete()
            session.delete(src)
            session.commit()
    return RedirectResponse("/admin", status_code=302)


@router.post("/admin/sources/{source_name}/toggle")
async def toggle_source(source_name: str):
    with get_session() as session:
        src = session.query(Source).filter_by(name=source_name).first()
        if src:
            if not src.enabled:  # enabling runs the guard again (item 24); disabling never does
                if off := _type_disabled(src.type or ""):
                    return off
                refusal = _url_refusal(src.url or "")
                if refusal:
                    return _refused_to_enable(refusal)
                problem = location_refusal(src.type or "", src.url or "")
                if problem:
                    return PlainTextResponse(problem, status_code=400)
                if is_check_error(src.last_error):
                    src.last_error = None
            src.enabled = not src.enabled
            session.commit()
            return {"enabled": src.enabled}
    return {"error": "not found"}


@router.post("/admin/scrape/{source_name}", response_class=HTMLResponse)
async def trigger_scrape(request: Request, source_name: str):
    import anyio

    result = await anyio.to_thread.run_sync(lambda: run_single_scraper(source_name))
    with get_session() as session:
        sources = session.query(Source).order_by(Source.display_name).all()
        total_events = session.query(Event).count()
        src_list = [_src_to_dict(s) for s in sources]
        area_names = _area_names(session)
    from ..scheduler import next_scrape_time

    return templates.TemplateResponse(
        request,
        "admin.html",
        {
            "request": request,
            "sources": src_list,
            "total_events": total_events,
            "next_scrape": next_scrape_time(),
            "area_names": area_names,
            "scraper_types": scraper_types(),
            "plugins": get_plugin_report(),
            "scrape_result": result,
            "scrape_source": source_name,
        },
    )


@router.post("/admin/scrape-all")
async def scrape_all():
    from ..scheduler import trigger_scrape_now

    trigger_scrape_now()
    return {"status": "triggered"}


# ---------------------------------------------------------------------------
# Admin — settings
# ---------------------------------------------------------------------------


def _clean_hhmm(value: str, fallback: str) -> str:
    parsed = _digest.parse_hhmm(value)
    return f"{parsed[0]:02d}:{parsed[1]:02d}" if parsed else fallback


@router.get("/admin/settings", response_class=HTMLResponse)
async def settings_page(request: Request):
    cfg = get_config()
    return templates.TemplateResponse(
        request,
        "admin_settings.html",
        {
            "request": request,
            "cfg": {
                "scrape_interval_hours": cfg.scrape_interval_hours,
                "digest_enabled": cfg.digest_enabled,
                "digest_interval_days": cfg.digest_interval_days,
                "digest_time": cfg.digest_time,
                "digest_window_days": cfg.digest_window_days,
                "tz": cfg.tz,
                "ntfy_url": cfg.ntfy_url,
                "ntfy_topic": cfg.ntfy_topic,
                "ticketmaster_api_key": cfg.ticketmaster_api_key,
                "pexels_api_key": cfg.pexels_api_key,
                "require_login_to_view": cfg.require_login_to_view,
            },
        },
    )


@router.post("/admin/settings")
async def settings_save(
    scrape_interval_hours: int = Form(6),
    digest_enabled: str = Form("off"),
    digest_interval_days: int = Form(3),
    digest_time: str = Form("09:00"),
    digest_window_days: int = Form(14),
    tz: str = Form(Config.tz),
    ntfy_url: str = Form(""),
    ntfy_topic: str = Form("happenhere"),
    ticketmaster_api_key: str = Form(""),
    pexels_api_key: str = Form(""),
    require_login_to_view: str = Form("off"),
):
    cfg = get_config()
    updates = {
        "scrape_interval_hours": scrape_interval_hours,
        "digest_enabled": (digest_enabled == "on"),
        "digest_interval_days": min(30, max(1, digest_interval_days)),
        "digest_time": _clean_hhmm(digest_time, cfg.digest_time),
        "digest_window_days": min(365, max(1, digest_window_days)),
        "tz": tz,
        "ntfy_url": ntfy_url,
        "ntfy_topic": ntfy_topic,
        "require_login_to_view": (require_login_to_view == "on"),
    }
    # Only update API keys if non-empty (avoid wiping existing keys)
    if ticketmaster_api_key:
        updates["ticketmaster_api_key"] = ticketmaster_api_key
    if pexels_api_key:
        updates["pexels_api_key"] = pexels_api_key

    save_config_fields(updates)

    # Reschedule scraper if interval changed
    from ..scheduler import reschedule_scraper, schedule_digest

    try:
        reschedule_scraper(scrape_interval_hours)
    except Exception:
        pass
    try:
        schedule_digest()  # the digest's interval, time and on/off apply without a restart
    except Exception:
        log.exception("Could not reschedule the digest")

    return RedirectResponse("/admin/settings?saved=1", status_code=302)


# ---------------------------------------------------------------------------
# Admin — search locations (item 30)
# ---------------------------------------------------------------------------


def _locations_page(request: Request):
    with get_session() as session:
        rows = _locations.all_locations(session)
        sources = session.query(Source).order_by(Source.display_name).all()
        users: dict[int, list[str]] = {r.id: [] for r in rows}
        for src in sources:
            if not is_location_aware(src.type or ""):
                continue
            ids = _locations.assigned_ids(src)
            for loc_id in users if ids is None else ids:
                if loc_id in users:
                    users[loc_id].append(src.display_name or src.name)
        items = [
            {
                "id": r.id,
                "label": r.label,
                "entry": r.entry or "",
                "kind": r.kind or "",
                "coords": "" if r.lat is None else f"{r.lat:.4f}, {r.lon:.4f}",
                "place": f"{r.city}, {r.state}" if r.city else "",
                "radius": f"{r.radius:g}",
                "unit": r.unit,
                "meetup_location": r.meetup_location or "",
                "eventbrite_region": r.eventbrite_region or "",
                "sources": users[r.id],
            }
            for r in rows
        ]
    return templates.TemplateResponse(
        request,
        "admin_locations.html",
        {"request": request, "locations": items, "units": _locations.UNITS},
    )


@router.get("/admin/locations", response_class=HTMLResponse)
async def locations_page(request: Request):
    return _locations_page(request)


def _location_refused(exc: _locations.LocationInvalid) -> PlainTextResponse:
    """Fixed text per reason code, never the input (CodeQL stack-trace-exposure)."""
    return PlainTextResponse(
        _locations.MESSAGES.get(exc.code, _locations.MESSAGES["unparsed"]), status_code=400
    )


@router.post("/admin/locations")
async def location_create(
    label: str = Form(""),
    entry: str = Form(""),
    radius: str = Form("25"),
    unit: str = Form("miles"),
    meetup_location: str = Form(""),
    eventbrite_region: str = Form(""),
):
    with get_session() as session:
        try:
            _locations.add(
                session,
                label=label,
                entry=entry,
                radius=radius,
                unit=unit,
                meetup_location=meetup_location,
                eventbrite_region=eventbrite_region,
            )
        except _locations.LocationInvalid as exc:
            session.rollback()
            return _location_refused(exc)
        session.commit()
    return RedirectResponse("/admin/locations", status_code=302)


@router.post("/admin/locations/{location_id}/update")
async def location_update(
    location_id: int,
    label: str = Form(""),
    entry: str = Form(""),
    radius: str = Form("25"),
    unit: str = Form("miles"),
    meetup_location: str = Form(""),
    eventbrite_region: str = Form(""),
):
    with get_session() as session:
        try:
            _locations.update(
                session,
                location_id,
                label=label,
                entry=entry,
                radius=radius,
                unit=unit,
                meetup_location=meetup_location,
                eventbrite_region=eventbrite_region,
            )
        except _locations.LocationInvalid as exc:
            session.rollback()
            return _location_refused(exc)
        session.commit()
    return RedirectResponse("/admin/locations", status_code=302)


@router.post("/admin/locations/{location_id}/delete")
async def location_delete(location_id: int):
    with get_session() as session:
        _locations.delete(session, location_id)
        session.commit()
    return RedirectResponse("/admin/locations", status_code=302)


# ---------------------------------------------------------------------------
# Admin — digest preview and test send
# ---------------------------------------------------------------------------


def _digest_page(request: Request, test_result: dict | None = None):
    from ..scheduler import digest_job

    job = digest_job()
    return templates.TemplateResponse(
        request,
        "admin_digest.html",
        {
            "request": request,
            "d": _digest.preview(),
            "cfg": get_config(),
            "next_run": (
                job.next_run_time.strftime("%a %Y-%m-%d %H:%M %Z")
                if job and job.next_run_time
                else None
            ),
            "test_result": test_result,
        },
    )


@router.get("/admin/digest", response_class=HTMLResponse)
async def digest_preview(request: Request):
    return _digest_page(request)


@router.post("/admin/digest/test", response_class=HTMLResponse)
async def digest_send_test(request: Request):
    ok, err, _ = _digest.send_test()
    return _digest_page(request, {"ok": ok, "error": err})


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


@router.get("/favicon.ico", include_in_schema=False)
async def favicon():
    # Browsers and feed readers ask for /favicon.ico directly, whatever the page links.
    return FileResponse(
        Path(__file__).parent / "static" / "brand" / "favicon.ico", media_type="image/x-icon"
    )


@router.get("/health")
async def health():
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^\w\s-]", "", text.lower())
    return re.sub(r"[-\s]+", "_", text).strip("_")[:50]
