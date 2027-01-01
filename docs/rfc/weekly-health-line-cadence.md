# Weekly health-line cadence (Friday, 8-day amber)

**Status:** DRAFT (branch weekly health-line cadence branch; merge and deploy gated)
**Environment:** DEV. Merge and deploy stay gated.
**Pre-change SHA:** `fab124cf32bae6caf44c827e0c534c9bf4cd5a7d`.
**Date:** 6 Dec 2026 (Africa/Johannesburg)
**Decision:** TenderWatch gets a weekly update, Friday ~14:00 SAST (12:00 UTC). The health line stays green unless a weekly update is missed, with one day of grace, so it goes amber after 8 days.

Rollback is git: leave this branch unmerged, or revert, or check out `fab124cf32bae6caf44c827e0c534c9bf4cd5a7d`.

## Goal

Set the health-line cadence to weekly with a 24-hour grace (amber after 8 days). Use the explicit authorisation'd noreply identity on publish commits.

## What changes

- `tw/health_line.py`: cadence `weekly`, grace 24 hours, visitor text "Expected every Friday."
- `tw/health-line.js`: weekly deadline is the stamp plus 7 days plus grace.
- `tw/nightly.py`: publisher email `319833888+GrokForum@users.noreply.github.com`.
- Tests, this RFC, `STATUS.md`.

This RFC does not change `.github/workflows/ci.yml`. That workflow only runs tests and the synthetic-fixture gate; it cannot see the DEV inputs and does not refresh the eTenders stamp or publish the site.

## What stays

Indexing off. No deploy in this PR. The current retrieval stamp (19 October 2026) is not moved. `publish_enabled` stays false.

## Success

- Built pages carry `data-cadence="weekly"` and `data-grace-hours="24"`.
- Tests show the line is still green 8 days after the stamp minus one second, and amber at 8 days.
- `pytest -q` passes.

## Sign-off

Merge and deploy each need an explicit authorisation on a reviewed head.
