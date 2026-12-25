# HappenHere roadmap

Canonical list of what is built and what is next. Labels: **DONE**, **READY** (the spec is
complete, a session can run it), **NEEDS DECISION** (an owner's answer is missing; the question
is written down), **NEEDS MEASUREMENT** (a fact is missing; a session finds it). Never start an
item that is not READY.

## How this roadmap works

* **Tiers, in order.** Tier 0 is correctness and security: a crash, a wrong event, a leak, an
  auth hole. Tier 1 is what a deployment needs to be useful (sources, feeds, sign-in). Tier 2 is
  automation and health (canaries, alerts). Tier 3 is reach (new source types, UI).
* **One item per session and one PR per item**, in its own worktree
  (`git worktree add /tmp/hh-NN-slug -b item-NN-slug origin/main`). Findings go into the item's
  own section, newest last. A measurement goes in `docs/measurements/NN-*.md`, by counts.
* **This repository is public and generic.** No deployment's venue list, city, hostnames,
  addresses, scraped events or credentials go in it. Tests use synthetic fixtures per platform
  type on `example.com` hosts. A deployment keeps its own source list outside the repo and loads
  it with the import command (item 05).
* **Labels are honest.** A READY item whose text says "decide first" is not READY.
* **CI is the gate:** ruff, black, hadolint, bandit, pip-audit, gitleaks, pytest, CodeQL
  (blocking; reviewed exceptions in `.github/codeql-accepted.json`, each with a reason and the
  narrowest count) and the Docker build. `main` takes changes only through a PR with all of them
  green. A PR that changes prose Markdown only still reports every one of those checks, but skips
  their heavy steps; the secret scan, the roadmap number check and the tests that read Markdown
  still run (item 35).

**Next free item number: 39.** Always re-read it here before filing.

## Items

| # | Tier | Item | Status |
|---|---|---|---|
| 01 | 0 | Green CI; blocking CodeQL; Chromium leak; bcrypt; SSRF guard; fail-closed auth | **DONE** |
| 02 | 1 | OpenID Connect admin sign-in (group-gated, local login disabled); every HTML page rendering | **DONE** |
| 03 | 1 | Feeds by tag and by venue, stable event UIDs, "add to calendar" links | **DONE** |
| 04 | 1 | Personal feeds behind a long random token; an "artists I listen to" feed | **NEEDS MEASUREMENT** |
| 05 | 1 | Idempotent source import/export from a YAML file | **DONE** |
| 06 | 2 | Per-source canary: a source that returns zero events or keeps failing raises one alert | **DONE** |
| 07 | 0 | Deprecations that will break: `datetime.utcnow()`, `ORJSONResponse`, authlib/Starlette on `httpx` | **DONE** |
| 08 | 2 | Release workflow without a personal access token, compatible with a PR-only `main` | **DONE** (no release cut yet) |
| 09 | 0 | Dependency bumps, low risk: CI actions and patch-level libraries (Dependabot) | **DONE** |
| 10 | 0 | Web-framework bump: FastAPI and uvicorn (Starlette moves with them) | **DONE** |
| 11 | 3 | Facebook and Instagram as event sources; reading event flyers with a vision model | **DONE** (won't-do) |
| 12 | 1 | Ticketing platforms as source options: Ticketmaster-by-venue type, wider JSON-LD, platform recognition | DONE |
| 13 | 1 | Local scraper plugins: extra source types loaded from a directory outside the repo | **DONE** |
| 14 | 1 | Configurable notification digest that never repeats an unchanged list | **DONE** |
| 15 | 0 | A re-scraped event keeps its first start time: a changed time never reaches the feed or the digest | **DONE** |
| 16 | 1 | Eventbrite: the regional scraper is against the site's terms; an API token or the partner program instead | **NEEDS MEASUREMENT** (type disabled; waits on a token) |
| 17 | 0 | Hard-coded deployment timezone: parsed times and the ICS feed ignore the configured timezone | **DONE** |
| 18 | 0 | Two same-title shows on one day in one batch abort the whole scrape run (UNIQUE, no rollback) | **DONE** |
| 19 | 0 | Every `ical` and `spothopper` source fails: the generic scrapers have no `SOURCE_NAME` | **DONE** |
| 20 | 0 | Orphaned Chromium processes are never reaped while uvicorn is PID 1 | **DONE** |
| 21 | 0 | Secrets in logs: request lines and error text carry API keys from query strings | **DONE** |
| 22 | 1 | Ticketmaster regional search: `postalCode` ignores the radius; a real area search passes the 1,000-result cap | **DONE** |
| 23 | 1 | JSON-LD: events listed under a `Place`'s capitalised `Events` key are missed by detection and the scraper | **DONE** |
| 24 | 1 | Import: a disabled entry whose URL fails the network guard is stored disabled, not a refused file | **DONE** |
| 25 | 0 | A same-title show first seen in a later run gets its own row; rows a source stops listing retire | **DONE** |
| 26 | 0 | Scrapers that can return a truncated list retire events that are still on (item 25) | **DONE** |
| 27 | 1 | A second show of a day (stored under `timed_hash`) whose time moves gets a new row and UID (item 15) | **DONE** (accepted limitation) |
| 28 | 0 | One show listed twice in one batch under two ids (same title, venue and exact start) is one event | **DONE** |
| 29 | 0 | No deployment location in the repository: example values, a default Meetup location, test addresses | **DONE** |
| 30 | 1 | Search locations: one or more ZIP / city / lat-long areas with a radius, resolved offline; location-aware types fan out per area | **DONE** |
| 31 | 1 | Area feeds: each search location is an area; `/feed/area/<label>.ics` and an area filter on the events page | **DONE** |
| 32 | 0 | One show listed in one batch under two venue NAMES of one venue (same title, exact start, same street address) is one event | **DONE** |
| 33 | 1 | Date-range filter on the events page and `/api/events` (`?from=` / `?to=`, whole local days) | **DONE** |
| 34 | 0 | A re-scraped event's categories never reached its stored row: a row kept its first scrape's categories | **DONE** |
| 35 | 2 | Docs-only PRs skip CI's heavy steps (every required check still reports); a duplicate-roadmap-number check | **DONE** |
| 36 | 2 | CI red on every PR: an unpinned `opentelemetry-api` warns on import, a test sorts day-of-month strings, a cached apt layer never takes security updates | **DONE** |
| 37 | 2 | Pin CI's tools and the image (`uv.lock` + `--frozen`, actions by commit, images by digest, tool binaries by release + sha256); a scheduled "bump pins" PR that merges itself on green | **DONE** |
| 38 | 2 | Retire `release.yml` for a hand-made version-bump PR and release (filed on a defect item 08 already fixed) | **DONE** (not retired: item 08's workflow is kept) |

### 01 — Green CI and safety fixes — DONE

CI on `main` was red; CodeQL never blocked. Fixed: secret scanning, CodeQL blocking with a
reviewed-exceptions file, the `Secure` session cookie, `bcrypt` pinned (it was never installed, so
passwords fell back to unsalted SHA-256), the Playwright browser launched and closed on one thread
with every context closed and failures logged (`tests/test_lifecycle.py`), `app/netguard.py`
refusing server-side fetches of non-public addresses (every hop), fail-closed `_get_user()`, the
first-run password written to a 0600 file instead of the log.

### 02 — OIDC admin sign-in — DONE

`auth_mode: oidc` with any provider: local login disabled, admin = a group in the ID token's
groups claim (`oidc_scopes` includes `groups` by default; some providers send the claim only for
that scope), PKCE, 12 h sessions keyed per mode, `next` carried in the session, never in a
redirect. Found while testing: every HTML page except `/login` crashed on current Starlette (old
`TemplateResponse` signature); every page now has a render test (`tests/test_oidc.py`).

### 03 — Feeds by tag and by venue — DONE

**Why:** one combined feed cannot be filtered in a calendar app. A subscriber wants, e.g., one
calendar per region and type, each with its own colour and toggle.

**Spec:**
1. **Tags on a source:** a free-form list (lowercase slugs, `[a-z0-9-]`), editable in the admin
   source form and stored on the source. The existing `categories` stay as they are (they label
   events in the UI); tags are what feeds select on.
2. **Feed URLs** (all public, read-only, `text/calendar`):
   * `/feed/all.ics`; `/feed/events.ics` stays as an alias of it;
   * `/feed/tags/<tag>[+<tag>...].ics`: events whose source carries **every** listed tag;
   * `/feed/venue/<source-name>.ics`: one source.
   An unknown tag or source is a 404, not an empty calendar.
3. **Per-feed calendar name:** `X-WR-CALNAME` = the configured site name plus the selection
   (e.g. "HappenHere — music + downtown"), `X-WR-CALDESC` likewise. Replace the leftover
   hard-coded product/description strings with the configured site name; `PRODID` names the app,
   not a city.
4. **Stable `UID`s:** a calendar app keys an event on its UID, so a UID that changes when a title is
   edited ("— SOLD OUT") leaves a ghost event and a duplicate. Today's UID comes from the dedup hash,
   which is built from the normalised title and date. First **measure**: on a synthetic source,
   retitle one event and show the UID change (failing test). Then derive the UID from the most stable
   identity the source gives: the source's own event UID (iCal) or event URL (JSON-LD, most HTML
   sources), else the source id + start time + venue; the dedup hash stays the fallback. Keep
   dedup behaviour unchanged unless a test shows it is the same defect.
5. **Look-ahead:** `feed_lookahead_days` in config (default 365). Large venues announce months
   ahead.
6. **"Add to calendar":** a page (`/feeds`) listing every feed URL that has at least one event,
   each with a copy button, a `webcal://` link and a Google Calendar subscribe link
   (`https://calendar.google.com/calendar/r?cid=<webcal URL>`).
7. **Caching:** `ETag` + `Cache-Control: public, max-age=900` on feeds; a conditional request
   gets `304`.

**Tests:** each URL form; intersection semantics; 404s; UID stable across a retitle (fails first,
then passes); look-ahead boundary; ETag round trip; the `/feeds` page renders.

**Not in scope:** personal/tokened feeds (item 04); source import (item 05).

**Findings (item 03 session).**

*Failing first.* A synthetic iCal source (`UID:evt-1@example.com`), its event retitled "Quartet
Night" → "Quartet Night — SOLD OUT" between two `upsert_events` calls, on `main` before this change
(`tests/test_feeds.py::test_uid_is_stable_when_an_ical_event_is_retitled`):

    UIDs before the retitle: ['9df43ee3…bd58@peakevents']
    UIDs after the retitle:  ['9df43ee3…bd58@peakevents', 'e4d8dcb9…b5ac@peakevents']

The UID changed **and the old event stayed**: the dedup hash is title + date + venue, so the retitled
event was stored as a new row and the old row stayed in every feed until its date passed. **The ghost
is the dedup defect itself**, so the dedup lookup changed with the UID: a stable UID on top of
title-keyed rows would have put two events with one UID in the feed.

*How each built-in type identifies an event* (what `identity()` in `app/dedup.py` gets):

| Type | Identity the source gives | Kind used |
|---|---|---|
| `ical` | the VEVENT `UID` (+ `RECURRENCE-ID` for an overridden occurrence) | `uid` |
| `ticketmaster` | the Discovery API event `id` | `uid` |
| `jsonld`, `playwright_jsonld` | schema.org `url`, else `@id` | `url`; `slot` if absent or the listing page |
| `squarespace` | the event's `.eventlist-title a` link, else the page URL | `url`, else `slot` |
| `spothopper` | a card link if the card has one, else the page URL | `url`, else `slot` |
| `eventbrite` | the event card's link | `url` |
| `meetup` | the event card's link | `url` |
| `fathom` | the film's page, **shared by every date of that film** | collides in the batch → dedup hash |
| plugins | whatever the plugin sets: `source_uid`, else `url` | as set |

*The rule as built.* Identity key = sha256(source name, kind, value): `uid` the source's own event id,
`url` the event URL (fragment and trailing slash dropped; not the source's own URL), `slot` start
time + normalised venue. The title is never in it. A re-scrape is matched on the identity key first
(and then takes the new start time and venue too, since the source says it is the same event), then
on the dedup hash as before (which still merges one event from two sources). Two events in one
scrape with the same key (a weekly series under one URL, a film's dates, two events in one slot) have
no usable identity and fall back to the dedup hash alone. `events.uid` is written once at insert
(`<identity key or dedup hash>@happenhere`) and never changes; rows stored before this item keep
`<dedup hash>@peakevents`, frozen before their dedup hash is ever rewritten, so an upgrade changes no
existing UID. The digest's `event_identity` is the same UID (old rows: the dedup hash, as before), so
an upgrade changes no digest fingerprint either.

**Still on a hash:** Fathom (every film with more than one date), any source that lists a series under
one URL, and any two events sharing a start time and venue in a source with no event URL. A retitle of
one of those still makes a new UID and a ghost. `spothopper` cards without a link use `slot`, so a
retitle is safe there; a time change keeps the UID but not the new time (item 15).

*Mutants* (each applied alone, then reverted; all three killed, the unmutated file passed 24/24):

    M1 identity key built from the title           → test_uid_is_stable_when_an_ical_event_is_retitled FAILED
    M2 feed UID = the title-based dedup hash       → test_uid_is_stable_when_an_ical_event_is_retitled FAILED
    M3 tag intersection matches ANY tag            → test_a_tag_intersection_needs_every_tag FAILED

*URL forms, as built:* `/feed/all.ics` (alias `/feed/events.ics`), `/feed/tags/<tag>[+<tag>...].ics`,
`/feed/venue/<source-name>.ics`, the page `/feeds`. `X-WR-CALNAME` `<site_name>` or
`<site_name> — music + downtown` / `— <source display name>`; `PRODID -//happenhere//happenhere//EN`.
New config: `site_name` (default "HappenHere"), `feed_lookahead_days` (365). `DTSTAMP` is the row's
`last_seen`, so an unchanged feed is byte-identical and its `ETag` holds between scrapes. Schema:
`events.identity_key`, `events.uid` (indexed) and `sources.tags`, added by `_migrate_schema` at
start-up. The `tags` seam in the import (item 05) is now live. Item 04 can add a tokened route beside
these on `_feed_response` without changing them.

### 04 — Personal feeds and an "artists I listen to" feed — NEEDS MEASUREMENT

A feed that only lists events whose performer matches artists the owner listens to. Inputs to
measure before building: a ListenBrainz user's top artists and similar artists (public API), and
an optional Subsonic-compatible server's starred artists. Personal feeds sit behind a long random
token per feed (rotatable one at a time), because calendar apps cannot send credentials. Measure:
how many artists the inputs give, how event titles name performers across source types, and the
match rate on a synthetic set before choosing a matcher.

### 05 — Source import/export — DONE

`python -m app.sources export > sources.yml` and `python -m app.sources import sources.yml
[--apply]` (dry run by default; prints the add/update/unchanged/would-disable plan). Keyed by
source `name`; fields: display name, type, URL, categories, tags (item 03 if landed, else ignored
with a warning), enabled. Import never deletes: a source missing from the file is reported, and
disabled only with `--disable-missing`. Every URL passes `netguard`. Round-trip test:
export → import is a no-op.

**Built:** `app/sources.py`, tests in `tests/test_sources_io.py`.

    python -m app.sources [--db PATH] export > sources.yml
    python -m app.sources [--db PATH] import FILE [--apply] [--disable-missing]

The file is `sources:` with one mapping per source (`name`, `type` required; `display_name`, `url`,
`categories`, `tags`, `enabled` optional). The whole file is validated first (known type, a name,
every URL through `netguard`, no unknown fields, no duplicate names) and a bad entry refuses the
import, each one named, exit status 1. The write is one transaction. The admin form and the
importer share `check_source_url` and `split_categories`. `tags` is ignored with one warning until
item 03 adds the field to the model (item 03 must then store it and replace
`test_tags_ignored_with_one_warning_without_model_field`). Finding: a URL that does not resolve
refuses the import, so an export of a database holding a source whose host has gone away does not
re-import until that entry is fixed; the same rule as saving it in the admin form.

### 06 — Per-source canary — DONE

After each scrape run, a source with zero upcoming events for two consecutive runs, or a
non-zero `error_count` for three, raises one notification (the existing ntfy settings) naming it;
it re-arms when the source recovers. Shown in the admin source list too. Tests with a fake clock.

**Built** (`app/canary.py`, called from `run_all_scrapers` after the sources, before the image backfill; a canary
fault is logged and never ends the run):

* **Counted:** every ENABLED source, once per run. `empty_runs` counts consecutive runs with no *shown* upcoming
  event (`models.shown_events` from now: not past, not retired); `error_runs` counts consecutive runs with a non-zero
  `error_count`. The two streaks are independent. Trip: `empty_runs >= 2` (`EMPTY`) or `error_runs >= 3` (`FAILING`).
  A manual single-source run (`run_single_scraper`) is not a scrape run and counts nothing.
* **State** on `sources` (`empty_runs`, `error_runs`, `canary_alerted_at`, all nullable, added by `_migrate_schema`).
  A source is *pending* when tripped with `canary_alerted_at` NULL. A run in which it is no longer tripped on either
  condition clears `canary_alerted_at`, so a later trip alerts again; while it stays tripped it is silent, also when
  the cause changes from one condition to the other.
* **One message per run** listing every pending source (display name, the condition, `last_error` as one line cut to
  120 characters). Title `<city_name or HappenHere> — canary: N source(s) quiet or failing` (never the digest's
  title), tag `warning`, `click` = the source's admin edit page when one source is listed, `/admin` when several are
  (needs `public_url`). Same ntfy settings and topic as the digest.
* **The alert is recorded only after the POST succeeded**, so a failed POST, or ntfy not configured yet, leaves the
  source pending and the next run retries it (together with any newly tripped source, still in one message).
* **Disabled sources** are never counted; a run clears a disabled source's streaks and `canary_alerted_at`, so a
  source re-enabled later starts from zero. The admin list shows a disabled source no canary badge.
* **The digest is untouched:** the canary writes no `NotificationLog` row (the digest's gate reads only its own
  `app_meta` keys); `test_the_digest_gate_still_fires_and_skips_as_before` runs the digest between canary runs.
* **Admin:** each tripped source gets a badge in the Status column (`canary: no events` / `canary: failing`, with
  `(alert pending)` until the alert went out), `data-canary="empty|failing"` for the render tests.

**Tests** (`tests/test_canary.py`, 27, a fake clock passed to `canary.check(now)`, a faked ntfy POST, a temp
database): two empty runs trip and one does not; three error runs trip and two do not; past and retired events are
not upcoming; silence while tripped; recovery re-arms (both conditions); a healthy run resets a streak; disabled
never trips and a disabled source's streak is cleared; a failed or raising POST retries; no ntfy configured sends
nothing and sends later when configured; two sources in one run are one message and a later trip lists only the new
one; the click URL; the title is not the digest's; no `NotificationLog` row; the digest gate; the hook in
`run_all_scrapers` and its isolation from a canary fault; the migration of a database without the columns; the three
badge renders.

**Failing first:** before `app/canary.py` existed the module did not collect
(`ImportError: cannot import name 'canary' from 'app'`, 1 error, 0 tests run).
**Mutants** (each run against the 27 tests, then reverted):

| Mutant | Result |
|---|---|
| alert on every run while tripped (drop the `canary_alerted_at is None` filter) | 5 failed (`test_a_tripped_source_does_not_alert_again`, retry, later-trip, click, scrape-run) |
| disabled sources counted (drop the reset branch) | 2 failed (`test_a_disabled_source_never_trips`, `test_disabling_a_counting_source_clears_its_streak`) |
| `conditions()` ignores `enabled` | 1 failed (`test_disabling_a_tripped_source_hides_its_badge_before_the_next_run`); survived until that test was added |
| a failed POST marks the source alerted | 2 failed |
| recovery does not clear the alert | 2 failed |
| one POST per source | 2 failed |
| trip after 1 empty run / after 2 error runs | 6 / 3 failed |

**Not done:** `run_single_scraper` (the admin's manual run) does not feed the streaks; a source with no scraper for
its type (a missing plugin) is counted as empty like any source with no events, which is the signal wanted.
**Deploying:** the first alerts arrive after the second scheduled run (empty sources) and the third (failing ones).

### 07 — Deprecations — DONE

`datetime.utcnow()` (Python 3.12 deprecation; use aware UTC), `ORJSONResponse` (FastAPI
deprecation; drop the custom default response class, keep behaviour), and the authlib/Starlette
test-client warnings about `httpx` (pin-compatible fix or a tracked note if upstream has no
replacement yet). The test run must show no `DeprecationWarning` from this package.

**Findings.** `pytest -q tests/ -W default` on `main` (250 tests) gave 29 warnings, by origin:

| Warning | Origin | Count | Fix |
|---|---|---|---|
| `DeprecationWarning: datetime.utcnow()` | `app/ical_export.py` `feed_rows` (the only `utcnow` in `app/`) | 21 | `datetime.now(UTC).replace(tzinfo=None)`: still naive UTC, the value the column comparison always saw |
| `FastAPIDeprecationWarning: ORJSONResponse` | `app/main.py` default response class | 2 | dropped; `orjson` also dropped from `requirements.txt` (nothing else imports it) |
| `DeprecationWarning: default datetime adapter` (sqlite3) | `tests/test_retire.py` `_retire` bound a `datetime` into raw `text()` SQL | 4 | the test binds `DAY.isoformat(" ")`, the text the old adapter wrote |
| `StarletteDeprecationWarning: httpx with starlette.testclient` | upstream, `fastapi/testclient.py` import | 1 | scoped ignore (below) |
| `AuthlibDeprecationWarning: httpx module` | upstream, `authlib/integrations/httpx_client/_compat.py` | 1 | scoped ignore (below) |

After: `pytest -q tests/` prints **255 passed, no warnings** (250 + 5 new in `tests/test_deprecations.py`).

* **Behaviour pinned first** (`tests/test_deprecations.py`, committed before the fix and green on the old code):
  `/api/events` status, `application/json`, key set and order of the body and of each event, UTF-8 (not
  `\u` escapes) and compact separators, byte-equal to `json.dumps(..., ensure_ascii=False, separators=(",", ":"))`;
  `feed_rows`' default clock is naive and equals naive UTC; `last_scraped` and `NotificationLog.sent_at` round-trip
  naive. Every other stored timestamp in `app/` is `datetime.now()` (naive local), which is not deprecated and was
  not touched.
* **The gate** is `filterwarnings` in `pyproject.toml`: `error` for `DeprecationWarning`, and for FastAPI's and
  Starlette's own warning classes, which derive from `UserWarning` (a plain `error::DeprecationWarning:app` would not
  have caught the `ORJSONResponse` one, which FastAPI raises from its own frames). Two scoped `ignore` entries for the
  `httpx` notices; anything else from a dependency now fails the run, so a dependency bump that adds a deprecation
  is visible in its own PR. `tests/test_deprecations.py` runs a throwaway test through the same configuration in
  both directions (a deprecation raised from an `app.*` module fails, a clean test passes).
* **Mutants** (run against the real suite): `datetime.utcnow()` back in `feed_rows` made 15 of 25 tests in
  `test_feeds.py` fail with the `DeprecationWarning`; `default_response_class=ORJSONResponse` back in `main.py` failed
  `test_retire.py`/`test_smoke.py` with `FastAPIDeprecationWarning`.
* **Upstream `httpx`.** Starlette 1.10's `TestClient` and Authlib 1.9's httpx client both want the **`httpx2`**
  package and fall back to `httpx` with a warning. Moving to it means swapping a pinned runtime dependency
  (`httpx==0.28.1`, which `app/` also uses), not a pin-compatible fix, so it is **not done here**; the two warnings are
  ignored by message and module. Authlib installs `simplefilter("always", AuthlibDeprecationWarning)` on import, which
  overrides ini filters, so `tests/conftest.py` imports `authlib.deprecate` first. **Re-check** when Starlette or
  Authlib drops the `httpx` fallback (the first `import` error will say so) or when a dependency decision on
  `httpx2` is made; then delete both `ignore` lines and `tests/conftest.py`.

### 08 — Release workflow — DONE

`release.yml` bumps `VERSION`, pushes a commit and a tag straight to `main` with a personal access
token, which a PR-only `main` refuses. **Question for the owner:** (a) drop releases (deploy from
`main` SHAs), (b) release from a tag pushed by hand, the workflow only building and publishing, or
(c) the workflow opens a version-bump PR and tags after it merges.

**Decided (owner, 2026-12-06, interactive): (c)** — the release workflow opens a version-bump PR and
tags after it merges.

**Built.**
* `scripts/release.py` holds every decision; `.github/workflows/release.yml` only calls it:
  * `release.py open --bump patch|minor|major [--dry-run]` reads `VERSION`, plans the next version,
    and (a real run, from `main` only) commits it on `release/vX.Y.Z`, pushes that branch and opens a
    PR against `main`. It refuses a tag that exists, a version not above the latest `vX.Y.Z` tag, a
    branch that exists, a malformed `VERSION` and a real run from any ref but `main`. A dry run prints
    the plan and the diff and changes nothing.
  * `release.py tag` runs when `VERSION` changes on `main` (the merged release PR; the workflow's
    `push` trigger is `branches: [main]`, `paths: [VERSION]`). It tags the pushed commit `vX.Y.Z` and
    creates the GitHub release with generated notes. A tag that exists, or a `VERSION` below the
    latest tag, tags nothing, so a re-run is a no-op.
  * Nothing pushes to `main`: the workflow never commits, and the only pushes are the release branch
    and the tag.
* `ci.yml` now also runs on a pushed `v*` tag. Its publish job already tested for `refs/tags/v`, and
  the `type=semver` image tags need it, but no tag trigger existed, so a release tag never published
  a versioned image.
* The workflow's actions are pinned by commit, as item 37 requires (`tests/test_ci_pins.py`);
  `softprops/action-gh-release` is replaced by `gh release create`, one pin fewer.

**Token (operator step, shared with item 37).** The PR and the tag must be pushed by a user whose
events start CI; the job's own `GITHUB_TOKEN`'s do not. Both halves use the repository Actions secret
`PIN_BUMP_TOKEN` (the fine-grained PAT item 37 needs: Contents, Pull requests and Workflows
read/write; set 2026-12-08), falling back to `GITHUB_TOKEN`: the PR opens (if the repository lets Actions open PRs)
but no check starts on it, and the tag publishes no image. The old `GH_PAT` secret is no longer
read. At the time of this change the repository held no Actions secret at all.

**Tests** (`tests/test_release.py`, 23): the version arithmetic, each refusal, the tag rule, the
off-`main` refusal, and that `release.yml` has no `git push ... main` and no `git commit`, triggers on
`VERSION` on `main` and has `dry_run`. They failed on `origin/main` (no `scripts/release.py`).

**Proof.** `release.py open --bump minor --dry-run` and `release.py tag --dry-run` ran from the
branch, then `release.yml` was dispatched on the branch with `bump=minor, dry_run=true` (Actions run
47967412392: green, printed `release plan: 0.1.0 -> 0.2.0 (minor), branch release/v0.2.0, tag v0.2.0` and the
`VERSION` diff; the tag job was skipped). **No release was
cut**: the repository has no tag yet, so the first real release is the operator's call: run **Release**
with a bump type from `main` (`PIN_BUMP_TOKEN` exists since 2026-12-08).
### 09 — Dependency bumps, low risk — DONE

The open Dependabot PRs that touch CI actions or patch-level libraries (not FastAPI, Starlette or
uvicorn: item 10). Each passed CI alone; together they edit the same files. One combined PR with
exactly the versions Dependabot proposed, after reading the release notes of every **major**
action bump (inputs, environment variables, permissions, runtime) and adjusting the workflow if a
note requires it. Local checks, a local `docker build`, and CI green on the combined head. The
superseded Dependabot PRs are closed with a pointer to the combined one. A workflow that only runs
on a tag or by hand (`release.yml`) is named in the PR as not exercised.

**Findings.** One combined PR with exactly the versions Dependabot proposed. Each source PR had all
four required checks green on its own head (Lint & Security, Tests, CodeQL, Docker Build & Scan;
Publish to GHCR skipped by its branch filter).

| Dependabot PR | File(s) | From → to |
|---|---|---|
| 1 | `ci.yml` | `gitleaks/gitleaks-action` v2 → v3 (major) |
| 2 | `requirements.txt` | `apscheduler` 3.11.2 → 3.11.3 |
| 3 | `requirements.txt` | `python-multipart` 0.0.32 → 0.0.33 |
| 4 | `pyproject.toml` | `setuptools` build requirement `>=82.0.1` → `>=84.2.1` |
| 7 | `ci.yml`, `release.yml` | `actions/checkout` v4 → v7 (major, 7 uses) |
| 8 | `ci.yml` | `hadolint/hadolint-action` 3.1.0 → 3.5.0 (minor) |

Release notes of the versions crossed, and what each means here (no workflow change was needed):

* **gitleaks-action v3:** runtime Node 20 → 24; "no changes to inputs, outputs, or behavior".
  GitHub drops Node 20 from hosted runners on 2026-09-16, so v2 would have stopped working. The
  workflow's `GITHUB_TOKEN` env and `pull-requests: read` permission are unchanged.
* **actions/checkout v5:** Node 24, runner ≥ 2.327.1. **v6:** `persist-credentials` writes the
  token to a file under `$RUNNER_TEMP` instead of `.git/config` (runner ≥ 2.329.0 for Docker
  container actions); plain `git` in later steps still works, which is all `release.yml` uses.
  **v7:** refuses a fork-PR checkout under `pull_request_target` and `workflow_run`, and v5.1/v6.1
  backport the `allow-unsafe-pr-checkout` input. Neither trigger exists in these workflows (`push`,
  `pull_request`, `workflow_dispatch` only) and the runners are GitHub-hosted `ubuntu-latest`.
* **hadolint-action 3.2 – 3.5:** only bumps the bundled Hadolint (to 2.15.1); inputs unchanged.
* **apscheduler 3.11.3, python-multipart 0.0.33, setuptools 84.2.1:** patch or build-requirement
  bumps; the image installs `requirements.txt` only, so the `setuptools` line affects no build here.

Local: ruff, black, bandit, pip-audit, gitleaks and pytest (158 passed) clean; `docker build` of the
branch succeeded and the image imports `apscheduler` 3.11.3 and `python-multipart` 0.0.33.
**`release.yml` (manual `workflow_dispatch` only) was not exercised**: its only change is the
`checkout` bump, and item 08 decides whether it survives at all.

### 10 — FastAPI and uvicorn — DONE

FastAPI's and uvicorn's Dependabot PRs together, because FastAPI moves Starlette, which is not
pinned here, and Starlette changes have broken every page before (item 02). Read the changelogs
between the current and proposed versions of FastAPI, Starlette and uvicorn; list each breaking or
deprecation note that touches code here. **Pin Starlette** to the version the new FastAPI
resolves, so it never moves silently again. The full test suite (every page has a render test),
the count of `DeprecationWarning`s before and after, and a smoke run of a scratch container built
from the branch (`AUTH_MODE=local`): `/health`, `/events`, `/events/calendar`, `/feed/events.ics`,
`/admin` redirect, a local sign-in round trip. Item 07 runs after this one (some of its
deprecations may change with the bump).

**Findings.** `fastapi` 0.136.3 → 0.162.0 and `uvicorn[standard]` 0.49.0 → 0.54.0 (exactly what
Dependabot proposed), with `starlette==1.10.0` now pinned in `requirements.txt`.

**Starlette did not move.** The old pins already resolved to Starlette 1.10.0 and 0.162.0
resolves to the same, so the pin changes nothing today; it stops the next FastAPI bump from
moving Starlette unseen. The only new package in the install is `opentelemetry-api` 1.45.2
(Apache-2.0 from its package metadata, 652 KB, requires only `typing-extensions`), a dependency of
the new FastAPI; the app configures no OpenTelemetry.

| Test run (`pytest -q tests/ -W default`) | Before (`origin/main`) | After |
|---|---|---|
| Result | 158 passed | 158 passed |
| Warnings | 5 | 5, the same five |

The five: `StarletteDeprecationWarning` (`httpx` with `starlette.testclient`, from
`fastapi/testclient.py`), `AuthlibDeprecationWarning` (`httpx`, from authlib),
`FastAPIDeprecationWarning` (`ORJSONResponse`, from `app/main.py`), and two `DeprecationWarning`s
for `datetime.utcnow()` (`app/ical_export.py`). None became an error, none was added or removed;
all belong to item 07.

Release notes read for every FastAPI version in (0.136.3, 0.162.0] (67 releases) and uvicorn in
(0.49.0, 0.54.0] (11). What touches code here:

| Change | Version | Here |
|---|---|---|
| `router.routes` becomes a tree of router and route objects | FastAPI 0.137.0 | No code reads `router.routes`; the app uses `include_router` twice. Not affected. |
| Omitted `bool` form fields inferred `False` (0.147), then reverted to the declared default (0.162); empty scalars in form *models* count as missing (0.149); empty file inputs count as missing (0.150) | 0.147 – 0.162 | Not affected: every `Form(...)` here is `str` or `int` (checkbox fields are `str = Form("off")`), no form models, no files. The smoke run posted the settings form with the checkboxes omitted: 302 saved. |
| Defaults of omitted `Query`/`Form` parameters are not validated | 0.148 | Not affected: defaults are plain, valid values. |
| JSON `null` body distinct from an omitted body; header/query/cookie parameter models; `**extra` removed from `Query`/`Form`/etc.; `openapi_prefix`/`**extra` removed from `FastAPI()`; `root_path` parameter deprecated | 0.145 – 0.160 | None used (`grep` for each API in `app/`). |
| OpenTelemetry exporter setup is opt-in | 0.143.0 | Not used. |
| `ORJSONResponse` deprecated | already in 0.136.3 | Still deprecated in 0.162.0, not removed; behaviour unchanged. Item 07's to fix. |
| uvicorn: legacy `websockets` implementation deprecated, `auto` defaults to `websockets-sansio` (0.50); `colorama` dropped from `[standard]` (0.51); experimental `zttp`/HTTP/2 opt-in (0.52 – 0.54); `::1` trusted by default for forwarded headers (0.53) | 0.50 – 0.54 | No WebSocket endpoint, no `--http`/`--loop` flag (the `CMD` uses `--proxy-headers` only). The `::1` default adds the IPv6 loopback to the peers whose `X-Forwarded-*` are trusted; the `CMD` sets no `--forwarded-allow-ips`, so only loopback peers qualify either way. |

**Smoke run.** A scratch container from a local build of the branch (`AUTH_MODE=local`, random
password, anonymous data volume, no published port, `--memory 1g`), driven from inside the container:

* `/health` 200 (`application/json`), `/events` 200, `/events/calendar` 200, `/feed/events.ics` 200
  `text/calendar; charset=utf-8`.
* `/admin` without a session: 302 to `/login?next=/admin`. `POST /login` with a wrong password 401;
  with the right one 302 to `/` with a session cookie; with the cookie `/admin`, `/admin/settings`,
  `/admin/sources/new` and `/admin/digest` all 200; `POST /admin/settings` 302 `?saved=1`.
* `docker logs`: real lifespan started (database, scheduler, digest slot), no traceback and no
  error line; the only warnings are the authlib and `ORJSONResponse` deprecations above.

Local: ruff, black, bandit, pip-audit (no known vulnerabilities), gitleaks clean.

### 11 — Facebook and Instagram; flyers through a vision model — DONE (won't-do)

Many small venues announce shows only on Facebook or Instagram. Before any code, a session
establishes, with dated evidence and the fewest possible requests:

1. **Facebook:** what a logged-out client gets from a public Page's events (page and mobile
   variants), what the Graph API requires for Page events today (permissions, app review, which
   Pages), and whether any calendar export exists for events a user follows. Scraping behind a login
   is out: this project does not hold anyone's social-media credentials.
2. **Instagram:** what a logged-out client gets from a public profile; whether posts carry event
   data or only images.
3. **Flyers through a vision model:** on a set of real event flyers (public posts saved by URL,
   kept outside the repo) and their hand-written truth (title, date, start time, venue, price),
   measure each candidate local vision model (an Ollama-compatible endpoint, configurable) for field
   accuracy, wrong-date rate and time per flyer. A wrong date is worse than a missing event: report it
   separately.

Decide after the numbers: build (which path), or record why not. Whatever is built takes its
endpoint and model from config and never assumes one host.

**Measured 2026-11-04** ([`measurements/11-facebook-instagram-vision.md`](measurements/11-facebook-instagram-vision.md)):

* **Facebook:** logged out, a Page's events tab answers an error page (desktop) or a redirect to
  login (mobile). Graph API access to Page events is restricted to whitelisted partners, and Meta's
  terms bar automated collection outside the APIs. The personal "upcoming events" iCal export
  carries a secret key, which makes it a credential, and it was not tested. **No sanctioned path.**
* **Instagram:** logged out, a profile is a JavaScript shell with no posts. Business Discovery needs
  an approved Meta app (Advanced Access, Business Verification), and its posts are an image plus a
  caption, with **no event data.**
* **Flyers:** 17 public images. The one installed vision model (`gemma3:12b-it-qat`) reads titles
  (13/17) at about 5 s per flyer. Dates fail both ways. Without "today" in the prompt, 4 of 5
  printed dates got the wrong year. With "today" and "do not guess", 8 of 12 undated images got
  today's date. Venue and price are unreliable. Unattended, it would publish events on the wrong day.

**Decision needed (owner):**

1. Record Facebook and Instagram as automated sources **won't-do**: no sanctioned path, per the
   evidence above. *Recommended.*
2. Then choose one:
   * (a) close item 11 as **DONE-WON'T-DO**; or
   * (b) build a **human-confirmed flyer import**. A session can run it as written:
     * The admin uploads an image or pastes a public image URL (fetched through `netguard`).
     * The configured Ollama-compatible endpoint and model (`vision_endpoint`, `vision_model`;
       unset hides the feature) fill a **draft** event form.
     * The draft is never published by itself. The date and start-time fields start empty unless
       the model's value is shown beside them as a suggestion, and an admin must enter or confirm
       both before saving.
     * Tests mock the endpoint, and a render test covers the new page.

   (b) is worth building only if the admin will actually paste flyers. It adds no unattended source.

**Decided (owner, 2026-12-06, interactive): Facebook and Instagram are won't-do; close.** Option (a):
both are recorded as automated sources **won't-do** on the evidence above (no sanctioned path), and the
human-confirmed flyer import (b) is **not built**. Nothing in the code reads either site. Closed with no
code change. Reopen only as a new item, with a sanctioned path to cite.

### 12 — Ticketing platforms as built-in source options — DONE

Make the common ticketing platforms first-class source types, offered in the admin "add source"
form and recognised by auto-detection from a pasted URL: **Eventbrite** (today only a regional
search scraper), **DICE**, **Bandsintown**, **See Tickets** and **Etix**. Per platform, measure
first: how a venue's or organizer's event list is reachable (public API and its key and terms,
JSON-LD on venue pages, an iCal export, or JS-rendered only), what a request returns for a test
venue, and the rate limits. Then build one source type per platform that has a sanctioned or
structured path, each with saved-fixture tests (no live site in CI) and a detection rule; a platform
with no such path is recorded as such, not scraped around.

**Measured 2026-11-04** (`docs/measurements/12-ticketing-platforms.md`, with Ticketmaster and AXS
added for comparison). Only **Ticketmaster** has a sanctioned path that a self-hosted deployment can
use, through Discovery's `venueId`. **DICE, Bandsintown, See Tickets, Etix and AXS** have no open
path: their APIs are partner-only or artist-only, or their terms forbid automated reading, and
every one except DICE refuses a plain HTTP client (403 or a WAF challenge). Each is recorded, and
none gets a type. **Eventbrite** went to item 16 (its type is kept, disabled). The measurement also found two gaps in the
generic JSON-LD reader, which this item fixes:
* G1: Event subtypes such as `EducationEvent` are dropped.
* G2: events nested in `Place.event` are dropped. A DICE venue page lists 30 events that way and
  the reader returns 0.

**Spec:** the measurement doc's "Build spec" section, in four parts:
1. Generic JSON-LD: G1 and G2, de-duplicated, with fixtures.
2. A built-in `ticketmaster_venue` type:
   * pasted URL: a Discovery `venueId` URL, or a ticketmaster.com `/venue/<n>` page resolved once
     through `venues.json` by its `url`;
   * the key stays in config;
   * the paging limit is 1000 items;
   * the field mapping is given in the doc;
   * UID identity: `ticketmaster:<event id>`.
3. Recognition in `discovery.py` of the platforms that cannot be sources, by host and before any
   request, with a note telling the admin to add the venue's own site.
4. No types for the five not-buildable platforms.

**Time zones:** a Ticketmaster `dateTime` (UTC) is converted with `app.tz.tz_of()` (item 17), never a fixed zone.

**Done (PR #34).**
1. `extract_jsonld_events` (`app/scrapers/_html_base.py`) reads `Event`, every `…Event` subtype and
   `Festival`, with `@type` a string or a list (`is_event_type`). It also reads events nested under
   `event`, `events` and `Events` (`NESTED_EVENT_KEYS`), each a list or a single object, under any
   top-level, list or `@graph` item. Only Event types are kept. An event that appears both top level
   and nested is read once. Two items are one event when they have the same `url` and the same
   `startDate`, or, with no `url`, the same `(name, startDate)`. The spec said "by `url`". The start
   is added because two events can share a series page's `url`.
2. `ticketmaster_venue` (`app/scrapers/ticketmaster_venue.py`, label "Ticketmaster venue"):
   * the admin form offers it with a URL hint;
   * a venue page is resolved on detect and on save, never on a scrape. With no match the admin
     gets a 400 or a detection note saying to paste the Discovery id;
   * with `noSpecificTime`, the start is `localDate` alone;
   * the identity is `ticketmaster:<event id>`.
   The regional `ticketmaster` type and the shared `_parse_event` are unchanged, and keep the bare id.
3. Paging is `app.scrapers.ticketmaster.page_discovery_events(client, key, params)`, for item 22 to
   reuse. It stops at the last page, at an empty page, or when `size * page` would reach 1,000.
4. Recognition is `platform_note` in `app/discovery.py`. It checks the host before any request and
   covers `dice.fm`, `bandsintown.com`, `axs.com`, `seetickets.com`, `seetickets.us`, `eventim.us`,
   `etix.com`, and Eventbrite's country sites.
5. Tests: `tests/test_jsonld_nested.py` (29), `tests/test_ticketmaster_venue.py` (33) and
   `tests/test_platform_recognition.py` (20), on synthetic fixtures with a mocked transport. A test
   asserts that no key is left in the log at `DEBUG`.
   * Failing first: 22 of 29 JSON-LD tests failed, and the other two modules failed at import.
   * Mutants: dropping nested events fails 17 tests, and skipping `Events` fails 7. A pager without
     the 1,000 cap fails `test_pager_stops_at_1000_items`.

### 13 — Local scraper plugins — DONE

**Why:** some venues need a scraper written for their one site. That code is about a particular
place, so it does not belong in this generic repository, yet a deployment needs it. A deployment
keeps such scrapers in its own directory and the app loads them as extra source types.

**Spec:**
1. `plugins_dir` in config (env `PLUGINS_DIR`); unset means no plugins.
2. At start-up every `*.py` directly in it is imported (as `happenhere_plugins.<stem>`). Each
   `BaseScraper` subclass defined there with a `SOURCE_TYPE` is registered under that type, with
   `TYPE_LABEL` (or the class name) as its admin label. Same constructor contract as the built-ins
   (`config`, `source_url`, `venue_name`).
3. **Failure never stops the app:** a module that fails to import is skipped and logged at ERROR
   with its traceback; a `SOURCE_TYPE` that collides with a built-in or another plugin is refused and
   logged. The admin page lists loaded plugins and load errors.
4. The plugin API is `app.scrapers.base` (`BaseScraper`, `EventData`, `DEFAULT_HEADERS`) and the
   shared bases (`_html_base`, `_ical_base`, `_playwright_base`); document it in `CLAUDE.md`.
5. **Security:** a plugin is code running with the app's privileges. It is loaded only from the
   configured directory, never from the database, an upload or a URL. Document that the directory
   must be writable only by the operator, and mount it read-only.
6. Detection (`app/discovery.py`) is unchanged: a plugin type is chosen by hand in the source form.

**Tests** (a temp plugin dir): a good plugin registers and scrapes a saved fixture; a module with a
syntax error is skipped and logged while the app starts; a colliding type is refused; no
`PLUGINS_DIR` loads nothing; the admin page renders the plugin list.

**Built:** `app/plugins.py` (`load_plugins`, `unload`, `get_report`), `register_type` /
`unregister_type` in `app/scrapers/registry.py`, `plugins_dir` / `PLUGINS_DIR` in `app/config.py`,
loaded in the lifespan before the database and the scheduler start and by `python -m app.sources`
(so a plugin's type is valid in a `sources.yml`), a "Plugins" panel on `/admin`; tests in
`tests/test_plugins.py`. The API and the security rule are in `CLAUDE.md`.

Choices the spec left open: a class registers only if it is defined in the plugin module (not
imported into it), is not abstract and sets `SOURCE_TYPE` in its own body (a subclass of a built-in
base does not inherit the base's type); `SOURCE_TYPE` must match `[a-z0-9][a-z0-9_-]*`; on a
collision the first module in file-name order wins; `SystemExit` raised by a plugin at import is
caught like any other failure; a missing `PLUGINS_DIR` is reported as an error on the admin page, not
fatal; plugin files named `_*.py` load like any other. Found while building: the `POST
/admin/scrape/{name}` handler renders `admin.html` with its own context and would have crashed on the
new panel; it now passes the plugin report and has a render test.

**Mutant:** with the collision check removed from the loader (and from `register_type`), the
built-in-collision and plugin-collision tests fail, as does the inherited-type test (the mutant also
leaves the registry damaged for later tests).

### 14 — Configurable digest that never repeats itself — DONE

**Why:** today's digest runs daily, decides "new" from a per-event `notified` flag, and its title
hard-codes one city. The owner wants a digest on a configurable interval that **never sends when
nothing new has appeared since the last one it sent**.

**The rule, in the owner's example:** a digest goes out Monday. At the next interval (Thursday)
the list has not changed: nothing is sent. At the following interval (Sunday) there are new events:
it is sent, as scheduled. A skipped run does not move the schedule.

**Spec:**
1. **Settings in the admin UI** (persisted like the others): `digest_enabled` (default on; it does
   nothing until ntfy is configured), `digest_interval_days` (default **3**), `digest_time` (HH:MM,
   default 09:00, in the configured timezone), `digest_window_days` (events starting within the next
   N days, default 14). Saving reschedules the job without a restart.
2. **Schedule:** one job every `digest_interval_days` at `digest_time`, anchored on the last
   *scheduled* run (stored), not on the last *sent* one.
3. **Content:** the upcoming events in the window, sorted by start; at most 20 lines, then "… and
   N more"; a title from the configured site name ("<site> — N events in the next D days"), never a
   hard-coded place; a link to the public events page.
4. **The change gate:** each digest entry has a fingerprint (the event's stable identity; title,
   start time and venue). A run **sends only if the new digest has at least one entry whose
   fingerprint was not in the last SENT digest** (a new event, or a changed title, time or venue).
   Removals alone (events passed or cancelled) never trigger a send. The first run after enabling
   sends. A failed post is not recorded as sent, so the next run retries.
5. Every run writes a `NotificationLog` row: `sent`, `skipped-unchanged`, `skipped-empty`,
   `failed`. Retire the per-event `notified` flag from the decision (keep the column if dropping it
   needs a migration).
6. **Admin page:** "Preview" renders the next digest and says whether it would send and why; "Send
   test" sends it marked TEST and records nothing.

**Tests** (fake clock): the owner's Monday/Thursday/Sunday example exactly; removal-only does not
send; a changed start time sends; first run sends; a failed post retries next run; changing the
interval reschedules; no ntfy settings means no send and no error; the title names no place.

**Built.** `app/digest.py` (schedule, content, gate, preview, test send), `app/ntfy.py` (transport
only), `scheduler.schedule_digest()`, the Digest card on Settings and `/admin/digest` (Preview and
Send test). Tests: `tests/test_digest.py`.

* **Settings** (admin UI only; of these only the older `DIGEST_TIME` is also read from the
  environment, and it wins at every start): `digest_enabled` (default on), `digest_interval_days`
  (3, clamped 1-30), `digest_time` (09:00; a value that is not HH:MM is refused and the old one kept),
  `digest_window_days` (14, clamped 1-365). Saving reschedules the job without a restart.
* **Schedule:** one date job, re-armed after every run. The anchor (`AppMeta` `digest_last_scheduled`)
  is written for every scheduled run, sent or skipped. Slots are anchor + whole intervals at the
  wall-clock `digest_time` in the configured timezone (stable across a DST change). A slot that
  passed while the app was down is skipped, not run late, and the phase is kept. With no anchor the
  first slot is the next `digest_time`.
* **Gate:** the last SENT digest's fingerprints are stored (`digest_last_sent_fingerprints`), written
  only after a successful post. A fingerprint is a hash of `event_identity(ev)` (the feed UID since
  item 03; the dedup hash for a row stored before it), title, start time and venue. Sends iff at
  least one entry is not in that set, or nothing has ever been sent. All entries are fingerprinted,
  not just the 20 listed.
* **`NotificationLog.status`:** `sent`, `skipped-unchanged`, `skipped-empty`, `failed`. "ntfy not
  configured" and "digest off" write no row, so enabling ntfy later still sends the first digest.
  `Event.notified` is no longer read or written by the digest (the column stays).
* **Transport:** the digest is published to ntfy as JSON. The old `Title:` header carried an em dash,
  and httpx refuses a non-ASCII header value, so a title like "<site> — N events" could not have
  been sent that way.
* **Title:** `<city_name or "HappenHere"> — N events in the next D days`. No place is named in code.
* **Mutants** (run against the finished tests; each reverted):
  * gate against the last RUN (the fingerprints stored after every run, sent or not) fails
    `test_a_failed_new_event_on_thursday_is_retried_on_sunday` (the Sunday step: C was new on
    Thursday, its post failed, and the mutant then sees nothing new on Sunday),
    `test_an_event_that_drops_out_and_comes_back_is_not_new` and
    `test_a_failed_post_is_not_recorded_as_sent_and_the_next_run_retries`: 3 failed, 31 passed.
    The plain Monday/Thursday/Sunday test passes under this mutant, because its Sunday has a new
    event whichever digest it is compared with; the two variants above are what separate them.
  * gate that fires on any difference, removals included, fails `test_removal_only_does_not_send`,
    `test_passed_events_alone_do_not_send` and the drop-out test: 3 failed, 31 passed.

### 15 — A re-scraped event keeps its first start time — DONE

**Found by item 14, not fixed there.** `upsert_events` (`app/dedup.py`) refreshes title,
description, end time, address, URL and image on an event it has seen, but never `start_dt` or
`venue_name`. The dedup hash is title + date + venue, so a venue that moves an event's start time
within the same day (7 pm to 9 pm) updates nothing: the public page, the ICS feed and the digest
all keep the old time. Reproduced with two `upsert_events` calls on a synthetic event: the second
call leaves `start_dt` at 19:00. **Spec:** update `start_dt` on a seen event, and let item 03's
stable UID decide what counts as "the same event" first (the feed UID must not change when a time
does). **Test:** the reproduction above, plus a feed test that the UID is unchanged by the edit.

*Since item 03:* an event matched on its identity key (a source UID or event URL) already takes the
new `start_dt` and `venue_name` (`test_a_moved_event_keeps_its_uid_and_its_new_time`). What is left
is the dedup-hash match: a `slot`-identity event whose time moves within the day (its key changes,
the hash matches), and a hash-fallback event. The reproduction above (no URL, no UID) still holds.

*Since item 25:* the rule "a dedup-hash match is a different event" lives in one function,
`app/dedup.py` `is_different_event(row, key, source_id, batch_keys)`; `batch_keys` is the
frozenset of identity keys the batch returned (a key shared within the batch excluded). Today a
same-source match with a different, non-null key is a new row under `timed_hash`, and the old row
retires when the scrape no longer returns it. Item 15's "only the time moved" case is the one where
`row.identity_key not in batch_keys`: that is where an in-place update replaces the new row.

**Built.**
* **The rule, in item 25's helper:** `is_different_event` became `app/dedup.py`
  `hash_match(row, ev, key, source, batch_keys)`, which answers every dedup-hash match with a
  stored row with one of three: `DIFFERENT` (25's new row under `timed_hash`), `MOVED` (this item)
  or `SAME` (merge as before, the stored start time kept).
* **`MOVED`:** the stored row is the same source's, and either (1) both identity keys are `slot`
  keys (start time + venue) and the stored key is not in `batch_keys` (nothing in the batch
  matched the stored row on its own key), or (2) neither side has a usable key (hash fallback).
  The row takes the new `start_dt`, `venue_name` and, when no other row holds it, the new identity
  key; its `uid` and dedup hash stay, and the upsert resolves the event to it, so item 25 does not
  retire it. A stored key the batch did return (an early and a late show both listed) is
  `DIFFERENT`, as in item 25.
* **Only `slot` keys count as a moved time.** A `url` or `uid` key does not change when an event's
  time does, so a different one is the source naming another event: item 25's
  `test_a_late_show_first_seen_alone_gets_its_own_row` (run 2 lists only the late show, under its
  own URL) stays a new row. A row's key is recognised as a `slot` key by recomputing it from the
  row's own start time and venue.
* **Cross-source** matches merge as before and never move another source's start time.

**Failing first** (`tests/test_time_moved.py` against `origin/main`): 4 failed, 3 passed. The
failures: the ROADMAP reproduction (no URL, no UID; 19:00 then 21:00) left two rows, the first at
19:00; the feed carried the old UID at 19:00 and a new UID at 21:00; a hash-fallback event (a
series under one URL) kept 19:00; through `run_single_scraper` the moved event became a retired
19:00 row plus a new 21:00 row with a new UID (`new 1, retired 1`). The 3 that passed are guards:
an early and a late slot show listed together stay two rows; a cross-source match keeps the stored
start; a `url` event whose URL changed is a new row.

**Item 25's tests**, unchanged, all pass: the full suite is 228 passed.

**Mutants** (each against the full suite, then reverted):
* "moved" decided without checking `batch_keys`: fails
  `test_an_early_and_a_late_slot_show_listed_together_stay_two_rows` (1). Item 25's run-2 test
  does not catch it: its shows have `url` keys, which are never `MOVED`; the `slot` version of that
  run 2 is the test above.
* the UID regenerated on the update: fails the reproduction, the feed test and the scrape-run test
  (3).
* the `slot`-kind checks dropped (any different key not in the batch is a moved time): fails item
  25's `test_a_late_show_first_seen_alone_gets_its_own_row` and the `url` guard (2).
* the same-source guard dropped: fails item 25's cross-source merge and "another source returned
  it" tests and the cross-source guard here (3).

**Not covered, filed as item 27:** a second show stored under `timed_hash` whose time moves.

### 16 — Eventbrite: the regional scraper against the terms; a sanctioned path — NEEDS MEASUREMENT

**Found by item 12.** Eventbrite's Terms of Service 13.1 (updated 2025-08-20) say: *"you agree not to
scrape, crawl, or employ any automated means to extract data from the Sites"*. The built-in
`eventbrite` type (`app/scrapers/eventbrite.py`) is a Playwright scraper of
`eventbrite.com/d/<region>/events/`, so it does exactly that. There are two sanctioned paths
(`docs/measurements/12-ticketing-platforms.md`):
* **API v3 with a free private token:** `GET /v3/venues/{id}/events/` or
  `GET /v3/organizations/{id}/events/`. Whether the token reads public events of venues and
  organizations it does not own is unmeasured. API Terms 4.2 requires the consent of each user whose
  content is accessed, and the 2019 changelog points multi-creator readers to the distribution
  partner program. Display rules: title plus a direct link, no past events stored.
* **The distribution partner program**, for which an operator applies.

**Decisions:**
1. Remove the `eventbrite` type, or keep it disabled with a warning in the admin form?
2. Should someone with an Eventbrite account create a private token, so a session can measure
   whether `venues/{id}/events/` returns events the token does not own? If it does, an
   `eventbrite_venue` type follows the `ticketmaster_venue` pattern in item 12.
3. Apply to the partner program, or not?

**Decided (owner, 2026-12-06, interactive):**
1. **Keep the `eventbrite` type, disabled, with a warning** (not removed).
2. **The owner will create a private token**, so a session can measure what it reads. That is an
   operator step; no session creates it.
3. The partner program: not decided here, and not needed until the measurement says the API cannot
   serve a per-venue reader.

**Built (the disabled state).**
* `EventbriteScraper.ENABLED = False` (`DISABLED_REASON` is the warning text) and
  `registry.disabled_reason(type)`, one rule for every type that sets it.
* The admin refuses to **enable** such a type: the toggle, the create and edit forms and an import
  entry with `enabled: true` (or no `enabled`, which means true) all answer with the warning
  (400, or a refused file). A disabled entry is stored as before, with no stored error, so the seeded
  `eventbrite` row and a round-trip export/import stay a no-op. Turning an already-enabled source off
  always works.
* The source form marks the type "(disabled)", clears and locks "Enabled" for it and shows the
  warning under the box.
* `scrape()` raises `ValueError(DISABLED)` before any browser starts, so a source a deployment
  enabled before this rule fails with that text as its `last_error` and retires nothing.
* The parsing code stays (item 26's tests read it through `_scrape_impl`) behind the flag, for a
  sanctioned path to replace it. `tests/test_eventbrite_disabled.py` (9) failed on `origin/main`.

**Measurement, ready to run once the token file exists.** `scripts/measure_eventbrite_api.py` asks
whether `GET /v3/venues/{id}/events/` and `GET /v3/organizations/{id}/events/` return events the token's
own account does not own. It makes at most 10 requests, one at a time (`users/me/`, the organizations the
account owns, then one events call per id given), stops on a 429, never prints or stores the token, and
writes a counts-only report outside the repository (it refuses an `--out` inside it). It runs its own
self-test first (every verdict reachable, all different, a 429 stops it, no ids refused) and refuses to
report if that fails; `tests/test_measure_eventbrite.py` (11) covers it.

    python3 scripts/measure_eventbrite_api.py --token-file <token file> --out <run dir outside the repo> \
        --venue-id <id> [--venue-id <id> ...] [--organization-id <id> ...]

Pick venue ids whose organizers are not the token's own account. **Verdict** `reads_foreign` (an
`eventbrite_venue` type follows the `ticketmaster_venue` pattern, item 12), `owned_only` or `denied`
(only the partner program remains), or `inconclusive` (more ids). **Operator step:** create the private
token and put it where the deployment's notes name (the token's path is deployment information and is
not recorded in this repository); then a session runs the script and writes the counts into
`docs/measurements/16-eventbrite-api.md`. Not measured yet.
### 17 — The hard-coded deployment timezone — DONE

**Found by item 12, not fixed there.** Four places convert or emit times in a fixed zone instead of
the configured one:
* `_parse_dt` in `app/scrapers/_html_base.py`, which serves every JSON-LD source;
* `app/scrapers/_ical_base.py`;
* `app/scrapers/ticketmaster.py`;
* `_TZ_NAME` in `app/ical_export.py`.

`app/scheduler.py` defaults `TZ` to it as well. Measured: a London venue's JSON-LD
`startDate` `2026-11-05T19:00:00+00:00` parses to `12:00`. A deployment in any other zone gets
every offset-carrying time shifted, and its feed labelled with the wrong zone. **Spec:** one helper
returns the configured zone: `cfg.tz` through `tz_of` in `app/digest.py`, which falls back to `UTC`
for an unknown zone. All five places use it. **Tests:** a synthetic JSON-LD event with a `+00:00` offset parses to
local wall-clock time in a configured zone that is not UTC. The ICS `DTSTART` carries the configured
`TZID`.

**Done.** `app/tz.py` holds the one helper: `from app.tz import tz_of` returns a `ZoneInfo` for
`Config.tz` (or, given a `Config`, that one), and `UTC` for an unknown or blank zone (`app.digest.tz_of`
is the same function). Local plugins (item 13) that convert an offset-carrying time import that name.
All five places use it: `_parse_dt` (`_html_base.py`), `_ical_base.py` (start and end),
`ticketmaster.py` (the event time; the `startDateTime` bound is plain UTC and needs no zone),
`ical_export.py` and the scheduler. `ical_export.py` now labels each `DTSTART`/`DTEND` and
`X-WR-TIMEZONE` with the configured `TZID` and builds the `VTIMEZONE` from the tz database
(`Timezone.from_tzinfo`) instead of a hand-written zone block, so the two cannot disagree. The
scheduler takes `Config.tz`, which already reads the `TZ` environment variable. `grep -rn "America/" app/`
now finds only the config default and the settings form's placeholder text. Stored times are still
naive local wall-clock times; only the zone they are converted into changed, and a deployment whose
zone was already the old fixed one gets the same `DTSTART` for every event.

**Tests** (`tests/test_timezone.py`, zones `Asia/Tokyo` and `Europe/London`): first run on the old
code, 19 failed and 3 passed (a `19:00+00:00` JSON-LD start parsed to `12:00` instead of the
configured zone's time, and so on); on the fix, all pass. Mutant: the hard-coded zone put back in
`_parse_dt` fails 5 (the four JSON-LD tests and the source-tree check). The tests cover JSON-LD, iCal
(`Z` start and end), Ticketmaster (`dateTime` in UTC), the feed's `TZID`/`X-WR-TIMEZONE`/`VTIMEZONE`,
a DST zone, byte-stable output and the unknown-zone fall-back to `UTC`.

### 18 — One source's duplicate batch aborts the whole scrape run — DONE

**Found in a deployment (2026-11-04), not fixed there.** Two shows with the same title on the same
day at the same venue (an early and a late show, common at comedy clubs) share the dedup hash
(title + date + venue). `upsert_events` (`app/dedup.py`) looks the hash up in the database only, and
the session has `autoflush=False`, so the second event of the batch does not see the first: both are
inserted and the commit fails with `UNIQUE constraint failed: events.dedup_hash`. `run_all_scrapers`
(`app/jobs.py`) then catches it and calls `session.commit()` on the failed session **without
`rollback()`**, which raises `PendingRollbackError` out of the `except`: the loop ends, every later
source is skipped, and the run reports nothing. Measured: a scheduled-style run stored 0 events after
3 s. `run_single_scraper` has the same `except`.

**Spec:**
1. In one batch, a second event with a hash already taken is the **same event** when its identity
   key (item 03) is the same or absent (merge: refresh the first row), and a **different event**
   when its identity key differs (the late show: stored as its own row under a hash that adds the
   start time, so it never collides with the first).
2. Every `except` around a source's scrape calls `session.rollback()` before recording the error, so
   one failing source costs only its own events; the run goes on to the next source.

**Tests (fail first):** a source returning two same-title same-day shows with different URLs, then a
second source: both shows and the second source's event are stored, and the run completes. A source
whose `upsert_events` raises mid-batch is recorded with its error, the next source still scrapes.

**Findings (item 18 session).**

*Failing first.* `tests/test_scrape_run.py` (a fake scraper type registered for the test) on `main`
before this change: all 5 fail, with the deployment's errors: `UNIQUE constraint failed:
events.dedup_hash`, then `PendingRollbackError` raised out of `run_all_scrapers`' `except`, so the
next source never ran; `run_single_scraper` raised instead of returning its error. Item 03 did not fix
it: its `taken_hashes` guarded only the identity-key path, not the hash path.

*As built.* `upsert_events` keeps the batch's rows by dedup hash. A second event with a taken hash is
the same event when its identity key is the same or absent (refreshed, counted as updated), and a
different event when its key differs: stored under `timed_hash` (title + start time + venue), so the
late show is its own row, its UID comes from its own identity key, and a second run matches both by
key (`test_both_shows_survive_a_second_run_unchanged`). Both `except` blocks in `app/jobs.py` call
`session.rollback()` first: a failing source loses only its own batch, its error is recorded, the
run goes on.

*Mutants* (each alone, then reverted; all killed): M1 no `rollback()` → the two failing-source tests
fail; M2 no batch lookup → the three duplicate tests fail; M3 distinct keys merged → the late show is
lost, two tests fail.

*Left as it was:* a late show that first appears in a **later** run, when the early show's row is
already stored, still matches the early row by dedup hash (the cross-source merge path) and is folded
into it. Telling those apart needs the stored row's source and key compared on that path; the same
question as item 15's hash-fallback match. A plugin-side guard that keeps only the first event per
hash (a workaround some deployments added for this item) can be dropped.

### 19 — `ical` and `spothopper` sources all fail on `SOURCE_NAME` — DONE

**Found in a deployment (2026-11-04).** Every source of type `ical` or `spothopper` fails with
`'GenericICalScraper' / 'GenericSpotHopperScraper' object has no attribute 'SOURCE_NAME'`: the bases
(`app/scrapers/_ical_base.py`, `_spothopper_base.py`) log `self.SOURCE_NAME`, `BaseScraper` only
annotates it, and the generic subclasses never set it. The log call's arguments are evaluated even at
`DEBUG`, so a feed that parsed fine still raises after parsing, and the source's events are lost.
**Spec:** `BaseScraper` gives every scraper a `SOURCE_NAME` (default empty), and the generic
URL-driven scrapers set it to the source's display name, else its URL, so their log lines say which
source spoke. **Tests (fail first):** a synthetic iCal feed and a synthetic SpotHopper page (mocked
transport) each return their future event through the generic scraper.

**Findings (item 19 session).** Failing first, `tests/test_generic_scrapers.py` on `main` before this
change: both generic scrapers raised exactly the deployment's error (`'GenericICalScraper' object has
no attribute 'SOURCE_NAME'`, the same for `GenericSpotHopperScraper`), and the class check found
`jsonld` without one too (it never logged it, so it did not fail). As built: `BaseScraper.SOURCE_NAME`
defaults to `""`, and all five generic URL-driven scrapers set it to the display name, else the URL.
3 tests, all failing before, passing after. A deployment that disabled its `ical`/`spothopper`
sources over this error can re-enable them.

### 20 — Orphaned Chromium never reaped while uvicorn is PID 1 — DONE

**Found in a deployment (2026-11-06).** The image starts uvicorn as the container's PID 1, and
uvicorn does not reap children it did not start. Chromium's helper processes that outlive their
parent (a crashed renderer, a browser killed on timeout) are re-parented to PID 1 and stay as
zombies: 30 `chrome-headless-shell` zombies after two days of scheduled scrapes. Item 01 closed every
browser the app opens; this is the processes Chromium itself leaves. **Spec:** run an init as PID 1:
`init: true` in the example `docker-compose.yml`, the same requirement written next to the image's
`CMD` and in `CLAUDE.md`'s deployment notes (`docker run --init` for a plain run). **Test (fails
first):** the example compose file sets `init: true` for the service.

**Findings (item 20 session).** `tests/test_deploy_example.py` fails on `main` before this change
(the example compose had no `init`) and passes after. As built: `init: true` in the example
`docker-compose.yml`, the requirement next to the `Dockerfile`'s `CMD` and under "Deployment" in
`CLAUDE.md`. Measured in the deployment that found it: after recreating the container with
`init: true` (Docker's `tini` as PID 1, uvicorn its child), 0 zombies, against 30 before. The image
itself still starts uvicorn directly: a deployment that drops `init` gets the zombies back, which is
why the requirement is written in three places rather than only in compose.

### 21 — Secrets in logs: API keys in request lines and error text — DONE

**Found in a deployment (2026-11-06).** `httpx` logs every request at `INFO` as `HTTP Request: GET
<full URL>`, and the Ticketmaster Discovery API takes its key in the query string (`?apikey=...`),
so the key was written to the container log once per request (273 lines in two days). The same URL
is in `httpx.HTTPStatusError`'s text, which `run_all_scrapers` writes to the log with a traceback and
stores in `sources.last_error`, shown in the admin UI. Any plugin that passes a key in a query string
leaks the same way. **Spec:**
1. `httpx` and `httpcore` loggers at `WARNING` (a per-request line is noise at `INFO`).
2. One redaction step for every log record, whichever handler writes it, and for the stored
   `last_error`: the value of a query parameter named `apikey`, `api_key`, `key`, `token`,
   `access_token`, `client_secret` (case-insensitive) becomes `REDACTED`.
3. Logging is configured in one function that the app's start-up calls.

**Tests (fail first):** with logging configured as the app configures it and a mocked Ticketmaster
response of `401`, a scrape run's log output (messages and tracebacks) and the source's
`last_error` do not contain the key; the redaction unit-tests each parameter name and leaves other
parameters alone.

**Findings (item 21 session).**

*Failing first.* The same scrape on `main` before this change (logging as `lifespan` set it up, a
mocked `401` from the Discovery API, a synthetic key): **3 log lines held the key** (httpx's
`HTTP Request: GET ...?apikey=<key>&...` at `INFO`, and the `Scraper tm failed: Client error '401
Unauthorized' for url '...apikey=<key>...'` line with its traceback), and `sources.last_error` held it
too. `tests/test_log_redaction.py` fails on that code (no `configure_logging`), passes after.

*As built.* `app/logredact.py`: `redact(text)` replaces the value of `apikey`, `api_key`, `key`,
`token`, `access_token`, `client_secret` after `?`, `&` or `;` (case-insensitive; `monkey=`,
`tokens=` and prose like `key = value` are untouched). `install()` wraps the log-record factory, so
**every record is redacted at creation**, whatever logger made it and whatever handler writes it
(uvicorn's, a test's, a plugin's): the message, each argument whose text holds a secret (an
`httpx.URL` included), and the traceback text (`exc_text`, which formatters use instead of rendering
`exc_info` again). Arguments keep their shape, because uvicorn's access formatter unpacks
`record.args` (`test_access_log_args_keep_their_shape`). `app.main.configure_logging(cfg)` installs
it, calls `basicConfig` as before and sets `httpx`/`httpcore` to `WARNING`; `lifespan` and the import
CLI call it. `run_all_scrapers`/`run_single_scraper` store `redact(str(exc))` in `last_error`.

*Mutants* (each alone, then reverted): no `install()` in `configure_logging` → 3 tests fail;
`last_error = str(exc)` → `test_a_failed_request_leaves_no_key_in_the_log_or_the_stored_error` fails.

*Not covered:* a secret in a request **header** never reaches a log line here (ntfy's token is a
header; httpx does not log headers). A deployment upgrading from before this item still has old log
lines and old `last_error` values with the key until the log rotates and the source scrapes again.

### 22 — Ticketmaster regional search ignores the radius — DONE

**Found in a deployment (2026-11-04).** The built-in `ticketmaster` type sends `postalCode` +
`radius` to the Discovery API. Measured: with `postalCode` the API returns only events at venues
**in that ZIP** and ignores `radius` (one ZIP at 1, 25 and 75 miles: the same 81 events each; a
ZIP with no venue: 0 at any radius), so `city_radius_miles` does nothing. A real area search
(`latlong` + `radius`) works, but a 25-mile metro search returned 1,822 events, over the API's
paging cap of 1,000 results (`size` × `page` < 1000), so it silently loses the tail. A deployment
covering two cities needs two searches, which one ZIP setting cannot express.

**Decision needed (owner):**
1. (a) Rebuild the regional type on `latlong` + `radius` (a geocoded point in config) and page
   past the cap by splitting the date range into windows that each stay under 1,000; (b) make
   the location per source (its URL carries `latlong`/`radius` or `postalCode`), so a deployment
   adds one regional source per area; (c) drop the regional type in favour of item 12's
   per-venue `ticketmaster_venue` type and document why. *Recommended: (b), with (a)'s date
   windows, since one config value cannot cover several areas.*
2. Whatever is chosen: a source that hits the cap logs it and records it on the source, never
   silently.

**Decided (owner, 2026-11-06): (b) with (a)'s date windows.** Spec:
1. The regional `ticketmaster` source carries its own location: its URL holds `latlong=<lat>,<lon>`
   and `radius` (miles); a source without them is refused on save and on import with a message
   naming the fields. `postalCode` and the global `city_zip`/`city_radius_miles` are no longer
   used by this type (other uses of them unchanged). Two areas = two sources.
2. Paging past the cap: the search runs over date windows (start with the look-ahead split into
   windows; a window whose `page.totalElements` is over 1,000 is halved and re-run) until every
   window is under the cap; events are de-duplicated by Ticketmaster id across windows.
3. A window that still hits the cap at one day logs a warning and records it on the source
   (`last_error`), never silently.
4. The key stays in config; item 21's redaction covers the request lines.
5. Event times (`dateTime`, UTC) are converted with `app.tz.tz_of()` (item 17), never a fixed zone.

**Tests:** saved-fixture pages through a mocked transport; the window split covers the range
exactly once with no gap or overlap; a window over the cap is halved; a second source with
another location does not change the first; a source without `latlong` is refused.

**Built (2026-11-06).** `app/scrapers/ticketmaster.py`:
* **Location.** `regional_location(url)` takes `latlong` (two numbers in range), `radius` (> 0)
  and `unit` (`miles` or `km`, default `miles`) from an `https://app.ticketmaster.com/discovery/v2/events`
  URL, and nothing else from it; a URL carrying `apikey` has no location. `location_problem(url)` is
  one fixed text naming the URL form and the fields. `postalCode` is never sent;
  `city_zip`/`city_radius_miles` are read by nothing now but the settings form (kept there).
* **Windows.** `split_windows(start, end, 30 days)` tiles `[now, now + feed_lookahead_days)`, each
  window's end the next one's start. A window whose first page reports `page.totalElements` over
  1,000 is `halve`d at a whole second and both halves re-run in order (`page_discovery_events` gained
  `on_total`, called after the first page). Events are de-duplicated by id across windows (an event
  on a boundary is read twice and kept once). A window of one day or less over the cap keeps its
  first 1,000.
* **Pacing.** At most one request per `MIN_REQUEST_INTERVAL` (1 s); at most `MAX_REQUESTS_PER_SCRAPE`
  (100) requests per scrape.
* **Never silent.** The one-day cap and the ceiling each log a warning and set the scraper's
  `warnings` and `incomplete`; `app.jobs._store` stores the warnings as the source's `last_error`
  (with `error_count` 0, so the canary does not count it as failing; the admin list shows
  "⚠ warning") and an incomplete scrape retires nothing (item 25 would otherwise retire every
  event it did not reach). A complete scrape clears the warning.
* **Save and import.** `app.sources.location_refusal(type, url)` is the rule; an **enabled**
  regional source without a location is refused by the import (through `failed_check`), the
  create and edit forms and the toggle, with that fixed text. A **disabled** one is stored with
  `last_error` `location missing: ...` (a `CHECK_ERROR_MARKS` mark, so a later import or save
  that passes clears it) and the import plan warns. The seeded `ticketmaster` row carries that
  same `last_error`, so a fresh database exports and re-imports unchanged.
* **Admin form.** The regional type's hint shows the URL form, and its URL field is no longer
  disabled. Event times go through `tz_of(cfg)` (item 17).

**Tests** (`tests/test_ticketmaster_regional.py`, 37; a fake Discovery API that filters by
`startDateTime`/`endDateTime` inclusively, pages and refuses a page at the cap): the location
parser and 11 URLs without a usable location; the scraper sends the URL's location and never the
ZIP; an enabled source without one refuses before any request; a second location leaves the
first's events unchanged; the split covers 1 to 366 days exactly once; halving covers its window;
a boundary event kept once; the requested windows tile the look-ahead; 2,500 events in one month
read in full through halving; 2,500 in ten minutes keep 1,000 per capped window with a warning;
requests at least 1 s apart; the ceiling stops the scrape and says so; a ceiling-hit run stores
the warning, keeps `error_count` 0 and retires nothing, and the next full run clears it; no
`apikey=` in captured logs with `httpx` at DEBUG; import refuses an enabled entry and stores a
disabled one with a warning; the form refuses, stores disabled, the toggle refuses, an edit with
a location enables and clears; the form renders the URL hint. Suite: 389 passed on `main`, 426
with this change. Two existing tests changed: item 21's redaction fixture gives its source a
location (otherwise it fails before the request it stages), and item 24's round-trip test now
expects the seeded placeholder's warning too.

**Failing first:** 25 failed, 11 errors, 1 passed (the enabled-with-location import, which the
old code also accepted).

**Mutants** (each run against the new test file, then restored):
| Mutant | Killed by |
|---|---|
| the split starts the next window one second after the last one ended | `test_the_window_split_covers_the_range_exactly_once[31]` |
| halving drops the instant at the midpoint | `test_halving_covers_the_window_exactly_once` |
| a window over the cap is read as it is, never halved | `test_a_window_over_the_cap_is_halved_and_nothing_is_lost` |
| an incomplete scrape still retires | `test_a_capped_scrape_records_the_warning_and_retires_nothing` |

**Not determined here:** how many windows and requests a real area needs; the deployment's one
live probe goes with its own records, not here.

### 23 — JSON-LD events under a `Place`'s `Events` key — DONE

**Found in a deployment (2026-11-04).** A ticketing platform (Seat Engine) publishes one JSON-LD
`Place` whose capitalised `Events` key lists every event. `extract_jsonld_events`
(`app/scrapers/_html_base.py`) reads top-level items and `@graph` only, so URL detection reports no
events and the `jsonld` scraper returns 0; the deployment works around it with a private plugin.
This is item 12's gap G2 (`Place.event`) with one more key spelling. **Spec:** when an item is a
`Place` (or a subtype), take the events under `event`, `events` and `Events` (a list or a single
object), each kept only if it is an Event type (item 12's G1 subtypes included), de-duplicated
with top-level events; whichever of items 12 and 23 runs first does both spellings, and the other
records that. **Built by item 12, PR #34; item 23 verified it case by case and closed it (2026-11-06).**

| Case | Test (`tests/test_jsonld_nested.py`) |
|---|---|
| key `event`, `events`, `Events`; a list | `test_nested_list_under_a_place[event/events/Events]` |
| the same three keys; a single object | `test_nested_single_object_under_a_place[...]` |
| container is a `Place` | the two tests above |
| container is a `Place` subtype or a list-valued `@type` | `test_nested_under_a_place_subtype` (added by 23; the reader never looked at the container's type, so it needed no code change) |
| container in `@graph`, or in a top-level list | `test_nested_under_a_graph_item[...]`, `test_nested_under_a_top_level_list_item` |
| only Event types kept (G1 subtypes included, a nested `EducationEvent` too) | `test_g1_event_subtypes_are_read`, `test_g1_list_valued_type`, `test_nested_non_events_are_dropped`, `test_nested_under_a_place_subtype` |
| the same event top level and nested is read once; no `url` falls back to `(name, startDate)` | `test_top_level_and_nested_copy_of_one_event_is_read_once`, `test_duplicates_without_url_fall_back_to_name_and_start`, `test_two_events_sharing_a_listing_url_are_not_merged_when_starts_differ` |
| URL detection reports type `jsonld` and the count, per key spelling | `test_detection_reports_jsonld_with_the_nested_count[...]` |

No case was missing. **Tests (spec):** synthetic fixtures for each key spelling, a single object and a list;
detection reports the type `jsonld` and the count; a page with the same event both top-level and
nested yields it once.

### 24 — Import: a disabled entry with a refused URL is stored disabled, not a refused file — DONE

**Found in a deployment (2026-11-04).** `python -m app.sources import` checks every entry's URL
through `netguard`, enabled or not, and one refusal refuses the file (item 05's rule). A source
kept disabled *because* its host does not resolve publicly from the deployment (a DNS filter, a
dead domain) cannot be written down in the file at all, so its blocker is kept as a comment
instead, out of the import's reach. (Item 05's other import finding from the same run, `tags`
reading as a change on every import, is gone since item 03 stored tags: the same file now imports
as 91 unchanged.)

**Decision needed (owner):** (a) keep the rule (a refused URL is never stored), document the
comment workaround; (b) a **disabled** entry whose URL is refused is stored disabled with the
refusal as its `last_error` and a warning in the plan, and enabling it (admin form or a later
import) re-runs the check and refuses there; (c) skip the check for disabled entries without
recording anything. *Recommended: (b): the file stays the whole truth, and nothing unchecked is
ever fetched.* **Decided (owner, 2026-11-06): (b).** Spec:
1. Import: an entry with `enabled: false` whose URL the guard refuses is stored disabled; the
   refusal is written to its `last_error` and shown in the plan as a warning (not an error). An
   **enabled** entry with a refused URL still refuses the file, as now.
2. Enabling a source (admin form toggle or edit, or a later import with `enabled: true`) re-runs
   the guard on its URL and refuses the change if it still fails, with the reason shown.
3. The scraper never fetches a disabled source (unchanged), so nothing unchecked is fetched.
4. Export writes the entry like any other (round trip stays a no-op).
5. (Decided with the build.) A stored disabled entry whose URL passes the guard on a later import
   has the guard-refusal `last_error` cleared; any other `last_error` (a scraper's) stays.

**Tests:** a disabled entry with a refused URL imports (stored, disabled, `last_error` set,
warning in the plan); the same entry enabled refuses the file; enabling the stored source in the
admin form and through an import both re-check and refuse; export → import is a no-op.

**Built (DONE):**
* `app/sources.py`: `failed_check(enabled, label, errors, message, last_error)` is the one place a
  failed per-entry check is judged: an enabled entry refuses the file, a disabled one returns the
  `last_error` to store and the plan shows `warning  <name>: stored disabled, <reason>` (summary
  gains `, N warning(s)`). **Item 22 calls it** for a regional source with no location; its
  `last_error` must start with a mark in `CHECK_ERROR_MARKS` (today `GUARD_REFUSAL_MARK`,
  `"url refused: "`), which is how a later import knows the record is its own and clears it.
* Admin (`app/web/routes.py`): the toggle, the edit form and the create form run the guard when
  the source ends up **enabled** and answer 400 with fixed text per reason code (`netguard.REASONS`,
  via the new `NonPublicURL.code`; never the exception text). A save that leaves a source
  **disabled** stores it with the refusal as `last_error` instead of refusing, so a stored source
  stays editable. Disabling never runs the guard. The admin list shows `⚠ URL refused` (reason in
  the tooltip), and a refused toggle puts the button back (`hx-on::response-error`).
* Tests: `tests/test_sources_io.py` (import, dry run, round trip, enabling by import, clearing,
  a scraper's error kept, the scraper never fetches a disabled source) and
  `tests/test_disabled_source_guard.py` (toggle, edit, create, admin render, fixed-text 400).
* Failing first: 15 of the 44 tests in those two files failed against the unchanged code.
  Mutants: skipping the re-check in the toggle, skipping it in the forms, and letting an enabled
  refused entry through each fail their tests.

### 25 — A same-title show first seen in a later run gets its own row; vanished rows retire — DONE

**Found by item 18, left there.** Item 18 keeps two same-title shows of one day apart **within one
batch** (different identity keys → the second gets `timed_hash`). If the late show appears only in
a **later** run (added after the early show was stored), `upsert_events` finds no row by its
identity key, then finds the early show's row by dedup hash (title + date + venue) and refreshes
it: the late show never gets a row, and the early row takes the late show's title and URL (its
start time stays, item 15). A show added later in the week at a comedy club is exactly this.

**Decision needed (owner):** on the dedup-hash match, when the stored row is from the **same
source** and carries a **different, non-null identity key**, (a) treat it as a different event
and store the new one under `timed_hash` (risk: a source that changes an event's URL leaves the
old row as a ghost until its date passes), or (b) as (a), and also retire a same-source row that
a later full scrape no longer returns (needs "seen in this run" tracking; overlaps item 15's
hash-fallback match), or (c) keep merging. *Recommended: (b); (a) alone if (b) waits on item 15.*
Cross-source matches (the same event from two sources) keep merging either way.

**Decided (owner, 2026-11-06): (b).** Spec:
1. On the dedup-hash match in `upsert_events`, when the stored row has the **same source** and a
   **different, non-null identity key**, the new event is a different event: stored under
   `timed_hash` with its own UID. Cross-source matches keep merging.
2. **Retiring:** after a source's scrape **succeeds and returns at least one event**, its upcoming
   rows (start in the future) that this scrape did not return are marked retired (a new nullable
   `retired_at`; `_migrate_schema`), not deleted. Feeds, the events page, the API and the digest
   skip retired rows. A retired row that a later scrape returns again is un-retired (same UID).
   A failed scrape or one that returns 0 events retires nothing (item 06's canary owns that case).
3. Matching for retirement uses the same identity as the upsert (identity key, else dedup hash),
   so an unchanged event is never retired.

**Overlap with item 15** (a re-scraped event keeps its first start time): 25(b) covers 15's
remaining cases in effect but **does not subsume it**. A `slot`-identity event whose time moves
within the day gets a new key, so under 25 it becomes a new row with a **new UID** and the old row
is retired: the time is right, but a calendar app sees a deletion and a new event, which item 15's
spec forbids (the feed UID must not change when a time does). Hash-fallback events (no usable key)
still merge as before. Item 15 stays READY for that; whichever of 15 and 25 runs second rebases on
the other, and 15 should prefer "same source, same title and day, only the time moved, nothing
else matched" as an update over 25's new row.

**Tests:** run 1 stores the early show; run 2 returns early + late: two rows, the early row
unchanged; run 3 returns only the late show: the early row is retired and leaves the feed; run 4
returns it again: un-retired, same UID; a failed scrape and a 0-event scrape retire nothing; a
cross-source duplicate still merges.

**Built.**
* **The rule, in one place:** `app/dedup.py` `is_different_event(row, key, source_id, batch_keys)`.
  `upsert_events` asks it on every dedup-hash match with a stored row; on "different" the event is
  looked up and stored under `timed_hash` with its own UID (the rule item 18 already applied within
  one batch). `batch_keys` (every identity key the batch returned, shared keys excluded) is passed
  for item 15 and not read here.
* **Retiring:** `Event.retired_at` (nullable; `_migrate_schema` adds it and logs
  `Schema: added events.retired_at`). `app/jobs.py` `_store` runs both scrape paths (the scheduled
  run and the admin's single-source scrape): after a scrape with at least one event,
  `dedup.retire_unreturned` sets `retired_at` on the source's rows that start after the scrape
  began and that the upsert did not resolve to. Matching is the upsert's own (`upsert_events(...,
  returned=)` collects the rows it resolved each event to: identity key, else dedup hash), so an
  unchanged event is never retired. In a full run the rows every earlier source returned are kept
  too: a row that another source merged into and still lists does not retire with the source that
  stored it. A single-source scrape knows only its own rows, so such a row can retire there and is
  un-retired by the next full run. Retiring changes nothing else, `last_seen` included; a row that
  any scrape returns again is un-retired by `_refresh`, keeping its UID. The admin's scrape result
  shows the retired count.
* **One filter:** `app/models.py` `shown_events(session, start, end)` is the only query of events a
  reader sees: the feeds and `/feeds`, the events page, its partial and calendar, `/api/events`, the
  category list and the digest. `test_every_event_window_query_goes_through_the_one_filter` fails on
  a `start_dt` filter written anywhere else in `app/`.
* **Digest:** a retired row leaves the digest; its fingerprint missing is a removal, so a retirement
  alone sends nothing (item 14's gate, unchanged). A retired row keeps every field.

**Failing first** (`tests/test_retire.py` against `origin/main` before the change): 9 failed, 7
passed. The failures: run 2 "the late show has no row of its own" (listed before the early show it
folded into it); "the late show folded into the early row" when it is listed alone; a retired row
returned by a full run; the four consumer tests and the migration test (`no such column:
retired_at`); the one-filter test (7 `start_dt` filters outside the helper). The 7 that passed are
the guards the mutants below need: a failed scrape, a 0-event scrape, a past row and an unchanged
event retire nothing; a cross-source duplicate merges; a row another source returned this run is
kept; a same-source row with no identity key still merges.

**Mutants** (each against the full suite, 221 tests, then reverted):
* retire on a 0-event scrape: fails `test_a_zero_event_scrape_retires_nothing` (1 failed).
* `is_different_event` always false (merging as before): fails `test_runs_one_to_four` and
  `test_a_late_show_first_seen_alone_gets_its_own_row` (2).
* the same-source condition removed: fails `test_a_cross_source_duplicate_still_merges` and
  `test_a_row_another_source_returned_this_run_is_not_retired` (2).
* `shown_events` ignoring `retired_at`: fails the feed, events-page, API and digest tests and run 3
  (5).
* the feed, the digest, or the events page/API querying around `shown_events`: fails that
  consumer's test and the one-filter test (3, 2 and 3).
* rows other sources returned this run not protected: fails
  `test_a_row_another_source_returned_this_run_is_not_retired` (1).
* a returned row not un-retired: fails run 4 and `test_a_retired_row_returned_by_a_full_run_keeps_its_uid` (2).

**Truncated lists** (read from each built-in type's code; a type that can stop listing a real
event retires it until it is listed again):

| Type | Can it truncate? | Why |
|---|---|---|
| `ticketmaster` | since item 22, only when it says so | Item 22 reads the look-ahead in date windows under the 1,000 cap. A one-day window still over the cap, or the request ceiling, makes the scrape `incomplete`: it records a warning and retires nothing. |
| `eventbrite` | yes | Four fixed scrolls of a lazy-loading page; it also keeps one event per title (first 40 characters) and day, so a second show that day is never returned. |
| `meetup` | yes | Three fixed scrolls of a lazy-loading search page. |
| `ical` | yes, by site | One GET, no paging. A WordPress events-calendar export can carry only the events of the list page it was exported from (that plugin's export follows the current view; not checked against a live feed here); a full calendar feed is complete. |
| `jsonld` | yes, by site | One page, no "next" link followed; a site that pages its list loses what is past page 1, and a new early event pushes the last one off it. |
| `playwright_jsonld` | yes, by site | One render, no scrolling: a lazy-loading list gives what the first view loads. |
| `squarespace` | yes, by site | One page of the events collection; a paginated collection loses its later pages. |
| `spothopper` | yes, by site | One page of the widget; both variants also keep one event per title and day. |
| `fathom` | no cap in code | One render of the releases page, every card read. Whether the page lists every release was not determined. |

Filed as **item 26**. Not a STOP: retirement is reversible and a retired row comes back, UID and
all, when it is listed again.

The table is what the code did when this item shipped: item 26 removed the per-title-per-day
de-duplication in `eventbrite` and `spothopper`, and caps the retirement at the latest event a
scrape returned.

**Item 15 landed on top of this:** `is_different_event` is now `hash_match`, which also says when a
dedup-hash match is the same `slot` event with a moved time (updated in place, same UID).

### 26 — Scrapers that can return a truncated list retire events that are still on — DONE

**Found by item 25.** Item 25 retires a source's upcoming rows that a successful scrape (at least
one event) did not return. Every built-in type except `fathom` can return less than the source's
whole list (item 25's table): fixed scroll counts (`eventbrite`, `meetup`), a 1,000-result paging
cap (`ticketmaster`; item 22 has since read past it and makes a capped scrape retire nothing), one page with no paging (`ical` exports of a list view, `jsonld`,
`squarespace`, `spothopper`, `playwright_jsonld`), and per-title-per-day de-duplication inside
`eventbrite` and `spothopper` that drops a second show. Such a row leaves the feeds until a later
scrape lists it again; in a calendar app it disappears and comes back.

**Decision needed (owner):**
1. (a) A per-type flag (`COMPLETE_LIST = False`) on the types that cannot see the whole list, which
   then retire nothing; (b) fix each type to read the whole list (scroll until no new card, follow
   "next" links, item 22's date windows for Ticketmaster) and keep retiring everywhere; (c) retire
   only rows starting before the latest event the scrape returned (a list cut at its far end then
   retires nothing past the cut),
   which covers the paging and scroll caps but not the per-day de-duplication.
2. Whether a plugin type declares the same flag.
*Recommended: (c) for every type, plus removing the per-title-per-day de-duplication in
`eventbrite` and `spothopper` (item 18's `timed_hash` already keeps two shows apart).*

**Measure first if wanted:** the retired count per source over a few runs of a deployment says
which types truncate in practice; item 25's first deployment recorded one run.

**Decided (owner, 2026-11-10): (c), for every type, plugin types included, no per-type flag;
and the per-title-per-day de-duplication in `eventbrite` and `spothopper` is removed** (item
18's `timed_hash` already keeps two shows apart). A successful scrape retires only the source's
rows that start **before the latest event the scrape returned**; a list cut off at its far end
retires nothing past the cut. "Latest" is the source's own, never the run's: item 25's
cross-source `seen` protection stays as it is.

**Built.**
* **The rule, in one place:** `app/dedup.py` `retire_unreturned(session, source_id, returned,
  now, cut, cuts=None)`. `cut` is the latest start the scrape returned; a candidate row retires
  only when it was not returned, starts after the scrape began (item 25) and starts **strictly
  before** the cut. `cuts` is the same per searched location for a location-aware source (item
  30): a row linked (`event_locations`) to any searched location is judged against the **latest**
  of its linked locations' cuts; a row linked to none of them is judged against `cut`.
* `app/jobs.py` `_store` computes `cut` from the batch (`max` of the events' starts, start-less
  events skipped) and `_run_source` records each location's own latest start while it merges the
  fan-out, so each location's list keeps its own far end.
* `app/scrapers/eventbrite.py` and `app/scrapers/_spothopper_base.py` (both variants) no longer
  keep one event per title and day.

**The cut, case by case** (every case has a test in `tests/test_truncation_cut.py` unless
noted):

| Case | Cut | Why |
|---|---|---|
| a plain list (one page, a fixed scroll count, an iCal export, a plugin type) | the latest start returned | the list may have stopped anywhere past its last event |
| a row not returned, before the cut | retires | the list reached past it and did not list it |
| a row not returned, at the same start as the cut | kept | the list may have been cut between two shows at one time; only `<` is safe |
| a row not returned, past the cut | kept, un-retired, until a later scrape's cut passes it | nothing in the list says it is gone; it retires once the list reaches past it again |
| item 30's per-area fan-out (Ticketmaster regional, Eventbrite, Meetup, a plugin with `LOCATION_AWARE`) | one cut per searched location; a row linked to any of them takes the **latest** of its linked locations' cuts; a row linked to none (stored before item 30, or found for a location the source no longer searches) takes the source's own cut | each location's search is its own list; a location whose list reached past the row without it says the row is gone, whatever a shorter list elsewhere says. A failed location already retires nothing (item 30) |
| item 22's Ticketmaster date windows, complete | the latest event read, as for any list | the windows tile the look-ahead, but the rule is one rule; an event dropped between the latest one and the look-ahead end stays until a later event moves the cut past it (`tests/test_ticketmaster_regional.py`, `test_a_complete_windowed_scrape_retires_only_up_to_its_latest_event`) |
| item 22's `incomplete` scrape (a window over the cap at one day, the request ceiling) | nothing retires | unchanged from item 22: the scrape did not read all it meant to |
| a scrape whose events are all past | nothing retires | the cut is before now, and only rows after the scrape began are candidates |
| a scrape whose events are all on one day | the day's latest start | rows before it retire, the day's own rows are returned, later days are kept |
| a returned event with no start | the scrape fails for the source, nothing stored, nothing retires | `EventData.start_dt` is required; the upsert refuses it and the source records the error. `_store` skips a start-less event when it computes the cut anyway |
| a failed scrape, a 0-event scrape, an unchanged event, a row another source returned this run | nothing retires | item 25's guards, unchanged (`tests/test_retire.py`) |
| a retired row returned again | un-retired with the UID it always had | item 25, unchanged |

**The in-scraper de-duplication survey** (every `seen` set in the built-in types):

| Type | Key | Verdict |
|---|---|---|
| `eventbrite` | title (40 chars) + day | dropped a real second show: **removed** |
| `spothopper`, variants A and B | title + day | dropped a real second show: **removed** |
| `_html_base.extract_jsonld_events` (`jsonld`, `playwright_jsonld`, `squarespace`) | URL + full start, else name + full start | two shows at two times differ; it drops only one event listed twice on a page |
| `fathom` | title + day | drops a repeated date, not a second show: its date list carries no time, so two screenings on one day parse to one start and would be one event anyway (item 28). Not filed |
| `ticketmaster` | the platform's event id across windows | not a per-day key |
| `ticketmaster_venue`, `meetup`, `ical`, `generic` | none | — |

**Failing first** (`tests/test_truncation_cut.py` and the Ticketmaster window test against a
`git archive` of `origin/main` before the change): 13 failed, 3 passed. The failures: the
truncated list, the row before the cut, the row at the cut, the source's own cut, the all-past
scrape, the one-day scrape, the two fan-out tests, Eventbrite's and both spothopper variants'
two shows, the plugin type, and the windowed Ticketmaster scrape. The 3 that passed are the
guards: a start-less event fails the scrape, a failed or empty scrape retires nothing, a
returned row is un-retired with its UID.

**Mutants** (each against the full suite, 604 tests, then restored):
| Mutant | Killed by |
|---|---|
| the cut ignored (item 25's behaviour) | 9 failed: every cut test, both fan-out tests, the plugin type |
| the cut taken across every source of the run (the run's latest row) | `test_the_cut_is_the_sources_own_never_the_runs` |
| `<` the cut made `<=` | `test_a_row_with_the_same_start_as_the_cut_is_kept` |
| the per-title-per-day de-dup restored in `eventbrite` | `test_eventbrite_keeps_two_same_title_shows_on_one_day` |
| the same restored in both `spothopper` variants | both `test_spothopper_keeps_two_same_title_shows_on_one_day` cases |
| the fan-out judged against the source's cut, not each location's | `test_each_locations_list_has_its_own_cut` |
| the fan-out taking the **earliest** of a row's linked cuts instead of the latest | `test_each_locations_list_has_its_own_cut` |

A deployment's own before/after count per source type is the deployment's record, not this
file's (the tail's "Run output" rule).

### 27 — A second show whose time moves gets a new row and UID — DONE (accepted limitation)

**Found by item 15, left there.** Item 15 updates a moved event in place only on a dedup-hash
match (title + date + venue). A second show of one title on one day is stored under `timed_hash`
(the hash plus its start time, items 18 and 25). If that show's time moves (21:30 to 22:00) while
the first show is still listed, its new `slot` key matches nothing, its dedup hash resolves to the
first show (`DIFFERENT`, the key was returned), and its new `timed_hash` matches nothing: it is
stored as a new row with a new UID and the 21:30 row retires. A calendar app sees a deletion and a
new event, which item 15 forbids for the first show.

**Decision needed (owner):** (a) on a `DIFFERENT` match, look for a same-source, same-title,
same-day, same-venue row whose `slot` key the batch did not return, and move it (more matching
rules, one more query per such event); (b) accept it: a second show whose time moves is rare.
*Recommended: (b) until a deployment shows it; (a) if it does.*

**Decided (owner, 2026-12-06, interactive): (b), accept it.** The duplicate on a moved time of a second
show stays a **known limitation** until a deployment shows it; no code changes. If one does, reopen as
a new item with option (a) as its spec: on a `DIFFERENT` match, look for a same-source, same-title,
same-day, same-venue row whose `slot` key the batch did not return, and move it.

### 28 — One show listed twice in one batch under two ids is one event — DONE

**Found 2026-11-09** by a deployment measuring a regional `ticketmaster` source against its
per-venue sources on a copy of its database (counts only here; the measurement stays with the
deployment). A ticketing platform can list one show under two event ids: the same title, venue
and **exact start**. Item 18 made any same-hash pair with different identity keys in one batch a
second show of the day, so the second id got a row of its own under `timed_hash` and the feed
showed the show twice. In that measurement 16 of the regional sources' new rows were this case;
the remaining double listings had another venue name or another title (not a dedup-hash case).

**Spec (owner, 2026-11-09):** within one batch, an event whose dedup hash (title + day + venue)
matches an earlier event of the batch **and whose start equals that earlier event's start** is
the same event, whatever its identity key: it refreshes that row, no new row. A different start
keeps item 18's rule (another show). Across runs nothing changes: a later run that returns only
the second id is item 25's case (a different key on the same source: its own row, the old one
retires).

**Built:** `app/dedup.py` `upsert_events` keeps, per dedup hash, the start its first event in the
batch gave (`batch_start`), on both the identity-key path and the hash path; the in-batch match
merges when the keys agree, either is absent, or the starts are equal. The merged event's row is
in `returned`, so nothing retires on the next run.

**Failing first** (`tests/test_same_start_one_event.py` against `origin/main`): 3 failed, 3
passed. The failures: two ids for one show in one batch (2 rows), the same merging into another
source's row (2 shown rows), and a second run of that batch (2 new). The 3 passing are the guards:
two ids at two times stay two shows (item 18), the same start at another venue and the same start
with another title stay two events.

**Mutants** (each against the full suite, then reverted):
* the start comparison removed: fails the 3 tests above (3 failed).
* `batch_start` not set on the identity-key path: fails
  `test_the_merged_id_is_returned_and_nothing_retires` (1 failed of 432).

### 29 — No deployment location in the repository — DONE

**Found 2026-11-09** (owner's rule: nothing about a deployment's location goes in this public
repository: no city, region, postal code, coordinates, timezone name tied to it, host name or LAN
address). Defaults and examples use a neutral city (New York, Los Angeles); tests use the
documentation address ranges (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`, `2001:db8::/32`)
or neutral private examples. **Git history keeps the old text:** the owner declined a history
rewrite; this item removes it from the tree only.

**Scrubbed:**
* `Dockerfile`: the image description named a city; now generic.
* `app/config.py`: the Eventbrite region and Meetup location examples named a city; now New York.
* `app/scrapers/meetup.py`: an unset `meetup_location` fell back to a built-in city. **Behaviour
  change:** there is no default; an unconfigured Meetup source refuses before Chromium starts
  (`ValueError`, recorded as the source's `last_error`, logged as a warning).
* `app/pexels.py`: the photo-query stop words included a city name; removed.
* `app/scrapers/_spothopper_base.py`: the two template variants were labelled with venue names.
* `app/web/static/style.css`: a badge class named after a deployment's source.
* `tests/test_netguard.py`, `tests/test_sources_io.py`: LAN addresses and a `.lan` host replaced by
  documentation-range addresses, neutral RFC 1918 examples and `router.internal`; the refused-address
  list gained the three IPv4 documentation ranges and `2001:db8::/32`.
* `tests/test_smoke.py`: a venue name in the slug test.
* Item 17's title and text named the old fixed zone; now "the deployment timezone".

Kept: the `@peakevents` UID suffix of rows stored before item 03 (a feed UID cannot change) and the
predecessor project's name where it explains that suffix or the Chromium leak.

**Failing first** (`tests/test_meetup_location.py` against `origin/main`): the unconfigured-source
test failed (the scraper reached Chromium with the built-in city); the configured-location test passed.

### 30 — Search locations — DONE

**Owner's spec (2026-11-09).** The admin keeps a list of one or more **search locations**. Each is
entered as a US ZIP code or a US city name (with its state), or as latitude/longitude by hand
(non-US), and carries a **label** and a **radius** (miles or km). A user who lives near, not in, a
city enters the ZIP or coordinates that fit and can edit or re-enter a location at any time. Several
locations are allowed and every one is scraped.
* **Fan-out:** every built-in source type that takes a location (Ticketmaster regional, Eventbrite,
  Meetup, and any later one) runs once per location: its stored URL/settings carry no location of
  their own any more, the location comes from the list. A regional source's events are stored with
  the location they came from (item 31 uses it). Per-venue types (`ticketmaster_venue`, `jsonld`, …)
  are not location-aware and do not fan out.
* **Resolving ZIP / city to coordinates is OFFLINE** (owner's decision: no lookup leaves the box).
  The image bundles the US Census Bureau Gazetteer files (ZCTA for ZIP codes and Places for cities;
  public domain), trimmed to the columns needed (id, name, state, latitude, longitude). An entry that
  does not resolve is refused with a fixed message; a non-US location is entered as lat/long.
* **No default locations ship.** A fresh install has an empty list and the location-aware sources
  do nothing until one is added (as item 29 did for Meetup). Docs and examples use New York and
  Los Angeles. A deployment's own locations live only in its database or its private config.
* **Replaces** `city_zip`, `city_name`, `city_radius_miles`, `eventbrite_region` and
  `meetup_location` (and the Ticketmaster `latlong`/`radius` in the regional source's URL, item 22).
  Migration: a deployment's existing values become one location (label from `city_name`, or
  "Default"), and a regional `ticketmaster` URL's `latlong`/`radius` becomes a location; nothing is
  lost on upgrade. Each location's identity is its label, so a source's event keys must not change
  when its location list is edited (re-keying = new UIDs, see item 12's note).
* **Tests:** ZIP, city + state and lat/long resolve from a small synthetic Gazetteer fixture (the
  real files are not read in tests); an unknown entry is refused; two locations make two requests
  per location-aware source; an empty list scrapes nothing and records why; the migration turns the
  old settings into one location; no request carries a lookup to a geocoding service.
* **Open, not blocking:** the trimmed files' size in the image (a few MB as text; measure at build);
  refreshing them with each yearly Census release is a manual rebuild.

**Built (2026-11-09).**
* **The list:** `app/locations.py`, Admin > Locations (`/admin/locations`: add, edit, delete), and
  `locations:` in the import file (keyed by label, added or updated, never deleted). Each location
  stores what was typed, the coordinates and place it resolved to, a radius (1-500) and its unit
  (miles or km), and optional per-platform values (a Meetup location, an Eventbrite region) that
  win over the ones derived from the place. A refused entry gets fixed text per reason.
* **Offline lookup:** `app/gazetteer.py` over `app/geodata/` (US Census Bureau **2026** Gazetteer
  Files, ZCTA + Places, public domain; download URLs, checksums and the refresh recipe in
  `app/geodata/SOURCE.md`; trimmed by `scripts/gazetteer_trim.py`). `GAZETTEER_DIR` overrides the
  directory (the tests point it at `tests/fixtures/gazetteer`). A ZIP+4 resolves as its ZIP;
  "Saint"/"St." and a place's short names ("Nashville" for "Nashville-Davidson") resolve.
* **Fan-out:** a scraper class with `LOCATION_AWARE = True` (Ticketmaster regional, Eventbrite,
  Meetup; a plugin may set it) takes `location=` (`SearchArea`) and runs once per location assigned
  to its source. `Source.location_ids`: NULL = every location (the default), a list = exactly those,
  so two regional sources can each keep their own area. The searches merge into one batch; an event
  two locations return is one row, linked to both (`event_locations`, for item 31). A failed search
  costs only its own location's events: the rest are stored, nothing retires, the source reports it.
  An empty list, or a source assigned none, searches nothing and records why (`last_error`).
* **Keys do not move:** an identity key is `sha256(source name, kind, value)` (`app/dedup.py`),
  never a location, so adding, renaming or re-entering a location never changes a feed UID.
* **Migration** (`locations.migrate`, every start, idempotent): the old `city_zip` / `city_name` /
  `city_radius_miles` / `eventbrite_region` / `meetup_location` become one location, once (label
  `city_name` or "Default"); a regional `ticketmaster` URL's `latlong`/`radius`/`unit` becomes a
  location assigned to that source alone (an existing location with the same point, radius and
  unit is reused), and the URL keeps only its scheme, host and path. A fresh database creates no
  location. The import and the admin form now refuse an enabled regional URL that still carries an
  area (`LOCATION_IN_URL`); a disabled one is stored with the warning (item 24's rule).
* **Display:** the events page heading and the admin header list the location labels; the digest
  and canary titles use `site_name` (they used `city_name`). The settings page lost its city and
  regional-scraper fields.

**Tests:** `tests/test_search_locations.py` (70), plus item 22's and 29's tests rewritten for the
location (`test_ticketmaster_regional.py`, `test_meetup_location.py`). A no-network probe (every
`socket` connect and DNS lookup fails and is recorded; its self-test proves it catches a request)
shows no lookup leaves the box. **Failing first** (the new tests on `origin/main`'s code): the four
modules that import `app.locations` / `app.gazetteer` / `SearchArea` fail to import, and 3 tests
fail (2 digest titles now from `site_name`, the seeded Ticketmaster source no longer warns); the
other 384 pass. CodeQL's first PR run flagged the entry parser (`py/polynomial-redos`, twice); fixed
in code: an entry over 120 characters is refused before any pattern runs, each pattern matches one
token. **Mutants**, each failing tests:

| Mutant | Failing tests |
|---|---|
| fan-out ignores the source's location assignment | 4 (assigned-only, two sources each their own area, assigned none, migrated source searches what its URL did) |
| the migration drops a source's radius (default 25) | 3 |
| the migration gives a regional source every location (double scrape) | 4 |
| an event's key carries its location (keys move) | 2 (editing the list never moves a key or UID; a migrated source's events keep their keys and UIDs) |

**Image:** +4,479,342 bytes, CI-built `sha-ecf94df` against `sha-9f20720` (`docker image inspect`; the
local same-builder pair gave +4,478,594): the trimmed files are 2.2 MB, counted twice because the Dockerfile's
`chown -R /app` layer re-copies everything under `/app` (a `COPY --chown` would not; not changed
here).

**Findings, not fixed here:**
* **Nearest is not "in"** (fixed in this item, recorded for the next refresh): naming a point by the
  nearest place's internal point picked a small enclave over the city around it. The Places file
  has no outlines; `nearest_place` takes the largest place whose equal-area circle contains the
  point, else the nearest, which is why `places.tsv` keeps the land area (a sixth column beyond the
  five the spec listed).
* **Meetup and Eventbrite ignore the radius.** Eventbrite's region page takes none; Meetup keeps its
  fixed `distance=tenMiles` (its distance values were not verified against the live site, and a test
  never fetches it). Both build their search from the location's city and state, or its own value.
* **Refreshing the Gazetteer is manual** (each yearly release): `app/geodata/SOURCE.md`.

### 31 — Area feeds — DONE

**Owner's spec (2026-11-09).** Each search location's label (item 30) is an **area**. Every source
carries its area (a per-venue source is assigned one by the admin; a location-aware source's events
carry the location they were found for). Subscribers pick one, several or all areas **without the
admin disabling any source**:
* `/feed/area/<label>.ics` per area (beside the existing tag and venue feeds, item 03), with the
  same stable UIDs: an event in two areas has one UID in both feeds.
* The events page and calendar get an area filter (one, several, all; default all), kept in the URL
  so a filtered view can be bookmarked.
* The import/export file (item 05) carries a source's area.
* **Tests:** an area feed holds exactly that area's events; an unknown area is a 404; an event two
  areas share appears in both with one UID; the page filter narrows and combines areas; export then
  import keeps every area unchanged.
* **Depends on 30** (the location list and the per-event location).

**Built (2026-11-09).**
* **What an area is:** a search location's label (item 30). An event is in an area when it was
  found for that location (`event_locations`), or, having no such link, when its source's new
  `Source.area_id` names it. That gives a per-venue source its area (set by the admin, nothing is
  ever scraped for it) and a fallback for a regional row stored before item 30 that no search has
  linked yet; a link always wins over the source's area. The filter (`app/areas.py`) selects event
  rows with `EXISTS`, never a join, so an event in two chosen areas is one row with the UID it has
  in every other feed. A deleted location clears every source's area.
* **The URL is the slug** of the label (`app/areas.py`: lowercase ASCII, `-` between words, `area-<id>`
  if the label has no ASCII letter or digit), because a label may hold spaces, commas or a slash.
  Two labels cannot share a slug (the admin form and a rename refuse the second with the same
  fixed text as a duplicate label). `/feed/area/<slug>.ics`, or `/feed/area/<slug>+<slug>.ics` for
  the union; an unknown slug (or a label, or a capital) is a 404; a known area with no events is an
  empty calendar. The calendar is named `<site_name> — <label>[ + <label>]`; ETag and 304 as for
  the other feeds. `/feeds` lists each area with an upcoming event, after "All events".
* **The page filter:** `?area=<slug>` (repeat it for several) on `/events`, `/events/calendar`,
  `/partials/event-list` and `/api/events`. It is a plain GET form of checkboxes, so the choice is in the
  URL and can be bookmarked; the calendar's previous/next links and the list's live filters keep it. No
  `area` (or only unknown ones: a bookmark of a renamed or deleted area) shows every area. The form is
  absent while there are no locations. The heading names the chosen areas.
* **Admin and import/export:** the source form has an **Area** select (`area_id`; "No area" is the
  word `none`, because FastAPI reads an empty form value as absent; a form without the field leaves the
  area alone; an unknown id is a 400 with the fixed `not_found` text). `sources.yml` carries
  `area: <label>` per source; `area: null` clears it, an absent key leaves it unchanged, an unknown
  label or a non-string refuses the whole file, and the export writes the key only for a source that has
  one, so a deployment with no areas exports exactly what it did.
* **Schema:** `sources.area_id` (INTEGER, no foreign key), added by `db._migrate_schema` on start.

**Tests:** `tests/test_area_feeds.py` (45). **Failing first** (the new module on `origin/main`'s
code): it cannot import `app.areas` (1 collection error); the other 511 tests pass there. After: 556
pass. The existing feeds are byte-identical before and after areas are added to the same data
(`generate_ics` with a fixed `now` for the all, tag-style and venue selections, and the HTTP bodies of
`/feed/all.ics`, `/feed/events.ics`, a tag feed and a venue feed). **Mutants**, each failing tests:

| Mutant | Failing tests |
|---|---|
| the area feed ignores the area filter | 4 (an area feed holds exactly its events, several areas in one feed, the ETag follows the events, the unlinked fallback) |
| a shared event is emitted with a per-area UID | 2 (one UID in every feed; an area feed's UIDs are the all feed's) |
| an event with links also falls back to its source's area | 1 |
| the page filter ignores `area` | 3 (narrows, combines, unknown ignored) |

**Findings, not fixed here:**
* **The page's duplicate merge runs per view.** The area filter is applied before the page's
  cross-source duplicate merge (`_dedup_events`), so an area view merges duplicates among that area's
  events only; a duplicate listed by sources in two areas can show in each view.
* **A location-aware source's `area:` is only a fallback**: its events carry the locations they were
  found for, and a search that found nothing links nothing.

### 32 — One show under two venue names of one venue is one event — DONE

**Found 2026-11-10** by a deployment (counts only here; the measurement stays with it). A regional
`ticketmaster` batch returned 2 shows twice each: the same title at the **exact same start**, under
two venue records of ONE building, e.g. "Example Theater" and "Example Theatre-NY". Item 28 merges
two ids only when the dedup hash (title + day + **venue name**) matches, so another venue name is
another event and the feed shows the show twice. A deployment's own per-venue plugin had the same
case (one source, several venue ids, the building named differently: 16 shows) and fixed it in the
plugin; the built-in types still have it.

**Measured (2026-11-10, Discovery API by event id):** for both shows the two venue records differ
in id and name, share the **street address line and postal code**, and their coordinates are
~500 m apart. So coordinates are not the key (a tight distance misses this case, a loose one merges
neighbouring venues); the normalised address is.

**Spec (recommended):** within one batch, an event whose normalised title and **exact start** equal
an earlier event's, and whose venue has the same normalised street address line + postal code, is
the same event: it refreshes that row (the first venue name is kept), no new row. Normalise: case,
whitespace, punctuation, and the common street abbreviations (`St`/`Street`, `Ave`/`Avenue`,
`W`/`West`, ...). Needs the venue address on `EventData` (the Ticketmaster parser has it; other types
leave it empty, and an empty address never matches). Different start, title or address keeps the
current rules (items 18, 28). Across runs: the second row retires on the next successful run
(item 25), as in item 28.

**Tests first:** two venue names + same address + same start = 1 row; same address + another start =
2 (item 18); same title + start at two different addresses = 2; an empty address never merges; a
second run of the batch adds nothing and retires nothing.

**Built:** `EventData` gains `venue_street` and `venue_postal` (`venue_addr` stays the display
string, "street, city, state"; it has no postal code). The Ticketmaster parser fills them from the
venue's `address.line1` and `postalCode`; every other type leaves them empty. `app/dedup.py`:
`normalise_street` (case, punctuation, spacing, `St`/`Street`, `W`/`West` and the other common
abbreviations), `normalise_postal` (a ZIP+4 is cut to its ZIP) and `address_key` (street + postal,
`""` when either is missing, so an empty address never matches). `upsert_events` keeps, per batch,
the row of each (title, exact start, address): a later event with the same triple refreshes that
row and keeps its venue name, whatever its venue name or id. Different start, title, street or postal
code is another event (items 18, 28 unchanged). The rule is within one batch only; the stored
row has no address, so across runs the old row retires as in item 28.

**Order:** a later run may list the two venue records the other way round, and the stored row is
the first run's. `_processing_order` resolves the events of a same-(title, start, address) group
whose identity key already has a stored row first, so that run adds nothing either
(`test_a_second_run_in_the_other_order_adds_nothing`: red without it).

**Failing first** (`tests/test_same_address_one_event.py`, with the fields and helpers present but
not the rule): 2 failed (two names merged into one row; the second run of the batch), 13 passed
(the guards: another start, another address, another ZIP, another title, an empty street or ZIP
never merges, the second id alone retires the first, the normaliser, the parser). The
other-order test was added afterwards: 1 failed, then green with `_processing_order`. Suite: 643
passed.

**Measured** (read-only, a copy of a deployment's database; counts only): of its current upcoming
rows, 13 groups have the same normalised title, exact start and street address line (and the
same city and state, the stored stand-in for the postal code, which the table does not keep) under
more than one venue name; in every one, two or more rows came from ONE source (7 the regional
`ticketmaster` source, 6 per-venue Ticketmaster plugin sources). So 13 shown rows are the case
this rule removes. They are rows already stored: the rule changes what the next scrape writes, it
does not merge stored rows, so the 13 clear only as those shows' rows retire and are not
re-created; nothing was written to the deployment.

### 33 — Date-range filter on the events listing — DONE

**Found 2026-11-10** (owner: "need a filter by date range"). The events page, its live list and
`/api/events` showed only "the next N days" (`days`, 7 to 90 in the page's select); there was no
way to look at one weekend a month out, or at a fixed span.

**Spec (2026-11-10).** `/events`, `/partials/event-list` and `/api/events` take `from` and `to`
(`YYYY-MM-DD`, whole days in the configured zone `Config.tz`, **both inclusive**: `to` reaches
23:59:59.999999 of that day). A range replaces the `days` window:
* `from` alone: `days` whole days starting on `from` (`from=2030-06-10&days=1` is that one day;
  the page's select is the window length). Not open-ended: the select is always sent, so it keeps
  a meaning.
* `to` alone: now until the end of `to`.
* both: `from` until the end of `to`.
* an empty value is no value (the page's form sends `from=&to=` when the fields are blank).
* **Nothing before now is ever shown**, as without a range (the listing never showed past events):
  a `from` before today counts as today and the window starts at now, not at midnight.
* **Unusable:** a value that is not `YYYY-MM-DD` or not a real date (`bad_date`), `to` before
  `from` (`reversed`), `to` before today (`past`). The page and the live list show the default
  window with a notice naming the reason; the API answers 400 with
  `{"detail": "invalid date range: <reason>"}`. The text is fixed per reason code
  (`app/daterange.py` `REASONS`, the `app/netguard.py` pattern), never the exception or the input.
* No upper bound on the span: the rows stored bound it (the scrapers' look-ahead).

**Built.** `app/daterange.py` `window(days, from, to, now)` returns the `[start, end]` and raises
`DateRangeInvalid(code)`; the routes pass it to `shown_events(session, start, end)`, so retired rows
stay hidden (item 25). The Python parameters are `date_from` / `date_to` with
`Query(alias="from")` / `alias="to"`. The page's filter row gained **From** and **To**
`<input type="date">` fields (htmx refreshes the list on change, as for the other filters); their
values come back in the fields, and the area filter's hidden fields and "All areas" link carry them
(item 31's `keep`). An unusable range goes back blank, with the notice. **Behaviour change:** "now"
for the listing is now the configured zone's wall clock (`datetime.now(tz_of())`, naive), where it
was the process's local time; the two differ only when the container's `TZ` is not `Config.tz`.

**Tests:** `tests/test_date_range.py` (26). **Failing first** (the first 24 tests against
`origin/main`): 18 failed, 6 passed. The 6 passing are the guards that hold without a range: the
range excludes the day after and before, never shows the past, empty values are no range, `days`
alone is unchanged, a good range has no notice, a retired row stays hidden. The last 2 (the window
at a fixed `now`) were added after the mutant run below. After: 584 pass.

**Mutants** (each against the full suite, then reverted):

| Mutant | Failing tests |
|---|---|
| `to` not inclusive (end at 00:00 of `to`, not 23:59:59.999999) | 7 (the late-evening show on the `to` day, a two-day range, `from` alone, `to` alone, the page, the live list, range + area + category) |
| the alias dropped (parameters read as `date_from` / `date_to`) | 17 (every test that sends a range) |
| `from` alone open-ended (`days` ignored) | 1 |
| no clamp to now (a range starting today starts at midnight) | 0 in the HTTP tests (their past event lies on a previous day): **survived**, so the 2 fixed-`now` window tests were added; then 2 |
| a reversed range not refused | 3 |
| a loose date parse (no `YYYY-MM-DD` match: `20300610` accepted) | 1 |
| the API answers an unusable range with the default view, 200 | 5 |
| the page's notice not rendered | 2 |
| the area filter's `keep` drops `from` / `to` | 1 |
| the query ignores the window's end | 11 |

**Findings, not fixed here:**
* **The live filters do not update the URL.** The filter row refreshes the list with htmx
  (`/partials/event-list`) and leaves the page URL as loaded, so a reload or the area filter's
  "Show" keeps the filters the page was **loaded** with (true of `days`, `category` and `search`
  since before this item). A range is bookmarkable by URL (`/events?from=...&to=...`).
* The heading still says "N upcoming" for a range.

### 34 — A re-scraped event's categories reach its stored row — DONE

**Found 2026-11-10** by a deployment: the operator added a `hockey` category to two team-schedule
sources so their games would show under the events page's Hockey category; a re-scrape updated
all 40 rows (none new) and none of them gained it. `dedup._refresh` refreshed a seen row's title,
description, end, address, URL and image, never its categories, so a row kept its FIRST scrape's
categories forever: a source's new category, or a platform re-labelling an event's genre, never
reached the filter or the tag-less category list.

**Spec (owner, 2026-11-10):** a scrape that returns a seen row with categories updates them. The
row's OWN source replaces them with the scrape's; ANOTHER source merging into the row (same dedup
hash, item 15/28) adds its categories after the row's, removing none and repeating none (compared
without case). A scrape without categories changes nothing (the job tags an event with its
source's categories only when it has none, so that case is a source with none).

**Built:** `app/dedup.py` `_merged_categories(row, ev, source_id)`, called from `_refresh`, which
now takes the batch's `source_id` (all five call sites).

**Failing first** (`tests/test_refresh_categories.py` against `origin/main`): 3 failed, 2 passed.
Failures: a source's new category reaching an existing row, an event's own new categories
replacing the row's, another source's categories added on a merge. The 2 passing are the guards:
a scrape without categories keeps the row's; a merge never repeats a category.

**Mutants** (each against the full suite, then reverted):
* another source REPLACES instead of adding (`row.source_id == source_id` always true): 2 failed.
* the repeat check compares with case: 1 failed (`test_a_merge_does_not_repeat_a_category`).

### 35 — Docs-only PRs skip CI's heavy steps; a duplicate-roadmap-number check — DONE

**Why** (the owner's backlog, I295, 2026-11-21): a PR that changes only prose Markdown (a roadmap
entry, a measurement write-up) ran the whole workflow, twice: the `pull_request` run and a `push`
run of the PR's branch (`push: branches: ["**"]`), each with the install, lint, suite, CodeQL and
image build. Docs PRs keep landing on their own and right away (the roadmap is the only number
registry, so an item filed on an unmerged branch is invisible to the next session); CI makes them
cheap instead. And nothing checked that two roadmap items do not share a number.

**Spec.**
* A `changes` job ("Docs-only detector") runs on `pull_request` only and sets `docs_only=true`
  only when every file in the PR's diff ends in `.md` and none is a `.md` that code, a test or
  the build reads (`tools/ci_docs_only.py`). Fail open: an empty diff, a failed diff or a skipped
  detector means the full run.
* The four required jobs (Lint & Security, Tests (Python 3.12), CodeQL, Docker Build & Scan) keep
  their names, run on every PR and report; each is `if: always()` and only its heavy steps carry
  `if: needs.changes.outputs.docs_only != 'true'`. No `paths-ignore`, no `[skip ci]`.
* Still run in the docs lane: the gitleaks secret scan, the roadmap number check, and the tests
  that read Markdown (`tests/test_ci_tools.py`, with the runner's `python3`).
* A push to `main` (and the weekly schedule) runs in full. Push runs are for `main` only; a PR's
  branch is checked by its `pull_request` run, which is what the ruleset's required checks read.
* `tools/check_roadmap_numbers.py` fails when two item headings (`### 07 — …`) or two rows of the
  Items table carry the same number. `07` and `7` are the same item; `288d` and `129-Q1` are
  distinct from `288` and `129`. It runs in both lanes. `main` had no duplicates when this item
  measured it (34 headings, 34 rows), so its allowlist is empty.

**Markdown that code reads** (grep of `app/`, `tests/`, `scripts/`, `.github/`, the Dockerfile,
`pyproject.toml` and `.gitleaks.toml` for `.md`, README, ROADMAP and `glob(`):
`app/geodata/SOURCE.md` (read by `tests/test_search_locations.py`, and copied into the image with
`app/`). Every `.md` under `app/`, `tests/`, `scripts/`, `tools/` and `.github/` counts as code.
`docs/ROADMAP.md` is read by the number check and its test, both of which run in the docs lane.
`CLAUDE.md` is named in `.gitleaks.toml`'s allowlist; gitleaks runs in both lanes.

**Failing first:** `tests/test_ci_tools.py` against `origin/main` (no `tools/`): the module fails
to import (`FileNotFoundError: tools/check_roadmap_numbers.py`), so every test errors.

**Mutants** (each against `python3 -m unittest tests/test_ci_tools.py`, then reverted; all red):
* duplicates never reported: 4 failed. Sub-letter dropped from the key: 2. Table rows counted
  outside `## Items`: 2, one of them the real roadmap (its measurement tables reuse numbers). A
  file with no item passes: 1. A leading zero kept (`01` ≠ `1`): 1.
* detector: an empty diff is docs-only: 2. `CODE_DIRS` ignored: 5 subtests. The `.md` suffix rule
  ignored: 3 tests. Renames followed (`--no-renames` dropped, a `.py` renamed to `.md`): 1. A
  two-dot diff (a `main` commit the branch lacks counted): 1.

**DONE 2026-11-21: PR #57** (the change; it ran the full lane, `docs_only=false`) and **PR #58** (this
docs-only PR, which proves the docs lane).
* **Required checks unchanged.** `main`'s ruleset (`gh api repos/<owner>/happenhere/rules/branches/main`)
  required `Lint & Security`, `Tests (Python 3.12)`, `CodeQL` and `Docker Build & Scan` before #57,
  and the same four after it. The JSON was identical before and after.
* **#57 ran only its `pull_request` run**, with no second `push` run of the branch, and came up
  mergeable on it. The `push` run on `main` after the merge skipped the detector and ran in full:
  every job green, and Publish to GHCR ran as before.
* **The docs lane, measured on #58** (its first push, run 44937258511, GitHub-hosted runners): all
  five jobs `success`, Publish skipped as on every PR. **31 s** from created to completed. Detector
  4 s; Lint & Security 12 s (checkout, roadmap numbers, gitleaks; 8 steps skipped, among them
  setup-python, the installs, ruff, black, hadolint, bandit and pip-audit); Tests 5 s (the 22
  Markdown-reading tests by `unittest`; setup-python, install and pytest skipped); CodeQL 4 s and
  Docker Build & Scan 7 s (every step skipped).
* **Before, on #53** (the last docs-only PR before #57, `docs/ROADMAP.md` only): its
  `pull_request` run 42874689819 took **122 s** (Lint 40 s, Tests 60 s, CodeQL 69 s, Docker 54 s),
  and the `push` run of its branch on the same SHA (42874680107) took **179 s** more in parallel
  (CodeQL 175 s). That is about 556 job-seconds, against 32 now. One run of each, so these are
  anecdotes of the size of the saving, not a distribution.

### 36 — CI red on every PR — DONE

**Found 2026-12-07** while building item 32: `main`'s scheduled run of that day failed in Tests
before collecting anything, and a fresh install fails the same way.

* **`opentelemetry-api` 1.46:** FastAPI 0.162 requires `opentelemetry-api>=1.44.0`, unpinned, so a
  fresh install gets 1.46.1, whose `opentelemetry._logs` warns `DeprecationWarning` on import.
  pytest imports `fastapi.exceptions` while it parses `filterwarnings` (item 07's
  `error::fastapi.exceptions.FastAPIDeprecationWarning`), after `error::DeprecationWarning` is in
  force, so the run died with "ERROR: while parsing the following warning configuration". Fix
  (`pyproject.toml`): a message-scoped `ignore` first in the list, and the two class entries
  before `error::DeprecationWarning`, so the broad error is not yet in force while fastapi is
  imported. No dependency is pinned or added; remove the ignore when FastAPI stops importing the
  module.
* **`tests/test_truncation_cut.py`** sorted `"%d %H:%M"` strings, which orders a show on the 2nd
  after one on the 27th: it fails whenever the run's +26 days crosses a month end (it did, on
  2026-12-07). It sorts the datetimes now.
* **Docker Build & Scan** failed Trivy on two HIGH openssl CVEs that Debian had fixed, although the
  Dockerfile runs `apt-get upgrade`: the build log shows that layer `CACHED`. CI's `type=gha`
  layer cache keys a `RUN` on its text, so the layer was never rebuilt. The Dockerfile has an
  `ARG APT_REFRESH` that the apt `RUN` names, and both build steps (check and publish) pass the UTC
  date, so the layer is rebuilt once a day and a security update reaches CI and the published
  image within a day.

Both reproduce on `main` as it was (same install, no item 32 change).

### 37 — Pin CI's tools and the image; a scheduled "bump pins" PR — DONE

**Why** (operator, 2026-12-02, `~/docker` I320): a tool release can turn `main` red, or change what a
build produces, with nothing in the tree changed (item 36 was that, twice). Every dependency, tool,
action and image CI and the image build use is now a fixed value, and one dated PR moves them together.

**What is pinned, and how**

* **Python.** `pyproject.toml` holds the runtime dependencies (exact pins, moved from
  `requirements.txt`, which is gone) and two dependency groups: `dev` (pytest, the default group:
  the test job) and `lint` (ruff, black, bandit, pip-audit: the lint job). `uv.lock` holds the whole
  resolved set with file hashes. CI and the Dockerfile install with `uv sync --frozen`; the image
  takes `--no-dev` into the base image's own interpreter (`UV_PROJECT_ENVIRONMENT=/usr/local`).
  `[tool.uv] package = false`: the app runs from `app/`, it is never built or installed.
* **uv** by version, its versioned installer checked against a pinned sha256 (`scripts/install_uv.sh`,
  used by every workflow and the Dockerfile; the installer carries the sha256 of the tarball it
  downloads, so one hash pins the binary).
* **gitleaks and Trivy** by release, each tarball checked against its sha256 before it is unpacked.
  They replace `gitleaks-action` and `trivy-action`, which download their binary unchecked, and
  at a version the action chose (8.24.3 and v0.70.0 on the last unpinned run, which is what is
  pinned). The secret scan now reads the whole history (`gitleaks git`), not the PR's commit range:
  0 findings in the 94 commits of `main` at the time. Trivy runs the same options the action passed
  (`CRITICAL,HIGH`, `--ignore-unfixed`, `--pkg-types os,library`, exit 1).
* **Actions** by full commit with the tag as a comment (9 actions across the three workflows), the
  runner label `ubuntu-26.04` (it was `ubuntu-latest`, which resolved to 26.04), the python base
  image by digest (the tag is the comment above `FROM`), the BuildKit builder
  `setup-buildx-action` pulls (`moby/buildkit:buildx-stable-1`, BuildKit v0.35.1 on the last run)
  by digest, in both buildx steps.
* **Not pinned, on purpose:** Trivy's vulnerability DB and the Debian packages of the image's
  `apt-get upgrade` layer (both must follow upstream fixes: item 36), and the 3.12.x patch release
  `setup-python` resolves (3.12.16 on the last run).
* **Dependabot is removed** (`.github/dependabot.yml`): it would move the same pins from a second
  direction, and a PR against `requirements.txt` can no longer apply. Its open PRs are stale.

**Before and after** (the last unpinned green run, the `push` run of `main` at `3d1b957`, run
47961892217, against the first pinned tree). The lock was resolved with `--exclude-newer` at that
run's time, then re-locked without it (no version moved), so the first pinned run equals the last
unpinned one:

| What | Last unpinned run | Pinned |
|---|---|---|
| ruff / black / bandit / pip-audit / pytest | 0.17.6 / 26.12.0 / 1.9.4 / 2.10.1 / 9.2.0 | identical |
| runtime and test packages (the three installs' 52, 57 and 80 packages, 86 locked) | as installed that day | **0 differences** (checked package by package) |
| the image's 52 packages | as installed that day | identical (a local build of the pinned Dockerfile; the one extra is the base image's `pip`) |
| gitleaks / Trivy | 8.24.3 / v0.70.0 (the actions' defaults) | 8.24.3 / 0.70.0 |
| python base image | `3.12-slim` at `sha256:5b5fe805…` | the same digest |
| BuildKit | `buildx-stable-1` = v0.35.1 | its digest (`sha256:baf6138e…`) |
| runner / uv | `ubuntu-latest` = 26.04 / none (pip) | `ubuntu-26.04` / 0.13.13 |

In the lock but in none of the three installs: `pip` (a dependency of `pip-api`; the runner's own was
there before) and `colorama` (a Windows-only marker of pytest, never installed on Linux).

**The bump job** (`.github/workflows/bump-pins.yml`, `scripts/bump_pins.py`, whose docstring is the
spec): daily 07:41 UTC. An open `bump/pins-*` PR is settled first (merged, pinned to its head SHA,
when every check run on that SHA is `success`, `skipped` or `neutral` and the four required ones are
present; a red one is left for the operator, and no second one opens beside it). Otherwise it
bumps on the 1st of the month (UTC), on a manual dispatch, or when `pip-audit` finds a known
vulnerability in the locked runtime set (it runs that audit daily). A bump re-resolves uv,
gitleaks, Trivy, every action (newest release **within the major it follows**), the base and
builder digests, and runs `uv lock --upgrade` with the new uv. **Hand bumps:** a new action major,
a new python minor, the runner label. **Never auto-moved:** the runtime dependencies in
`pyproject.toml` are exact pins, so `uv lock --upgrade` moves only their transitive set and the
tools; a vulnerability in one of those exact pins (or a framework bump) is a hand item with a render
test run, as before, and it shows as a red `pip-audit` step on every PR rather than as a bump. Nothing
here is measured, so nothing is excluded from bumping.

* **Proof, logic:** `tests/test_bump_pins.py` (hermetic: fake resolvers, GitHub and `uv`) and
  `tests/test_ci_pins.py` (the real files). Eight mutants of the pins (an action back to a tag, a
  floating runner, `uv sync` without `--frozen`, an unpinned builder, a dropped sha256 check, an
  unpinned base, and two copies of the uv pin that disagree) each turn them red.
* **Proof, end to end,** on a throwaway extract of this tree with no token, as a
  `workflow_dispatch` with `dry_run` runs it: it found the bump due, installed the new uv, rewrote the
  pins (gitleaks 8.24.3 → 8.30.1, Trivy 0.70.0 → 0.77.0 with each release's own sha256; the
  resolver's gitleaks sha256 equals the one van1sh pinned independently), ran `uv lock --upgrade`
  (against a lock seeded as of 2026-12-04 it moved black, cryptography, filelock, idna and
  opentelemetry-api to today's), printed the diff and stopped: nothing committed, pushed or opened.
  The first real bump moves gitleaks and Trivy as above and may go red; that is what it is for.

**Operator step (done 2026-12-08):** add the repository Actions secret **`PIN_BUMP_TOKEN`**, a fine-grained
personal access token on this repository with Contents, Pull requests and Workflows read/write and
Checks read. The job's own `GITHUB_TOKEN` cannot start CI on the PR it opens or edit workflow files,
so without the secret a due bump prints its plan and the daily run is red. The `main` ruleset has no
bypass list and requires the four checks; the token's user must be allowed to merge once they are green.

### 38 — Retire `release.yml` for a hand-made release recipe — DONE (not retired)

**Decided (operator, 2026-12-24, interactive): (a), keep item 08's `release.yml`.** This supersedes the
2026-12-23 answer below, which was asked about another repository's defect. Closed with no code change:
a release is item 08's flow. The rest of this section is the record of how the question arose.

**Filed 2026-12-24** from a note elsewhere that this repository's `release.yml` commits the `VERSION`
bump and pushes it straight to `main`, which the ruleset (no bypass actors) refuses.

**Decided (operator, 2026-12-23, interactive):** "Use the PR recipe": retire `release.yml`, document
the version-bump PR and then the release. No bypass, no new secret. The question was asked about
another repository with that defect, with this one named as having the same problem.

**Nothing was built: the defect is not here any more** (checked 2026-12-24 on `7751c74`).

* The described workflow existed until item 08 replaced it (PR #62, merged 2026-12-08): it ran
  `git push origin main` with `GH_PAT`. The note was not updated after that merge.
* Today `release.yml` never pushes to `main`. Its two halves push a `release/vX.Y.Z` branch and a `v*`
  tag. The ruleset covers the default branch only (`~DEFAULT_BRANCH`, no bypass actors) and there is no
  tag ruleset, so neither push is refused by it. `tests/test_release.py` holds that there is no push to `main`.
* So it already is a version-bump PR and then the release, with no bypass. It is what the owner chose for
  item 08 on 2026-12-06, option (c). Its secret, `PIN_BUMP_TOKEN`, is shared with `bump-pins.yml` and set.
* **The image build on a release:** `ci.yml` triggers on `push` of tags `v*`, and its `publish` job runs for
  `refs/tags/v*` after the Docker build job. It has no `release` trigger, so the tag is what fires it. The
  tag has to be pushed by a user's token, not the job's `GITHUB_TOKEN`. This is read from the triggers:
  no tag has ever been pushed.
* **Not determined:** whether `PIN_BUMP_TOKEN` carries the write scopes. Only a real release or a real pin
  bump exercises them. If it does not, opening the PR fails and nothing reaches `main`.

**Question for the owner (answered 2026-12-24: (a)):** the 2026-12-23 answer says to retire
`release.yml`; the 2026-12-06 answer built the present one, and the later question did not mention it.

* **(a) Recommended: keep it** and close this item. It meets the intent of both answers, and it is tested.
* **(b) Retire it anyway**, for one recipe across repositories: delete `release.yml`, `scripts/release.py`
  and `tests/test_release.py`, drop the workflow from the expected files in
  `tests/test_ci_pins.py`, and document the hand recipe: a `VERSION`-only PR, a merge pinned to its green head,
  then `gh release create vX.Y.Z --target <merge sha> --title vX.Y.Z --generate-notes`. That command creates
  the tag as the user who runs it, which is the push `ci.yml` publishes on.

Do not run the hand recipe beside item 08's flow: merging a `VERSION` change to `main` already starts
the `tag` job.
