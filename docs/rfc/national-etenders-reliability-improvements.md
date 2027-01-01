# national eTenders reliability improvements (fail-closed delta build, KZN434 geo alias, province coverage, chunked look-back)

| Field | Value |
|---|---|
| RFC | National eTenders reliability improvements |
| Environment | DEV (staging only; publishes nothing, pushes nothing to the public site repo) |
| Branch | national eTenders reliability improvements branch |
| Pre-change base SHA (`origin/main`) | `8dd51a7388b86d5303d9cac399179be7f57faf41` |
| Basis | Owner build mandate (27 Dec 2026) and follow-up items from national live eTenders feed (fail-closed national live build) and shared geography and site metadata (national geography completeness). |
| Status | Draft PR open for review (no merge or PROD publish without the owner's explicit authorisation on the exact head) |
| Rollback | `git revert` of the merge/squash commit on `main`; git is the rollback. |

## 1. Goal

Harden the DEV national eTenders pipeline and complete municipal geography and province-level coverage without changing the City of Cape Town default build, indexing guardrails, or the ten shared watch-site privacy rules.

## 2. What changes

1. **Fail-closed national live build (`tw/national_live.py`, `scripts/build_national_live.py`).**
   - Adds `DeltaFetchFailed` and `validate_delta_state(delta_summary, delta_rows_path, *, require_complete=False)`.
   - `run_national_live_build` now fails closed before merging or building whenever the delta summary is missing, `delta_summary["outcome"]` is `"fail"` or unknown, `require_complete=True` with `outcome != "ok"`, or the staged delta rows file is missing (both on live fetch and `--skip-fetch`).
   - `scripts/build_national_live.py` exposes `--chunk-days` and `--require-complete` and exits with code 2 on `DeltaFetchFailed`.
2. **Municipal geography completeness (`config/geo_buyer_aliases.json`).**
   - Adds the reviewed alias `"Ubuhlebezwe Local Municipality": "KZN434"` (whose 2021 Municipal Money reference name in the pinned `data/geo/sa_geo_municipalities.json` table is `Johannes Phumani Phungula`, category B, province `KZN`).
   - Unmatched municipal-looking buyers still stay `mdb_code: null` with `geo_reason: "unmatched_municipal"`.
3. **Counts-only national province coverage (`tw/geo.py`, `tw/site.py`, `tw/dq.py`).**
   - Adds `PROVINCE_NAMES` and `province_row_coverage(rows, joined)` in `tw/geo.py`, computing counts-only buyer, municipal-buyer, and award-row totals per canonical province code (`EC`, `FS`, `GP`, `KZN`, `LP`, `MP`, `NC`, `NW`, `WC`) plus `National / unassigned`, with a fail-closed sum and province-code invariant.
   - Adds `province_coverage` (counts only) to `manifest.json` and registers it in `tw/dq.py` `MANIFEST_KEYS`.
   - Renders a neutral `National coverage by province` summary table on `index.html` only when the build is national (`_national(model)` is True); the City of Cape Town single-buyer `index.html` is unchanged.
4. **Chunked resumable look-back (`tw/ocds_delta.py`).**
   - Adds `plan_windows(date_from, date_to, *, chunk_days=None)` to partition a date window into consecutive inclusive chunks.
   - `run_fetch(..., chunk_days=...)` fetches chunks chronologically within the global `max_requests` and `max_runtime_seconds` budgets, advances `state.json` (`last_complete_to`) after each completed atomic swap, and stops immediately on `amber` or `fail` so later runs resume from the last completed chunk minus `overlap_days` instead of restarting from day one. Default `chunk_days=None` preserves existing single-window behaviour.
   - `last_complete_to` never moves backwards: a completed window advances it only when there is no stored date or the window's end date is strictly later than the stored `last_complete_to`. A resumed run starts at `last_complete_to` minus `overlap_days`, so when `chunk_days <= overlap_days` an early chunk can end before the stored date; that chunk leaves the stored date unchanged (the first assessor required corrections, with a regression test using `overlap_days=7`, `chunk_days=5`).

## 3. What stays untouched

- `STATUS.md` (not edited on feature PRs).
- All ten shared watch-site privacy rules (`/privacy/#watch-rules`, shared privacy rules) and POPIA masking/withholding gates.
- `geo-ref.lock.json` and `data/geo/sa_geo_municipalities.json` (still pinned to `geo-v1.0.0`, SHA-256 unchanged).
- `robots.txt` (`Disallow: /`), `noindex, nofollow`, visible `DRAFT.` banner, `privacy@grokforum.site` as the sole published contact, and `config/national_live.json` DEV fail-closed flags.
- `register.csv` schema, `sitemap.xml`, `llms.txt`, and City-only `index.html` markup.
- Publish paths and public site repo (nothing published or pushed to `tenderwatch-site`).

## 4. Verification

- Full offline pytest suite (`tests/test_wave3_national_hardening.py` plus all existing tests; zero live network calls).
- Local DEV site build (`scripts/build_site.py`) and public-file scans (PII, supplier names, draft/noindex/privacy guardrails) passing clean.
- `full-tree public-content scan` run before requesting review by the first assessor, the second assessor, and the privacy check.

## 5. Rollback

`git revert` of the merge/squash commit on `main`. No external state, DNS, or public site files are modified by this DEV change.
