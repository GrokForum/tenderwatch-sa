# Next data sources for TenderWatch SA: grant project lists, bid-rigging outcomes, state-owned entity awards and the CIDB refusal

**Status:** DRAFT (RFC only). Branch data-refresh health line branch. Draft pull request open for review. Not merged. Merge needs two plain passing results on the same head and the explicit authorisation. Where a source can expose a private person, the POPIA independent check must also pass it.
**Environment:** DEV. Documentation only: this RFC file and one STATUS row. It adds no host, dataset, pin, collector or code, and it changes no built page, workflow, robots file, CNAME or setting. It does not point at a production host, database, mailbox or DNS.
**Pre-change SHA (rollback base):** `ce7bb69464cdbdf776f46186034824d531ad370d` (`origin/main` when this revision was merged forward, 6 Dec 2026, Africa/Johannesburg).
**Date:** 5 Dec 2026 (Africa/Johannesburg)
**Repo:** https://github.com/GrokForum/tenderwatch-sa (PUBLIC).
**Owner ask:** explicit authorisation ``, 5 Dec 2026, received through an intermediary: draft the next data-source RFC for this portal. Standing mandate (2 Dec 2026): the portals keep growing, with new public sources and a complete record, until they cannot grow further. recorded decisions ``, 6 Dec 2026 (03:51, Africa/Johannesburg), applied in this revision: use the best source order; flag and mask UNODC data if its terms require permission; mark on the site why a source is not bot-available; show refusals; this is not a manual-intervention exercise.
**Numbering:** `further data sources` is the next free id on `origin/main` (023 and 024 are taken by merged changes; an open pull request already uses `closed-use licence terms`). This draft was first opened as `data-refresh health line`, then as `closed-use licence terms`; it is renumbered here and the branch name keeps the first number. It is provisional if another open pull request takes `further data sources` first.
**Builds on:** data-source expansion (`docs/rfc/data-source-expansion.md`) and `docs/SOURCE_REGISTER.md`, which cover the eTenders OCDS bulk and API, the OCP mirror, AGSA, the metro award lists, the MDB and the Municipal Money API. This RFC adds four sources that are not in that register. The RFC lives in `docs/rfc/` because that is this repository's RFC folder.

Rollback is git: close the pull request, or check out the pre-change SHA. Nothing live changes.

## Goal

TenderWatch can only show what is awarded. These four sources add context that makes an award checkable: the winner's licensed grade (CIDB), whether a company has an official collusive-tendering record, what the big state-owned buyers publish outside the municipal portals, and what projects the national grants funded. Two cards are blocked or unverified, and the RFC says so rather than guessing.

## Scope rule: bots only, no manual steps

This is not a manual-intervention exercise. A source is in scope only if a bot can reach it publicly, with verified TLS, inside `robots.txt` and the published terms. This RFC proposes **no** data-sharing request, permission email, clean-copy request, manual export, manual drop, manual lookup or hand-typed value in the published data for any source (typed expected-value files named in this RFC are test fixtures only: the bot extracts the values and the fixture is compared with that extraction; no person types a published value). Where a bot cannot reach a source, the RFC does not try to fix that: it records the reason, shows it on the DRAFT site, and re-checks it on every run. Verified TLS is never relaxed, and no refusal, challenge or block is bypassed.

## Source order and why

The order is chosen by five tests, applied in this sequence: (1) a bot can reach the source today with verified TLS and inside `robots.txt`; (2) the publisher is official or an established research body; (3) the format is machine-readable (API or Excel or CSV before PDF before HTML); (4) it closes a stated completeness gap for this portal; (5) it carries the least personal-information exposure. A source that fails test 1 is placed last and is shown on the site as not bot-available; it is not worked around.

| Rank | ID | Why it is here |
|---|---|---|
| 1 | TW-N4 | Official project lists are not bot-available today (Gazette No. 55452 is an adjustments notice only; the archive workbook is disallowed until robots.txt returns HTTP 200 and allows the path). |
| 2 | TW-N2 | Official, reachable HTML and PDF decisions from the Commission and the Tribunal; context for award concentration. |
| 3 | TW-N3 | Official buyers, reachable hosts, but two are script shells; a survey of what a bot can see, no collector. |
| 4 | TW-N1 | Refused (HTTP 403): shown as not bot-available; nothing proposed to get past it. |

## Bot-access notices on the DRAFT site

Each URL that this RFC uses gets a `bot_access` record in the portal's source register, rewritten on every scheduled run by the bot itself: `source_id`, `url`, `state`, `http_status` (or `null`), `detail`, `checked_at` (ISO 8601 with the +02:00 offset). A source may have more than one URL and more than one state: for Stats SA, the PDF release file is `reachable` and the HTML pages are `refused`, and those are separate records. `state` is one of `reachable`, `refused` (an HTTP 4xx or a script challenge), `tls_failed` (verified TLS could not be established), `server_error` (an HTTP 5xx), `robots_disallowed` (the host's `robots.txt` returns a 5xx, or a redirect that ends in a 5xx, and is treated as a full disallow under RFC 9309), `no_file_links` (page reachable, but it exposes no file link to a script) or `terms_restricted` (terms require permission). The DRAFT site renders a `Source availability` panel from these records. Notice and refusal texts on that panel are written by the bot from the current records on each run; they are not shipped as fixed copy in this RFC. The probe results quoted here were taken from one network on the dates given; a later run, or a run from another network, may differ, and the site shows the latest record. Any state other than `reachable` renders a visible note with the status code or failure, the date checked and the reason, and the data that URL would have supplied is shown as `not available to the bot`, never as zero. Failing gate: the build fails if a URL used by a proposed source has no `bot_access` record dated within 7 days, if a note is missing for a non-reachable URL, or if any published figure traces to a URL whose state is not `reachable`. A refused HTML page on the same host does not fail a figure taken from a reachable file at a different URL. A change of state is recorded automatically; going from `refused` to `reachable` does not connect the source, which still needs its own reviewed change.

| Source | State | Checked | Note shown on the DRAFT site |
|---|---|---|---|
| CIDB registers (`registers.cidb.org.za`, TW-N1) | `refused` | 6 Dec 2026 03:57 (Africa/Johannesburg) | CIDB grade checks are unavailable on this site: the CIDB registers website refuses automated requests (HTTP 403 for the registers and for robots.txt). No workaround was tried. |
| Eskom tender bulletin, SANRAL (TW-N3) | `no_file_links` | 5 Dec 2026, re-checked each run | The page was reachable but is a script shell that exposes no award list to a bot, so no award from this buyer is shown. |
| DoRA full schedules and project lists (`archive.treasury.gov.za` workbook; Gazette No. 55452) | `robots_disallowed` (workbook); Gazette checked and insufficient | 6 Dec 2026 04:55 (Africa/Johannesburg) | The full Division of Revenue schedules and the MIG, WSIG and RBIG project lists are not available to the bot. Government Gazette No. 55452 of 25 September 2026 (GN 7969, 12 pages) is an adjustments notice under sections 15 and 25 of the Division of Revenue Act, 2026. It publishes disaster-grant allocations, some Municipal Infrastructure Grant stoppings and re-allocations, and technical adjustments to the Smart Meters Grant. It does not contain the full Schedules 4B, 5B or 6B, or the MIG and WSIG Breakdown or RBIG Project List. The Treasury archive workbook that does contain those tables is not fetched: `archive.treasury.gov.za/robots.txt` redirected to a page that returned HTTP 500, and under RFC 9309 a 5xx response for robots.txt means the host is disallowed. A complete official copy will be used only if a host whose robots.txt returns HTTP 200 and allows the path publishes one. |

## What changes, what stays

- **Changes:** `docs/rfc/further-data-sources.md` (this file) and one row in `STATUS.md`.
- **Stays:** every build input, host list, pin, schema, workflow, licence file, `robots.txt` (Disallow all), `noindex`, DRAFT markers and the live site. No source below is wired by this RFC.
- **Gates unchanged:** a new host, dataset or pin each needs a dedicated reviewed change and an explicit authorisation (it-project: no change without a name).

## How to read the cards

Probe method for every card: HTTPS with TLS verification on, one request per URL, an identifying User-Agent (project name, site URL, privacy contact), `robots.txt` read for the host before any further request, no login, no paywall bypass, no header spoofing. Checked 5 Dec 2026, Africa/Johannesburg; the bot-access states in the notices table and every refusal were re-checked on 6 Dec 2026 (Africa/Johannesburg). All probes in this RFC were made from one network. Nothing was downloaded into this repository.

Status vocabulary: `Proposed` (reachable by a bot; nothing wired); `Not bot-available` (a bot cannot reach it today: the card gives the exact state and the site shows it; the card is kept only so the gap is visible, and no step is proposed to get past it); `Terms-restricted` (reachable, but its terms require permission, so data stays masked). A card never states a licence it did not read: where a terms page was not readable, the card says so and the bot fetches and stores the terms text itself in subsequent assessment (URL, date, hash).

## Summary of proposals

| ID | Source | Adds | Access | Effort | Risk |
|---|---|---|---|---|---|
| TW-N1 | CIDB Register of Contractors and Register of Projects (and published removal notices) | Who is graded to bid, and construction projects registered by clients | Refused (HTTP 403) | None | High if ever wired: grade flags can mislead |
| TW-N2 | Competition Commission and Competition Tribunal, cartel and bid-rigging outcomes | Official findings of collusive tendering against named companies | HTML and PDF | M | Medium |
| TW-N3 | State-owned entity award notices: Eskom, Transnet, SANRAL | Awards by the biggest buyers that are not in the municipal portals | Survey | M | Unverified and medium |
| TW-N4 | National Treasury Division of Revenue Act 2026: municipal infrastructure grant project lists (MIG, WSIG, RBIG) | Project-level grant lines to link awards to funded projects | Not bot-available today | M | Medium |

## Source cards

#### TW-N1 — CIDB Register of Contractors and Register of Projects (and published removal notices)

| Field | Value |
|---|---|
| URL | https://registers.cidb.org.za/ (HTTP 403 to a scripted request; `robots.txt` also HTTP 403). Main site https://www.cidb.org.za/ (HTTP 200, 3,713 byte shell). Guide PDF: https://www.cidb.org.za/wp-content/uploads/2026/05/guide-to-the-cidb-register-of-contractors.pdf (found by search, not fetched) |
| What it adds | Would test an award against the winner's CIDB grade and class of works (a contractor graded below the contract value is a flag, not a finding). The register service has two parts: contractors with grade 1 to 9 and class of works, and projects (public clients must register projects above R200,000; private clients and large state-owned entities above R10 million). These details come from a search-result excerpt of the register's home page and a CIDB guide PDF, not from a bot read of the CIDB site, so they are unverified. The card exists so the refusal is visible on the site; no data is proposed from it. |
| Licence / terms of reuse | Not read. The portal refuses a bot, so no terms text could be retrieved. No reuse is assumed. |
| Access method | None. The bot does not proceed past the refusal: no scraping of the search, no bypass of the 403, no agreement, no notice hunt and no lookup. The site shows the refusal and the state is re-checked on every run. |
| robots.txt and terms checked (5 Dec 2026) | `registers.cidb.org.za/robots.txt` HTTP 403 (cannot be read; re-checked 6 Dec 2026). `www.cidb.org.za/robots.txt` HTTP 200 but not a standard file as returned by script. Treated as: no automated access. |
| Bot access on the DRAFT site (6 Dec 2026) | `refused`: HTTP 403 for `registers.cidb.org.za` and for its `robots.txt`, 6 Dec 2026 03:57 (Africa/Johannesburg). Shown on the site; not bypassed. |
| Refresh cadence | Contractor register is continuous; removal notices irregular (every few months). |
| POPIA exposure | High. Sole proprietors and one-person businesses appear as registered contractors. Masking plan: the one-person-business rule from PublicFunds supplier-masking change (the supplier-masking change in the sister data repository): no natural-person contractor name or registration identifier is published; only juristic names, grade, class and counts. Removal notices name contractors; a natural person is not named. POPIA the assessor's review required. |
| Effort | None (notice only). |
| Risk | High if ever wired: grade flags can mislead. Today the only output is the refusal notice. |
| Status | Not bot-available (`refused`, HTTP 403): shown on the site; nothing proposed beyond the notice |

#### TW-N2 — Competition Commission and Competition Tribunal, cartel and bid-rigging outcomes

| Field | Value |
|---|---|
| URL | https://www.compcom.co.za/cartels/ (HTTP 200); https://www.comptrib.co.za/cases (HTTP 200) |
| What it adds | The official record of collusive tendering outcomes (consent orders and decisions) against companies. It is context for award concentration: a supplier on an award list that also appears in a settled bid-rigging case is a note for the reader, with the case reference, not a statement about the current award. |
| Licence / terms of reuse | T-OFF. Public decisions and media statements; site terms fetched by the bot in Initial assessment. Until then cite and link. |
| Access method | HTML listings and PDF decisions. No API found. Fetch only the case listing and the individual public decision PDFs. |
| robots.txt and terms checked (5 Dec 2026) | `www.compcom.co.za/robots.txt` HTTP 200, `User-agent: *`, Disallow `/wp-admin/` only. `www.comptrib.co.za/robots.txt` HTTP 200, `User-agent: *`, Disallow `/admin/` and `/login/`. Paths needed are allowed. |
| Bot access on the DRAFT site (6 Dec 2026) | `reachable`: HTTP 200, TLS verified, `robots.txt` allows the path (checked 5 Dec 2026; the bot re-checks on every run and rewrites the record). |
| Refresh cadence | Event driven. Check weekly. |
| POPIA exposure | Companies only in the usual case. Decisions may name individual managers or witnesses; none is extracted. Cited by case number, date, company and sector. Failing gate: the build fails if a published TW-N2 or TW-N3 extract contains a natural-person name. |
| Effort | M |
| Risk | Medium. Matching by company name is weak without a registration number (the existing CIPC finding: awards carry almost no registration numbers). Name matches are `candidate` only. A settlement is not an admission of anything beyond its terms. |
| Status | Proposed (RFC only; not ingested; needs source-checks and approval and an explicit authorisation per phase) |

#### TW-N3 — State-owned entity award notices: Eskom, Transnet, SANRAL

| Field | Value |
|---|---|
| URL | https://tenderbulletin.eskom.co.za/ (HTTP 200, 1,878 byte shell); https://www.eskom.co.za/procurement/ (HTTP 200); https://www.transnet.net/ (HTTP 200); https://www.sanral.co.za/ (HTTP 200, 1,606 byte shell) |
| What it adds | Eskom, Transnet and SANRAL award some of the largest contracts in the country; many appear in eTenders only partly or not at all. A survey of what each publishes (awards, a tender bulletin, or nothing) tells TenderWatch where its universe has holes. |
| Licence / terms of reuse | Not read for any of the three. The bot fetches each terms page it can reach in Initial assessment before any collector is designed. |
| Access method | Survey only. Two hosts return script shells; Eskom's tender bulletin is a script front end. No collector is proposed until a stable, allowed file or page exists. |
| robots.txt and terms checked (5 Dec 2026) | `www.eskom.co.za/robots.txt` HTTP 200: Disallow `/wp-admin/`, `/xmlrpc.php`, `/readme.html`, `/license.txt` for `*`. `tenderbulletin.eskom.co.za/robots.txt` returned an HTML shell, not a robots file. `www.transnet.net/robots.txt` and `www.sanral.co.za/robots.txt` HTTP 404 (no restrictions published). |
| Bot access on the DRAFT site (6 Dec 2026) | `reachable` for `www.eskom.co.za`, `www.transnet.net` and `www.sanral.co.za` (HTTP 200). `no_file_links` for the Eskom tender bulletin and SANRAL pages, which are script shells of 1,878 and 1,606 bytes (checked 5 Dec 2026, re-checked each run). |
| Refresh cadence | Monthly survey until a feed exists. |
| POPIA exposure | Suppliers are mostly juristic; one-person business suppliers are masked under the existing rule. |
| Effort | M (survey), L (any collector). |
| Risk | Unverified and medium. Award data may be absent or by notice only; a gap is reported as a gap. |
| Status | Proposed as a survey of what each host exposes to a plain GET; script-shell pages show `no_file_links` |

#### TW-N4 — National Treasury Division of Revenue Act 2026: municipal infrastructure grant project lists (MIG, WSIG, RBIG)

| Field | Value |
|---|---|
| URL | Gazette No. 55452 of 25 September 2026 (GN 7969; checked, cannot supply the project lists): https://www.gov.za/documents/notices/division-revenue-publication-allocations-25-sep-2026, file https://www.gov.za/sites/default/files/gcis_document/202609/55452gon7969.pdf (application/pdf, 323,574 bytes, 12 pages, re-fetched 6 Dec 2026 04:55, Africa/Johannesburg). Archive workbook that contains the project-list sheets (not fetched while robots.txt is disallowed): https://archive.treasury.gov.za/documents/National%20Budget/2026/2026%20Division%20of%20Revenue%20Bill%20Schedules%20in%20Excel%20format.xlsm (HTTP 200, 4,383,394 bytes when previously retrieved; sheets `MIG and WSIG Breakdown`, `RBIG Project List`, `Schedule 5B`, `Schedule 6B` and one tab per province). |
| What it adds | Would add funded projects by municipality (for the infrastructure grants) that a tender award can be matched to: "was this award for a project the DoRA funded, in this municipality, in this year?" Those project lists are in the Treasury archive workbook, which the bot must not fetch while that host is disallowed, and they are not in Gazette No. 55452. Until a host whose robots.txt returns HTTP 200 and allows the path publishes a complete official copy, the project lists are `not available to the bot`. The cross-link to PublicFunds `DoRA` work (DoRA data-source work) is the same gap. |
| Licence / terms of reuse | Official legislative schedule. Gazette No. 55452 is a narrow adjustments notice, not a publication of the full schedules. The Copyright Act 98 of 1978 section 12(8) removes copyright in official texts of a legislative nature; the source independent checks confirm in review that this applies to a complete official copy when one is fetched, and the bot stores the Treasury site terms text in Initial assessment. |
| Access method | The bot does not fetch the Excel workbook from `archive.treasury.gov.za` while that host's `robots.txt` is disallowed. Government Gazette No. 55452 of 25 September 2026 (GN 7969; https://www.gov.za/documents/notices/division-revenue-publication-allocations-25-sep-2026, file https://www.gov.za/sites/default/files/gcis_document/202609/55452gon7969.pdf, application/pdf, 323,574 bytes, 12 pages, re-fetched 6 Dec 2026 04:55, Africa/Johannesburg, `www.gov.za/robots.txt` allows the path) was read and cannot supply the full DoRA schedules or the MIG, WSIG or RBIG project lists: it is an adjustments notice, not those tables. No other bot-reachable official copy of those tables was found (2026 document pages on `www.treasury.gov.za` redirect to the archive host). Those tables are therefore `not available to the bot`. A complete official copy is fetched only from a host whose `robots.txt` returns HTTP 200 and allows the path. If a workbook is later fetched, it is read with a data-only reader and macros are never executed. No API. |
| robots.txt and terms checked (5 Dec 2026, re-checked 6 Dec 2026 04:42) | `www.treasury.gov.za/robots.txt` HTTP 200, `User-agent: *`, Disallow `/_layouts/`, `/_vti_bin/`, `/_catalogs/` only. `archive.treasury.gov.za/robots.txt` was HTTP 500 on 5 Dec 2026. On 6 Dec 2026 04:42 (Africa/Johannesburg) it redirected to `http://www.treasury.gov.za/default.aspx`, which returned HTTP 500. Under RFC 9309 a 5xx response for `robots.txt` means that host is disallowed. The 2026 document pages on `www.treasury.gov.za` redirect to the archive host, so they are not a separate allowed copy. `www.gov.za/robots.txt` HTTP 200, `User-agent: *`, Disallow only `/core/`, `/profiles/`, admin and README paths: the Gazette path is allowed. |
| Bot access on the DRAFT site (6 Dec 2026) | `robots_disallowed` for the archive workbook and landing-page URLs (`robots.txt` redirected to HTTP 500, 6 Dec 2026 04:42, Africa/Johannesburg). `reachable` for Gazette No. 55452 on gov.za, but that Gazette cannot supply the full schedules or project lists. The site shows both records and the note that those tables are `not available to the bot`. The Excel file is not used while the archive host is disallowed. |
| Refresh cadence | Annual with Gazette amendments (check weekly August to October). |
| POPIA exposure | None. Municipalities, projects and grants only. |
| Effort | M |
| Risk | Medium. Project names are free text and change between bills; matching is `candidate` only, with the municipality code and the year. |
| Status | The full DoRA schedules and project lists are not bot-available (Gazette No. 55452 cannot supply them; the archive workbook is `robots_disallowed` until robots.txt returns HTTP 200 and allows the path) |

## Completeness check (expected universe and row counts)

Per the 26 Nov 2026 lesson, a source is not done until its output is compared with the expected universe, any shortfall is reported rather than dropped, and every published figure carries a per-source citation. Each phase below must ship these checks as a failing gate, not a note.

| Source | Expected universe | Expected rows or counts | Check that must fail the build |
|---|---|---|---|
| TW-N1 | Every award row in the register that names a construction supplier | State `refused`: every award shows `not available to the bot` | The coverage ratio (looked up over eligible awards) is printed as 0 of N with its date; no result is invented where access is refused |
| TW-N2 | Every case on the Commission and Tribunal listings that mentions tendering | Case count from each listing against decisions fetched; no natural-person name in a published extract | Counts printed; a listed case not fetched stays `not fetched`; the build fails if a published extract contains a natural-person name |
| TW-N3 | Eskom, Transnet and SANRAL, each | One row per entity: `awards published`, `bulletin only` or `nothing found`, with the date | All three entities appear; none is silently dropped |
| TW-N4 | Every municipality in the reconciled municipal set (257 is the widely published figure, not read from a primary file here; to be set from the MDB file under shared geography specification) that would appear on `MIG and WSIG Breakdown` or `RBIG Project List` | Not available to the bot today: Gazette No. 55452 cannot supply those project lists, and the archive workbook is `robots_disallowed` | Every eligible line is stored as `not available to the bot` with the site note; no project-list row is invented from the adjustments notice. When a complete official copy is fetched from a host whose robots.txt returns HTTP 200 and allows the path, every municipality code must resolve to the shared key and unresolved lines are listed |

Across the RFC: TenderWatch's existing rule stands that a match on name alone is `candidate`, never a finding, and the register reports the share of awards that carry a CIPC or CSD identifier.

## POPIA

TW-N1 is the high-exposure card: sole proprietors appear in the Register of Contractors. The one-person-business masking rule (PublicFunds supplier-masking change in the sister data repository, applied here) applies: no natural-person contractor name or identifier is published; only juristic names, grade, class and counts. TW-N2 and TW-N3 are juristic; a failing gate rejects a natural-person name in a published extract. TW-N4 holds municipalities, projects and grants; a natural-person name in a free-text project title is a candidate for masking. **POPIA verdict for this RFC text: PASS (no personal information in the file).** The POPIA the assessor's review is required for this pull request and before any phase that touches TW-N1.
 New pages built from these sources inherit the existing site-wide POPIA footers (errors and omissions excepted, a link to the method page, the address `privacy@grokforum.site`, and the promise that confirmed errors will be retracted). An unmasking, or a name published in error, is a confirmed error and is retracted through that address. This RFC does not rely on section 7(2) of POPIA. An implementing pull request must state a lawful basis other than section 7(2) and must not rely on section 7(2). Public office-bearers and official aggregate statistics may be processed, with the masking and minimisation in the cards, on the basis that the source itself made the public-role information public.
## Considered, not proposed

- **CIPC company searches**: paid or login only, as recorded in data-source expansion.
- **Scraping the CIDB search page or bypassing its 403**: not proposed. Nothing else is proposed for CIDB: the site shows the refusal.
- **Gauteng government sites**: `www.gauteng.gov.za/robots.txt` says `User-Agent: *` / `Disallow: /`, so no automated access.
- **Forum and rumour sites about tenders**: not sources.

## Phases (each a separate reviewed pull request and a separate explicit authorisation)

| Phase | Content | New hosts or pins? |
|---|---|---|
| 0 | The bot fetches and stores the terms pages it can reach (URL, date, hash), writes a `bot_access` record and the DRAFT-site notice for every card, and ingests no data; independent checks approve or decline each card from those records; the POPIA independent check reviews masking | None |
| 1 | TW-N4: record the site note that the project lists are not available to the bot; load a complete official copy only from a host whose robots.txt returns HTTP 200 and allows the path, then apply the shared municipal key and a count gate | None until a complete copy is reachable; then pin that file by size and SHA-256 |
| 2 | TW-N2: case list as context rows, `candidate` matches only | `www.compcom.co.za`, `www.comptrib.co.za` |
| 3 | TW-N3 survey result recorded in the register; a collector only after a separate RFC | Depends on survey |
| 4 | TW-N1: the refusal notice only, rechecked each run; no loader unless the state becomes `reachable` and a separate RFC is approved | None |

## Success (for this RFC)

- Every card has a URL, terms line, access method, robots and terms result, cadence, POPIA line, effort and risk.
- Every figure and date quoted here was read from the named source on the probe date, or is marked `to verify`.
- independent checks can reproduce each probe with one request per URL.
- The completeness section names a universe and a count for every proposed source.
- No file other than this RFC and one STATUS row changes.
- No step in any phase needs a person to send, ask, request, export, drop or type a value.
- Typed expected-value files are test fixtures only, compared with values the bot extracted; no person types a published value.

## Decisions applied and what is still open

Applied from the recorded decisions of 6 Dec 2026:

1. **Source order:** best approach, justified in the Source order section (TW-N4, TW-N2, TW-N3, TW-N1).
2. **CIDB:** the refusal (HTTP 403) is shown on the site. No data-sharing request is made.

Still open (a page-design choice, not a data step): should a settled bid-rigging case be shown beside an award for the same company name, as a labelled candidate, or only on a separate page?

## Seen, not touched

- `archive.treasury.gov.za/robots.txt` returned HTTP 500 on 5 Dec 2026 and, on 6 Dec 2026 04:42 (Africa/Johannesburg), redirected to a page that returned HTTP 500; under RFC 9309 that host is disallowed, and the workbook is not fetched. `tenderbulletin.eskom.co.za/robots.txt` returned a script shell on 5 Dec 2026; not interpreted as permission or refusal.
- `registers.cidb.org.za` returns HTTP 403 to a scripted request with an identifying agent (re-checked 6 Dec 2026); no workaround was tried.

## Approval

This RFC grants no push of code, merge, deploy or ingest. The explicit authorisation of 5 Dec 2026 and the decisions of 6 Dec 2026 cover drafting and revising this document only.

| Role | Name | Head approved | Date | Result |
|---|---|---|---|---|
| Author | author | | | |
| the first assessor | independent check | | | |
| the second assessor | independent check | | | |
| POPIA independent check | independent check | | | |
| Change authority | Owner | | | |
