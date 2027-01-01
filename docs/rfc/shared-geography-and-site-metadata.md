# shared groundwork (geography key, sitemap.xml, llms.txt, manifest alignment)

| Field | Value |
|---|---|
| RFC | Shared geography and site metadata |
| Environment | DEV (local build only; publishes nothing, pushes nothing to the public site repo) |
| Branch | shared geography and site metadata branch |
| Pre-change base SHA (`origin/main`) | `a5cc912249de1e2563447e26f07fca344bc22308` |
| Basis | Explicit authorisation `` (15 Dec 2026 roadmap, shared groundwork) and the owner's authorisation for all seven items (20 Dec 2026); shared groundwork plan (19 Dec 2026) and brief (20 Dec 2026); `watch-directory` tag `geo-v1.0.0` at commit `5174759ec5e18638d671f523521a4ebffddc5503`. |
| Status | DEV implementation ready for review (draft PR; no merge or PROD publish without the owner's explicit authorisation on the exact head) |
| Rollback | `git revert` of the merge/squash commit on `main`; git is the rollback. |

## 1. Goal

Adopt the four shared groundwork pieces on TenderWatch SA while indexing stays off and the ten shared watch-site privacy rules stay intact.

## 2. What changes

1. **Geography key.**
   - `geo-ref.lock.json` (repository root) pins `GrokForum/watch-directory` tag `geo-v1.0.0`, commit `5174759ec5e18638d671f523521a4ebffddc5503`, `mdb_vintage` `"2021"`, the nine canonical province codes, and the SHA-256 of `sa_geo_municipalities.json` (`894b02c6…12a7b`).
   - `data/geo/sa_geo_municipalities.json` is a byte copy of the reference table at that commit, so builds and tests work offline (clean export, no network). `tw/geo.py` checks the copy against the lock and fails closed if it is missing, unreadable or different, or if the lock names another tag, commit or vintage.
   - `config/geo_buyer_aliases.json` is a reviewed table of buyer-name variants (spelling, word order, province suffix) mapped to published `mdb_code` values. Codes are never built from a name. Every alias code must exist in the pinned table.
   - Each buyer in the built register is joined to `(mdb_code, mdb_vintage)`:
     - matched: `mdb_code` from the reference, `mdb_vintage` `"2021"`, `province_code` from the reference, `geo_reason` null;
     - municipal-looking but not matched: `mdb_code` null, `geo_reason` `"unmatched_municipal"` (left for review, never guessed);
     - not municipal: `mdb_code` null, `geo_reason` `"not_municipal"`; `province_code` is taken only from a provincial-department prefix such as "Western Cape - …", otherwise null.
   - Province values are normalised to `{EC, FS, GP, KZN, LP, MP, NC, NW, WC}` (`GT`→`GP`, `KZ`→`KZN`, `LIM`→`LP`); "National" and missing values give null; an unknown value fails the build.
   - The join is written to `buyers_geo.json` at the site root (public bodies only, no supplier names) and its aggregate summary goes into `manifest.json` (`geo_join`, `geo_ref`). It runs in both the Cape Town build and the national live build, because both call `tw.site.build_site`. `register.csv` is unchanged.
2. **`sitemap.xml`** at the site root (Sitemap 0.9): `/`, `/method/`, `/method/registration-numbers/`, `/privacy/` on `https://tenderwatch.grokforum.site`, with `lastmod` set to the eTenders retrieval date so builds stay deterministic. `404.html`, `changes/` and raw data files are not listed.
3. **`llms.txt`** at the site root: site title, one-line summary, `Status: DRAFT (not indexed; robots.txt Disallow: /; noindex, nofollow)`, `Software: AGPL-3.0. Data and text: CC BY-SA 4.0.` with the `COMMERCIAL.md` and third-party terms note, `Contact: privacy@grokforum.site`, and links to the pages, `/method/`, `/privacy/`, `/sitemap.xml`, `register.csv`, `manifest.json`, `buyers_geo.json` and the Watch dataset catalogue.
4. **`manifest.json`** keeps every existing field and adds `site_id` (`"tenderwatch"`), `data_as_of` (the retrieval date), `cadence_days` (7), `indexable` (false), `methodology_url`, `manifest_url`, `licence_code`, `licence_data`, `geo_ref` and `geo_join`. `sitemap.xml`, `llms.txt` and `buyers_geo.json` are added to `MANAGED_FILES`, so the manifest lists their hashes, the live check verifies them, and a later gated publish copies them.
5. **Supporting changes required by the above.**
   - `tw/dq.py`: the data-quality gate checks the manifest key set exactly; the ten new keys are added to that set.
   - `tw/public_scan.py`: the phone-number scan no longer counts a phone-shaped digit run that lies wholly inside a 64-character lowercase hex SHA-256 digest. The new manifest content changed `content_sha256`, and in one synthetic test the digest happened to contain such a run. A phone-shaped run anywhere outside a digest is still reported.

## 3. What stays untouched

- `robots.txt` stays `User-agent: *` / `Disallow: /`; every HTML page keeps `<meta name="robots" content="noindex, nofollow">` and the visible DRAFT banner. Indexing stays off.
- The ten shared privacy rules on `/privacy/#watch-rules`, and the privacy section 2 line that business and trading names stay public, are unchanged.
- `config/nightly.json` flags stay `publish_enabled: false`, `push_log: false`, `fetch_enabled: false`.
- `STATUS.md` is not edited; `docs/rfc/` records stay intact. This repository has no `changes/` directory; the public site repo `changes/` is not touched.
- `GrokForum/tenderwatch-site` is not touched. Nothing is published, merged or deployed.
- No supplier names, personal data, box paths or `data/local/` contents are committed.

## 4. Risks

- Name matching can miss a municipal buyer written differently. Such a buyer is reported as `unmatched_municipal` with `mdb_code` null, never guessed.
- Adding files to `MANAGED_FILES` changes `content_sha256`. The weekly live check compares the live manifest hash with the build, so once this change is on `main` that check will report a difference until the site is republished through the reviewed publish path.
- The phone-scan change narrows one scan. It only ignores matches fully inside a SHA-256 digest; tests cover a real phone number beside a digest and inside a longer hex run.

## 5. Test plan

- `tests/test_shared_groundwork.py`: lock pin and checksum; tampered, missing or wrongly pinned reference fails closed; alias codes must exist; municipal, non-municipal and unmatched joins; province normalisation and unknown province; sitemap inclusions and exclusions; llms.txt lines and links; manifest keys and file hashes; guardrails; phone scan and digests.
- Full suite in the worktree and in a clean `git archive` export.
- Local Cape Town and national live (`--skip-fetch`) builds with all public scans clean.
- `gitleaks`, `public-content scanner` against `origin/main` and `--scan-tree`, and a privacy (POPIA) check of the diff.

## 6. DEV / TEST / PROD path

DEV: this branch and draft PR. TEST: review by the first assessor, the second assessor and the privacy check on the exact head. PROD: merge and any site publish only after the owner's explicit authorisation on that exact head. Rollback is `git revert`.

## 7. Seen, not touched

- The Watch dataset catalogue lists TenderWatch with `manifest_url: null` and `geo_key_status: "planned"`. Updating that entry belongs to the `watch-directory` repository.
- "Ubuhlebezwe Local Municipality" (a buyer name in the national data) is not in the 2021 reference table under that name and is left `unmatched_municipal`.
