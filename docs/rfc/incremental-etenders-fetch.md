# Fresh data run: fetch eTenders OCDS releases newer than the pinned file

**Status:** DRAFT. Draft pull request for review. Not merged. Merge needs two plain passing results on the same head and the explicit authorisation. Publish is a separate change.
**Environment:** DEV. The fetch reads one free public API and writes only to the git-ignored `data/local/` tree. Nothing is published. `GrokForum/tenderwatch-site` is not touched.
**Pre-change SHA (rollback base):** `6772971393b60d9665eb5b278e703f41db3189c3` (`origin/main`).
**Date:** 9 Dec 2026 (Africa/Johannesburg)
**Decision:** authorisation of 9 Dec 2026, 18:06 (Africa/Johannesburg), received through an intermediary: the live site is stamped 19 Oct 2026; do a fresh data run and open a draft pull request. No merge, no publish.
**Independent checks:** the first assessor and the second assessor.

Rollback is git: leave the branch unmerged, or revert its merge. No force push, no rebase once pushed.

## Goal

`scripts/nightly.py` re-ran the classification from pinned local inputs only (the Open Contracting Partnership (OCP) file, last retrieved 20 Sep 2026). It never fetched. This change adds the minimal fetch that data-source expansion (source register, SR-OCDS-API) describes: the official National Treasury eTenders OCDS API, for releases newer than the pin, so a weekly run can see new notices.

## What changes

* `tw/ocds_delta.py` (new): the fetch and staging.
* `config/fetch.json` (new): API URL, user agent, window start (the pin date), pause, caps.
* `tw/nightly.py`: one new step, `fetch`, after preflight and before `refresh`. It runs only when `config/nightly.json` has `"fetch_enabled": true`. The fetch date is **not** wired into the site's retrieval stamp (`etenders_retrieved`); the build is called exactly as before. A fetch gap is recorded as AMBER in the night record; a robots refusal, a crash, an HTTP 4xx or zero pages read is FAIL (the independent checks' proposal, not yet decided).
* `config/nightly.json`: adds `fetch_enabled: false`. The fetch stays opt-in and turning it on needs the explicit authorisation. `publish_enabled` and `push_log` stay false.
* `tests/test_ocds_delta.py` (new): network calls mocked.
* This RFC. `STATUS.md` is not edited.

## Source, terms and politeness

* Source: `https://ocds-api.etenders.gov.za/api/OCDSReleases` (swagger at `/swagger/v1/swagger.json`). Free, no login, no key. No CIPC access, nothing paywalled.
* Terms: the publisher's "Learn more" page licenses use for any purpose and re-publication provided a link to the original source stays intact; the OCDS licence is PDDL. The site already attributes and links the source.
* robots: `robots.txt` is read first on every run. The host returns HTTP 404 (no robots file; checked 9 Dec 2026), which means no restriction (RFC 9309). A 5xx or network failure fails closed after one retry; a disallow stops the fetch before any API request. Tests cover each case.
* Politeness: one request at a time, a 1.5 s pause before each request, a user agent that names the project, TLS verification never off, only the configured https host is requested, a cap of 3,000 requests and 1,500 s per run, and a stop after 150 consecutive unreadable notices.
* Unreadable pages: the API answers HTTP 500 for some pages (known instability, `docs/SOURCE_REGISTER.md`). A 5xx or a network error is retried with back-off (2 retries) before the page is split (100, 50, 25, 5, 1 notices) so one bad notice costs one notice. A notice that still fails is skipped and counted. The socket timeout is shortened to the time left in the run, so a slow answer cannot run past the run-time cap. There is no unbounded retry loop.
* Redirects: a redirect is followed only to the same host over https; a redirect to another host is refused. The configured API and robots URLs must be https, on the same host, and carry no user information.
* A short or empty 200 page that still carries `links.next` stops the run and marks the window incomplete (AMBER). The simpler, safer option was chosen over re-fetching by offset: paging by page number after a short page could skip the notices between the two pages, and stopping loses nothing and is reported. A full page that has no `links.next` is also not trusted as the end: only a short page with no next link ends the window. When the window ends on a full page with no `links.next`, the next page is probed once. An empty probe page with no `links.next` means the window is complete. A non-empty probe page, an empty probe page that still carries `links.next`, or a failed probe (for example HTTP 500, or no time left) means the window is incomplete (AMBER).
* `last_complete_to` advances only when this run's pages were swapped in and the run is complete.
* If less than 1 s of the run-time cap is left, the run stops before making another request.
* A re-run writes to a temporary directory and replaces the staged window only if it read at least as many releases as are already staged there, so a failed re-run keeps the earlier good pages.
* A window with skipped notices is not complete: it is recorded as `complete_with_skips`, `last_complete_to` does not advance, and the stamp never moves.
* Window: first run from the pin date (20 Sep 2026) to today. Later runs start 7 days before the last complete fetch, so a weekly run is small. State is `last_complete_to`, advanced only by a complete window.
* POPIA: personal-information keys (contact points, addresses and similar) are stripped from every page before it is written; the manifest keeps the SHA-256 of the bytes received. Award rows go through the same `redact_id_like`, `assert_clean` and `apply_classification` steps as additional buyers. Privacy contact: `privacy@grokforum.site`.

## What stays

* `publish_enabled` and `push_log` stay false. The routine still runs without `--publish`.
* The published site, its stamp (19 Oct 2026) and `changes/` on the site repository are not touched. The staged fetch rows are not added to the register: adding them is a later site change (see Q-011-1) and needs its own explicit authorisation on an exact head.
* Existing decided rules stay: two-detail match; fact labels, including Reported, Unconfirmed; no registration year without a Confirmed source. The feed carries no CIPC number, so no young-company indicator is derived from it.

## Result of the first run (9 Dec 2026, counts only)

| Item | Count |
|---|---|
| Requested window | 20 Sep to 9 Dec 2026 |
| Window actually read | 17 Nov to 9 Dec 2026 (stopped at the 1,500 s cap) |
| Window not read | 20 Sep to 16 Nov 2026: **Unknown** |
| Requests made (including robots.txt) | 450 |
| Page splits | 106 |
| Notices read (all new versus the pin) | 2,292 |
| Notices unreadable (HTTP 500, skipped) | 108 |
| Notices with an award | 0 |
| Award-supplier rows classified | 0 |
| New award date range | none (no award in the notices read) |
| Young-company indicators, before / after | 0 / 0 (before: 291 City of Cape Town rows, all `unknown`; after: unchanged, 291 rows) |
| Counts source | a local run on 9 Dec 2026; the staged pages and records are in the git-ignored `data/local/` tree, so these counts cannot be reproduced from committed files |
| Pipeline (`nightly.py --manual`, no `--publish`) | refresh PASS, build PASS, gate PASS, tracked files clean, publish dry-run, live check PASS; night FAIL under the old rule because the fetch window is incomplete; under the independent checks' proposed rule the night is AMBER |
| Built site content hash | identical to the build before this change |

Findings:

* The API did serve notices up to 9 Dec 2026, so it is not down. Earlier the same day it answered HTTP 500 for many pages and single notices, and it did so repeatedly for the same request (deterministic, not a rate limit). The skip rate was 108 of 2,400 (4.5%).
* Every notice read is at the tender stage (no award, no contract). The pinned file shows the same pattern: of the releases dated Sep 2026, 3 of 979 carry an award, against 255 of 653 in Oct 2025. Awards appear to be attached months after the tender, so a date window on the release date may not surface a new award at all. This is **Reported, Unconfirmed**; the fetch cannot test it while the API serves 500 for many pages. A later change may need a look-back (for example per-notice checks of older tenders), which is a larger fetch and needs its own RFC.
* The full window is about 8,500 notices. At the polite rate it does not fit in one run while the API is unstable. The state only advances on a complete window, so the older part (20 Sep to 16 Nov 2026) stays **Unknown** until a resumable cursor is added as a follow-up.

## Open questions for the owner

Independent checks' proposal, not yet decided (not yet decided):

1. An incomplete fetch (time cap or HTTP 500) is recorded as **AMBER** in the night record, with the gap date (`gap_unknown_before`, labelled "earliest notice read": it is the earliest release date among the notices read, not a date from the unread part of the window, which cannot be computed reliably). A robots refusal, a crash or a dead source is **FAIL**. (Implemented in the night record as described under "What changes".)
2. The stamp moves only when newer award data reaches the built register. The fetch date is not wired into the stamp.

Until decided, nothing is published and the stamp stays at 19 Oct 2026.

## Conditions before `fetch_enabled` can be set true

`fetch_enabled` stays false. It can be set true only when all of these are met, in a reviewed change with the explicit authorisation on the exact head:

1. No silent notice loss on short pages: a short or empty page with `links.next` is either re-fetched by offset or reported as a gap, and a test shows the distinct notices staged equal the notices served.
2. A resume cursor, so the older part of a window that one run could not finish is read on a later run.
3. A recorded decision on the exit code for an AMBER night (today AMBER exits 1, pinned by a test).

## Success

* `pytest -q` passes in the work tree and in a clean export; the new tests cover robots (404, allow, disallow, 5xx, network error), paging, splitting, skip counting, caps, a dead source, staging without contact details, row classification, window state, and the nightly wiring (including that `publish_enabled` and `push_log` stay false).
* `public-content scanner --base origin/main` is clean or each finding is explained.
* No committed file contains a supplier name, an identity number, a personal address, a box path, an agent name or `data/local` content.

## Seen, not touched

* The pinned file's own stamp and `config/chg-tw-001-dev.json` are unchanged.
* The two blank FAIL night records written by a first manual run on a dirty tree sit in the local, unpushed log only.
* `docs/SOURCE_REGISTER.md` still says "Available, not wired" for SR-OCDS-API; updating it is a docs change.
