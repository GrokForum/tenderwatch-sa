# Site-wide data-refresh health line

**Status:** DRAFT (branch data-refresh health line branch; merge and deploy gated)
**Environment:** DEV — public repository, branch data-refresh health line branch, cut from `origin/main` at `9bbd8a05453beeed7b3250fda5b26c24bf18d228`. Does not point at a production host, database, mailbox or DNS. Merging and any later publish stay gated until an explicit authorisation on a reviewed head.
**Pre-change SHA:** `9bbd8a05453beeed7b3250fda5b26c24bf18d228`.
**Date:** 5 Dec 2026 (Africa/Johannesburg)
**Owner ask:** a visible "last updated" health line so readers can see when the site's data last refreshed, and so stale data is obvious when the expected cadence is missed. The time must come from the build or the data, not the deploy clock, in SAST. Indexing stays off. No new trackers.

Rollback is git: leave this branch unmerged, or revert the merge, or check out `9bbd8a05453beeed7b3250fda5b26c24bf18d228`. The live site is unchanged until a named deploy authorisation.

## Goal

Add one site-wide health line, on every generated HTML page, that shows the register's real data-refresh time and turns amber when that time is past the expected nightly cadence. A publish must leave the site repository's `changes/` folder in place.

## Cadence checked

Nightly build and publishing records an intended nightly run; `publish_enabled` is still false and the routine is not set up yet. The expected cadence for this line is nevertheless nightly, so a missed (or never-started) refresh is obvious. The stamp is the eTenders retrieval date already stored on the register (`etenders_retrieved`, currently `2026-10-19`). The source records a date only, so the clock is midnight SAST on that date. The line is stale 24 hours plus six hours' grace after that stamp. A later chrome rebuild or site-repository commit must not move it.

## Exact files

- `tw/health_line.py` and `tw/health-line.js`.
- `tw/site.py` — health line under the DRAFT banner; `script-src 'self'`; inline amber styles; `health-line.js` is a managed file; manifest fields `data_refreshed_sast` and `data_cadence`; privacy page describes the script.
- `tw/nightly.py` — `SITE_KEEP` now also names licence files and `changes`. Publish copies only `MANAGED_FILES`, snapshots `SITE_KEEP` before the copy, and refuses the publish if a keep path was removed or rewritten.
- Tests, this RFC, `STATUS.md`.

## What stays

- No merge, no deploy, no Pages, no change to CNAME or robots. Indexing stays off. `publish_enabled` stays false.
- No new tracker. GoatCounter remains the existing home-page pixel and badge only.
- Register rows and masks are unchanged.

## Deploy and `changes/`

Publish copies managed files only; it must not delete `changes/` (or CNAME, README, licence files, `.git`). This change adds a test that a pre-existing `changes/` file survives a publish. `--delete` is not used on the site tree.

## Success

- Every built HTML page shows "Data last refreshed 19 October 2026, 00:00 SAST" when `etenders_retrieved` is `2026-10-19`.
- A missing or malformed retrieval date fails the build.
- `pytest -q` passes in a clean environment, including the publish test that `changes/` survives.
- Indexing remains off.

## Rollback

Git. Leave the branch unmerged, or revert the merge, or check out `9bbd8a05453beeed7b3250fda5b26c24bf18d228`.

## Seen, not touched

- The nightly routine is still not set up; `publish_enabled` stays false.
- STATUS still describes open-licence change as merge-gated after it merged; left as found.

## Sign-off

Merge to `main`, and any later publish, each require an explicit authorisation on a reviewed head. This RFC does not itself grant either.

## Follow-up (6 Dec 2026)

project rule: leave the health-line script for now if use stays limited. Visitor-facing wording is: one self-hosted script that only shows how fresh the page is; it makes no network calls and sets no cookies or storage; the date shows without it. Tests fail if a second JS file is added (except CrimeWatch's existing map and daily-sweep scripts), if the script makes network calls or sets cookies or storage, or if the stamped date is not visible as plain text with JS off. A later RFC will describe a server-side heartbeat that can retire the script.


## Follow-up (6 Dec 2026, wording typo)

The privacy sentence had a double period after "without it". It now uses a single period. Tests fail if the typo returns.

## Follow-up (6 Dec 2026, script pin)

Tests now pin the sha256 of `health-line.js` (`13b0de885e0c6d225c07789da19987e960b9334fb62203344ffebf167d85c7e4`) so any change to the script fails the tests.
Publish `SITE_KEEP` now includes `_config.yml`, so a later publish must not remove the site repo's Jekyll config that excludes `tests/`.
