# Shared watch-site footer style continuity

- **Environment**: DEV (branch `style/footer-licence-lines`, draft pull request; merge gated)
- **Rollback SHA**: `ce04fed11addca50e154ad092e469ce8a5d0e125`

## Goal
Align the TenderWatch SA footer with the shared Watch network style spec (reference pattern: LawWatch SA): add `Software: AGPL-3.0. Data and text: CC BY-SA 4.0.` and align the E&OE methodology link wording (`Our methodology is published on the Method page.`).

## Exact files changed
- `tw/site.py`: add the licence line and standard E&OE wording in the page footer.
- `tests/test_site_build.py`: assert the licence line and E&OE wording appear on built pages.
- `docs/rfc/shared-footer-and-licence-wording.md`: this RFC record.

## What stays
- All datasets, pages, `noindex, nofollow`, DRAFT banner, `robots.txt` (`Disallow: /`), and privacy contact remain unchanged.

## Rollback
Git revert of the merge commit on `main` restores `ce04fed11addca50e154ad092e469ce8a5d0e125`.
