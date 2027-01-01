# Local POPIA holds: mask three Confirmed firms whose names are personal names

| Field | Value |
|---|---|
| Change | Local privacy holds |
| Type | Build change (site build input, checks, tests) in this repository, plus the regenerated static files on the public site repository. |
| Environment | DEV: local build into `data/local/site-build/` (git-ignored). TEST: tests and the public-file scans. PROD: GitHub Pages from `main` of `GrokForum/tenderwatch-site`. |
| Branches | Private repo (historical: the repo has since been made public): local privacy holds branch from `origin/main` at `df7c55d2` (PR #10), then brought forward by a merge of `main` at `5c7c09c2` (PR #11); no rebase, no force push. Public site repo: local privacy holds branch from `origin/main` at `33b794117075caa383a58a136b4d2cae99c1e92d` (after the owner-approved history rewrite). |
| Rollback reference | Revert the merge (see §5). Pre-change states for reference: private repo (historical: the repo has since been made public) `5c7c09c2` (`main` after PR #11), public site repo `33b794117075caa383a58a136b4d2cae99c1e92d`. |
| Author | the author |
| Independent checks | the project lead and the second assessor |
| Basis | Decision of 19 Nov 2026, received through an intermediary: the public site can publish only after the three Confirmed firms whose names are personal names are masked the same way as the other masked rows. Decision of 19 Nov 2026, 13:31 SAST, on the second assessor's review point: the holds file is fixed before this change merges. |
| Status | Site files published with explicit authorisation (site `main` at `14270cf5`, 19 Nov 2026). The data-repo change (private-repo; historical: the repo has since been made public) was squash-merged to `main` as [PR #12](https://github.com/GrokForum/tenderwatch-sa/pull/12) at `4f9dab45214c9621e46c5247b3725e6f4deb0647` (19 Nov 2026). |

## 1. Goal

Mask three Confirmed award rows whose supplier names are personal names, using the existing "held" group (registration-number matching §13.2), so that every build applies the decision, the nightly's clone included, without putting the decision in git.

## 2. Why the holds file is local (second assessor's review point, recorded decision)

The first revision kept the holds in a tracked `config/popia_holds.json`, keyed by `ocid` and `award_id`. The second assessor noted that once the repository is open-sourced, a public record id next to the hold basis would let anyone look the names up in the public eTenders data. Of the two fixes offered, this revision takes the simpler one: **the holds file is git-ignored and never committed** (option b). An HMAC key with an uncommitted salt (option a) would still need a local secret on every checkout, so it adds a secret without removing the local file; option b has no key to manage or leak.

The first revision's commit (`902dac4f`) is in this branch's history. The pull request is squash-merged so `main` never carries the file, and the branch is deleted after the merge. **Deleting the branch is not enough:** GitHub keeps `refs/pull/12/head` and `refs/pull/12/merge`, which still reach `902dac4f`, and repository users cannot delete them. Open-sourcing therefore needs either **a fresh repository created from a clean tree of `main`** (no history carried over), or a full history scrub with GitHub Support removing the pull-request refs. This is recorded as a precondition of the open-source decision, which stays the owner's.

**Second detail (second assessor's review point, revision 3).** A hold on the wrong record would mask one firm and leave the intended one shown while every scan still passed, because the scans only look for names that are held. The project lead suggested cross-checking against the `popia_hold` flags in the local `confirmed_suppliers.csv`. That file is not independent: the nightly refresh re-runs the supplier legal-form classification classification, which rewrites it from the classifier, so the three owner holds would read "no" every night and a cross-check would either fail every night or have to be fed from the holds file itself. Instead each hold carries a second detail of its own, the record's `name_key`, and the build stops unless the record id and the name key agree, which follows the project's two-detail matching rule. The holds file is local, so the name key never reaches git.

## 3. What changes (exact files)

* `data/local/popia_holds.json` (git-ignored, named in `.gitignore` as well as under `data/local/`): three entries keyed by award record with a `basis` line. It is seeded once into each checkout, like the other DEV inputs (nightly build and publishing §7 seed list updated).
* `tw/site_build.py`:
  * `load_holds()` **fails closed**: a missing, unreadable or malformed file, or one with fewer holds than decided (`MIN_HOLDS = 3`), stops the build. Each entry must be an object with an `ocid` of the form `ocds-…-N`, an `award_id` that is a positive whole number (0, negative, boolean or text is refused), and a non-empty `basis`; a `name_key` is required; any other key is refused; duplicates are refused.
  * `apply_holds()` sets `popia_hold` on the listed records **before** the withheld-name list is made, so the public-file scans also search for the held names and their linked legal names. It stops the build when a listed record is missing from the input, when the record is not a Confirmed row (a hold must never move a check-queue row, withheld or not, into a shown group), when the record's `name_key` differs from the hold's (second detail), or when a basis contains any supplier name, legal name, name key or linked City name from the input (case-insensitive, names of four characters or more) or any word of four letters or more from the held supplier's own names, such as a surname (generic legal and trade words such as "transport" or "associates" excepted).
  * The build result reports `holds_applied`.
* `tests/test_site_build.py`: the DEV-data counts move to 58 named and 8 held; new tests for each rule above, and that the holds file is git-ignored and not tracked (skipped outside a git work tree, for example an unpacked source archive).
* `tests/test_nightly.py`: a build stopped by a missing holds file fails the night and never publishes.
* `docs/rfc/nightly-build-and-publishing.md` §7: `popia_holds.json` added to the one-time seed list.
* This RFC, `.gitignore`, and one `STATUS.md` row. `config/popia_holds.json` is removed.

## 4. What stays

* The mask, year-cell and citation rules of registration-number matching rev 7 and 8 are unchanged. A held row shows its legal form, buyer, award date and usable value, with a register-level citation; no tender reference, OCDS id, registration detail, indicator or year digit. All three rows show "Year: Unknown", so the held-row Confirmed-year stop (open question Q1) is not triggered.
* Robots `Disallow: /`, `noindex, nofollow`, `CNAME` and Pages settings are not touched by this change.
* The git-ignored local `confirmed_suppliers.csv` is regenerated by the refresh and is not a second detail. Each hold's second detail is the record's `name_key`.

## 5. Results (DEV)

* Rows: 291. Groups: 58 named, 8 held, 27 personal-looking masked, 192 name-pending, 6 withheld. Years: 258 Unknown, 27 not shown (masked row), 6 withheld.
* Names scanned: 203 withheld (was 198: three OCDS names plus two linked legal names), 718 in all. All five scans clean; none of the three names, their tender references or OCDS ids appear in any generated file.
* `content_sha256`: `c1d2e3d9e0109920f814ba84009918e75b7ee24a49fee44bd4dd5872cd8d05c6`, unchanged from the first revision and identical to the published site files.
* With the holds file moved away, `scripts/build_site.py` exits 2 (UnsafeBuild) and writes nothing to publish.
* Tests: 304 collected in a fresh virtual environment (on `main` at `5c7c09c2` plus this change); the DEV-data test runs only where the git-ignored DEV export exists and skips on a fresh clone.

## 6. Rollback

Revert the merge of this change in this repository (`GrokForum/tenderwatch-sa`; historical: the repo has since been made public) (`git revert` of its merge commit on `main`; no reset, no force push). On the site repository, reverting the published commit `14270cf5` returns the "coming soon" placeholder of `33b79411`, which never carried the three names, so it would not show them; like any site change it needs the explicit authorisation.
