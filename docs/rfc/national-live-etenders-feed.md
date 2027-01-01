# Restart TenderWatch and take it national using the live eTenders OCDS feed (DEV)

| Field | Value |
|---|---|
| RFC | National live eTenders feed |
| Environment | DEV (staging only; publishes nothing, pushes nothing to the public site repo) |
| Branch | national live eTenders feed branch |
| Pre-change base SHA (`origin/main`) | `fc8a4c08b0bc03de3c73948644547adbe710114a` |
| Basis | Explicit authorisation (``, 19 Dec 2026) on the 15 Dec 2026 watcher roadmap item: restart TenderWatch and take it national using the live eTenders feed; ten shared watch-site privacy rules (``, 15 Dec 2026, shared privacy rules); business and trading names stay public (16 Dec 2026 settlement). |
| Status | DEV implementation ready for review (draft PR; no merge or PROD publish without the owner's explicit authorisation on the exact head) |
| Rollback | `git revert` of the merge/squash commit on `main`; git is the rollback. |

## 1. Goal and scope

TenderWatch's live site remained frozen at the 19 Oct 2026 retrieval of City of Cape Town rows only (291 rows), while the national baseline (additional buyers) and the live eTenders OCDS delta fetcher (incremental eTenders fetch) existed as separate pieces. This change wires them into a single, fail-closed DEV national live pipeline:

1. **Live eTenders OCDS feed + national baseline**: combines the City of Cape Town supplier legal-form classification baseline (preserving City PDF register links and owner POPIA holds), the national pinned OCP publication 143 baseline (additional buyers `stage="all"`, all non-Cape-Town buyers up to 20 Sep 2026), and live releases fetched from National Treasury's free public eTenders OCDS API (`https://ocds-api.etenders.gov.za/api/OCDSReleases`, PDDL licence) via `tw/ocds_delta.py` (robots-first fail-closed, 1.5 s pacing, 5xx retry and page splitting, atomic temp-then-swap staging, bounded request and runtime caps).
2. **National buyer coverage**: all South African national, provincial, and municipal buyers with awards in eTenders OCDS (488 buyers in the DEV national build, including 89 municipal buyers for indicator I1).
3. **Ten shared privacy rules + 16 Dec business/trading-name settlement**:
   - All ten shared watch-site privacy rules (shared privacy rules) remain intact verbatim in `/privacy/#watch-rules`.
   - Privacy section 2 explicitly states that business and trading names of companies and juristic persons stay public, while personal-looking names, sole-trader personal names, and held company names remain masked by default.
   - Method page cites both OCP publication 143 and the live National Treasury eTenders OCDS public API.
   - `privacy@grokforum.site` remains the only published contact address.
4. **National-scale POPIA & public-scan hardening**:
   - `tw/national.py` (`redact_id_like`) now also blanks raw `tender_title` / `tender_id` values that match SA phone-number shapes, street-address shapes, or loaded wording (fail-closed; supplier names with PII still fail `assert_clean`).
   - `tw/public_scan.py` (`scan_names`) uses whole-token boundaries (`(?<![A-Z0-9])...(?![A-Z0-9])`) after substring prefiltering, and strips public government buyer names from scanned page text (never from the withheld scan set) so inter-governmental awards naming a public department or municipality do not trigger false positives while any leaked held/personal/withheld supplier name is still caught.
   - `tw/site_build.py` (`pending_names_shown_elsewhere`) extends plain-pending (`no_suffix`, non-personal, non-held) exemptions to public buyer names, ultra-short (`<= 2` char) tokens, and single-word static boilerplate tokens; held, personal-looking, and withheld rows are never exempted.

## 2. Files changed and what stays untouched

### Changed or added
- `config/national_live.json` — DEV national live pipeline config (fail-closed: `env: "DEV"`, `publish_enabled: false`, `push_log: false`, `indexing: "off"`).
- `tw/national_live.py` — deterministic merge (`merge_national_live_rows`), retrieval-date advancement (`effective_retrieved_date`), and `run_national_live_build`.
- `scripts/build_national_live.py` — DEV CLI entrypoint (`--skip-fetch`, `--max-requests`, `--max-runtime-seconds`, `--out`).
- `tw/national.py` — extend `redact_id_like` to SA phone numbers, street addresses, and raw tender-title loaded wording.
- `tw/public_scan.py` — word-boundary matching in `scan_names` and optional `public_buyers` text stripping.
- `tw/site_build.py` — optional `etenders_retrieved` override; extended `pending_names_shown_elsewhere` for plain-pending rows only; pass `all_names - exempt` and `public_buyers` to `run_all`.
- `tw/site.py` — privacy section 2 line on business and trading names staying public; live eTenders OCDS API citation on the method page.
- `tests/test_national_live.py` — unit and synthetic end-to-end tests (no real supplier names, no box paths).
- `docs/rfc/national-live-etenders-feed.md` — this RFC.

### Untouched (invariants)
- `config/nightly.json` stays unchanged: `publish_enabled: false`, `push_log: false`, `fetch_enabled: false`.
- `STATUS.md` is not edited (feature PR rule).
- Indexing stays off: every generated HTML page carries `<meta name="robots" content="noindex, nofollow">`, and `robots.txt` serves `Disallow: /`.
- `GrokForum/tenderwatch-site` is not touched; nothing is published, pushed, or deployed.
- No CIPC login, no paywalled sources, no supplier names, no personal data, and no `data/local/` contents are committed.

## 3. Relationship to other changes and open PRs

- Builds directly on merged changes additional buyers (national staging), incremental eTenders fetch (PR #37, `tw/ocds_delta.py`), and shared privacy rules (PR #39, ten shared watch-site privacy rules).
- Open PR #38 (nightly log worktree handling, nightly log commit when the log branch is checked out in another worktree) touches `tw/nightly.py` and `tests/test_nightly.py` only; there is no file overlap with national live eTenders feed.

## 4. DEV national live run results (aggregate counts only)

### Bounded live eTenders OCDS API fetch (19 Dec 2026 SAST)
- `robots.txt` checked first at `https://ocds-api.etenders.gov.za/robots.txt` (allowed).
- Window requested: `2026-09-20` to `2026-12-19` (DEV cap: `max_requests=40`, `max_runtime_seconds=120`).
- Releases fetched: **77** distinct notices (all new vs pinned file), dated `2026-12-16` to `2026-12-18` (API returns newest first; newly posted tenders had 0 awards yet).
- Requests made: **20**; 5xx retries: **10**; page splits: **4**; unreadable notices skipped: **1**; outcome: **`amber`** (stopped at the 120 s DEV runtime cap; `gap_unknown_before: "2026-12-16"`).

### Local DEV national site build (`scripts/build_national_live.py`)
- `build`: **OK**; `etenders_retrieved`: **`2026-12-19`**.
- Total rows: **9,551** (291 City of Cape Town baseline + 9,260 national pinned baseline + 0 new award rows from the 77 newest 16–18 Dec notices).
- Buyers: **488** total (**89** municipal buyers).
- Group counts: `unmasked`: **177**, `held`: **90** (3 owner holds + 81 auto `personal_stem` + 9 already held; 33 `review_single_word` local candidates), `personal`: **1,300**, `pending`: **7,937**, `withheld`: **47**.
- Registration year / young-company indicator: `Year: Unknown`: **8,204**; `Year: not shown (masked row)`: **1,300**; `Row withheld (no cell)`: **47**; Confirmed registration years: **0** (eTenders OCDS carries no CIPC registration numbers).
- Public scans: `names_withheld`: **0**, `names_all_except_shown`: **0**, `paths_and_bot_names`: **0**, `pii`: **0**, `wording`: **0** (`scans_clean: true`).
- Standard Cape Town build (`scripts/build_site.py`) also passes with 0 findings across all 5 scans.

## 5. Risks, test plan, and DEV -> TEST -> PROD path

- **Risks**:
  - At national scale, eTenders OCDS has many `no_suffix` supplier strings (7,937 pending rows) and intermittent API 5xx responses on large windows. Fail-closed masking, bounded retries/splits, and AMBER reporting keep incomplete windows visible without silently dropping rows.
  - Raw eTenders tender descriptions occasionally include 10-digit phone-like codes or loaded words; `redact_id_like` blanks those fields fail-closed before site generation.
- **Test plan**:
  - Full pytest suite in the worktree and in a clean `git archive` export.
  - Local site builds (`scripts/build_site.py` and `scripts/build_national_live.py`) with all 5 public scans at 0.
  - `public-content scanner --base origin/main` and `--scan-tree`, plus a POPIA diff review.
- **Promotion path**:
  - **DEV** (this draft PR): reviewed by the first assessor, the second assessor, and the privacy check; merged only after review and the explicit authorisation.
  - **TEST / PROD** (separate future change + explicit authorisation): enabling `fetch_enabled` / `publish_enabled` in `config/nightly.json`, deciding whether nightly builds use national scope on `GrokForum/tenderwatch-site`, and deciding whether to run a resumable look-back fetch across the full 20 Sep–19 Dec window.
