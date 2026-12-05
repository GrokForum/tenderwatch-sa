# CHG-TW-023 — Next data sources for TenderWatch SA: CIDB, bid-rigging outcomes, state-owned entity awards and grant project lists

**Status:** DRAFT (RFC only). Branch `rfc/CHG-TW-023-next-sources`. Draft pull request open for review. Not merged. Merge needs two plain PASS verdicts on the same head and the owner's GO. Where a source can expose a private person, the POPIA reviewer must also pass it.
**Environment:** DEV. Documentation only: this RFC file and one STATUS row. It adds no host, dataset, pin, collector or code, and it changes no built page, workflow, robots file, CNAME or setting. It does not point at a production host, database, mailbox or DNS.
**Pre-change SHA (rollback base):** `9bbd8a05453beeed7b3250fda5b26c24bf18d228` (`origin/main` when this RFC started, 5 Dec 2026 (Africa/Johannesburg)).
**Date:** 5 Dec 2026 (Africa/Johannesburg)
**Repo:** https://github.com/GrokForum/tenderwatch-sa (PUBLIC).
**Owner ask:** owner GO `t1077u`, 5 Dec 2026, relayed by the orchestrator: draft the next data-source RFC for this portal. Standing mandate (2 Dec 2026): the portals keep growing, with new public sources and a complete record, until they cannot grow further.
**Numbering:** `CHG-TW-023` is the next free id on `origin/main` at the pre-change SHA. It is provisional if another open pull request takes the same id first.
**Builds on:** CHG-TW-020 (`docs/rfc/CHG-TW-020.md`) and `docs/SOURCE_REGISTER.md`, which cover the eTenders OCDS bulk and API, the OCP mirror, AGSA, the metro award lists, the MDB and the Municipal Money API. This RFC adds four sources that are not in that register. The RFC lives in `docs/rfc/` because that is this repository's RFC folder.

Rollback is git: close the pull request, or check out the pre-change SHA. Nothing live changes.

## Goal

TenderWatch can only show what is awarded. These four sources add context that makes an award checkable: the winner's licensed grade (CIDB), whether a company has an official collusive-tendering record, what the big state-owned buyers publish outside the municipal portals, and what projects the national grants funded. Two cards are blocked or unverified, and the RFC says so rather than guessing.

## What changes, what stays

- **Changes:** `docs/rfc/CHG-TW-023.md` (this file) and one row in `STATUS.md`.
- **Stays:** every build input, host list, pin, schema, workflow, licence file, `robots.txt` (Disallow all), `noindex`, DRAFT markers and the live site. No source below is wired by this RFC.
- **Gates unchanged:** a new host, dataset or pin each needs a dedicated reviewed change and a named owner GO (it-project: no change without a name).

## How to read the cards

Probe method for every card: HTTPS with TLS verification on, one request per URL, an identifying User-Agent (project name, site URL, privacy contact), `robots.txt` read for the host before any further request, no login, no paywall bypass, no header spoofing. Checked 5 Dec 2026, Africa/Johannesburg. Nothing was downloaded into this repository.

Status vocabulary: `Proposed` (checked as far as the card says, nothing wired); `Blocked / needs access fix` (reachable only with a TLS or WAF problem; verified TLS is never relaxed and no scripted-access block is bypassed); `Unverified` (could not be reached from this network on the probe date; the card says what Phase 0 must do). A card never states a licence it did not read: where terms still have to be quoted, the card says so.

## Summary of proposals

| ID | Source | Adds | Access | Effort | Risk |
|---|---|---|---|---|---|
| TW-N1 | CIDB Register of Contractors and Register of Projects (and published removal notices) | Who is graded to bid, and construction projects registered by clients | Blocked to scripts | L | High |
| TW-N2 | Competition Commission and Competition Tribunal, cartel and bid-rigging outcomes | Official findings of collusive tendering against named companies | HTML and PDF | M | Medium |
| TW-N3 | State-owned entity award notices: Eskom, Transnet, SANRAL | Awards by the biggest buyers that are not in the municipal portals | Survey | M | Unverified and medium |
| TW-N4 | National Treasury Division of Revenue Act 2026: municipal infrastructure grant project lists (MIG, WSIG, RBIG) | Project-level grant lines to link awards to funded projects | Excel | M | Medium |

## Source cards

#### TW-N1 — CIDB Register of Contractors and Register of Projects (and published removal notices)

| Field | Value |
|---|---|
| URL | https://registers.cidb.org.za/ (HTTP 403 to a scripted request; `robots.txt` also HTTP 403). Main site https://www.cidb.org.za/ (HTTP 200, 3,713 byte shell). Guide PDF: https://www.cidb.org.za/wp-content/uploads/2026/05/guide-to-the-cidb-register-of-contractors.pdf (found by search, not fetched) |
| What it adds | Tests an award against the winner's CIDB grade and class of works (a contractor graded below the contract value is a flag, not a finding). The register service has two parts: contractors with grade 1 to 9 and class of works, and projects (public clients must register projects above R200,000; private clients and large state-owned entities above R10 million). These details come from a search-result excerpt of the register's home page and a CIDB guide PDF; the portal itself refused scripted access, so Phase 0 must confirm them on the CIDB site. A secondary practitioner guide also says CIDB publishes dated notices of contractors removed from the register under regulation 30(2); that too is to be confirmed on the CIDB site. |
| Licence / terms of reuse | Not read. The portal refuses scripted requests, and the terms of use were not retrieved. No reuse is assumed. |
| Access method | None that is allowed today. Options for Phase 0: (a) ask CIDB in writing for a data-sharing agreement or a bulk file; (b) use the published removal notices only (documents, not the search tool); (c) manual lookup by a reviewer for a named award, recorded as a citation. Scraping the search and bypassing the 403 are out of scope. |
| robots.txt and terms checked (5 Dec 2026) | `registers.cidb.org.za/robots.txt` HTTP 403 (cannot be read). `www.cidb.org.za/robots.txt` HTTP 200 but not a standard file as returned by script. Treated as: no automated access. |
| Refresh cadence | Contractor register is continuous; removal notices irregular (every few months). |
| POPIA exposure | High. Sole proprietors and one-person businesses appear as registered contractors. Masking plan: the one-person-business rule from CHG-2026-075 (the supplier-masking change in the sister data repository): no natural-person contractor name or registration identifier is published; only juristic names, grade, class and counts. Removal notices name contractors; a natural person is not named. POPIA reviewer's review required. |
| Effort | L (agreement first, then a loader). |
| Risk | High. Access is currently blocked; a grade shown as `lower than the contract value` can be a valid joint-venture or a stale record, so it is a flag with `Established` at most, never an accusation. |
| Status | Blocked / needs access fix (scripted access refused; no workaround attempted) |

#### TW-N2 — Competition Commission and Competition Tribunal, cartel and bid-rigging outcomes

| Field | Value |
|---|---|
| URL | https://www.compcom.co.za/cartels/ (HTTP 200); https://www.comptrib.co.za/cases (HTTP 200) |
| What it adds | The official record of collusive tendering outcomes (consent orders and decisions) against companies. It is context for award concentration: a supplier on an award list that also appears in a settled bid-rigging case is a note for the reader, with the case reference, not a statement about the current award. |
| Licence / terms of reuse | T-OFF. Public decisions and media statements; site terms to be quoted in Phase 0. Until then cite and link. |
| Access method | HTML listings and PDF decisions. No API found. Fetch only the case listing and the individual public decision PDFs. |
| robots.txt and terms checked (5 Dec 2026) | `www.compcom.co.za/robots.txt` HTTP 200, `User-agent: *`, Disallow `/wp-admin/` only. `www.comptrib.co.za/robots.txt` HTTP 200, `User-agent: *`, Disallow `/admin/` and `/login/`. Paths needed are allowed. |
| Refresh cadence | Event driven. Check weekly. |
| POPIA exposure | Companies only in the usual case. Decisions may name individual managers or witnesses; none is extracted. Cited by case number, date, company and sector. |
| Effort | M |
| Risk | Medium. Matching by company name is weak without a registration number (the existing CIPC finding: awards carry almost no registration numbers). Name matches are `candidate` only. A settlement is not an admission of anything beyond its terms. |
| Status | Proposed (RFC only; not ingested; needs source-reviewer approval and an owner GO per phase) |

#### TW-N3 — State-owned entity award notices: Eskom, Transnet, SANRAL

| Field | Value |
|---|---|
| URL | https://tenderbulletin.eskom.co.za/ (HTTP 200, 1,878 byte shell); https://www.eskom.co.za/procurement/ (HTTP 200); https://www.transnet.net/ (HTTP 200); https://www.sanral.co.za/ (HTTP 200, 1,606 byte shell) |
| What it adds | Eskom, Transnet and SANRAL award some of the largest contracts in the country; many appear in eTenders only partly or not at all. A survey of what each publishes (awards, a tender bulletin, or nothing) tells TenderWatch where its universe has holes. |
| Licence / terms of reuse | Not read for any of the three. Phase 0 reads each terms page before any collector is designed. |
| Access method | Survey only. Two hosts return script shells; Eskom's tender bulletin is a script front end. No collector is proposed until a stable, allowed file or page exists. |
| robots.txt and terms checked (5 Dec 2026) | `www.eskom.co.za/robots.txt` HTTP 200: Disallow `/wp-admin/`, `/xmlrpc.php`, `/readme.html`, `/license.txt` for `*`. `tenderbulletin.eskom.co.za/robots.txt` returned an HTML shell, not a robots file. `www.transnet.net/robots.txt` and `www.sanral.co.za/robots.txt` HTTP 404 (no restrictions published). |
| Refresh cadence | Monthly survey until a feed exists. |
| POPIA exposure | Suppliers are mostly juristic; one-person business suppliers are masked under the existing rule. |
| Effort | M (survey), L (any collector). |
| Risk | Unverified and medium. Award data may be absent or by notice only; a gap is reported as a gap. |
| Status | Unverified (shell pages; Phase 0 surveys what each host publishes) |

#### TW-N4 — National Treasury Division of Revenue Act 2026: municipal infrastructure grant project lists (MIG, WSIG, RBIG)

| Field | Value |
|---|---|
| URL | https://archive.treasury.gov.za/documents/National%20Budget/2026/2026%20Division%20of%20Revenue%20Bill%20Schedules%20in%20Excel%20format.xlsm (HTTP 200, 4,383,394 bytes). The workbook has sheets `MIG and WSIG Breakdown`, `RBIG Project List`, `Schedule 5B`, `Schedule 6B` and one tab per province. The 2026 allocations were also published in the Government Gazette (https://www.gov.za/documents/notices/division-revenue-publication-allocations-25-sep-2026) |
| What it adds | Funded projects by municipality (for the infrastructure grants) that a tender award can be matched to: "was this award for a project the DoRA funded, in this municipality, in this year?" The cross-link to PublicFunds `DoRA` work (CHG-2026-090) uses the same file; TenderWatch reads only the project lists. |
| Licence / terms of reuse | Official legislative schedule (also Gazette-published). The Copyright Act 98 of 1978 section 12(8) removes copyright in official texts of a legislative nature; the reviewer must confirm that this applies to the workbook, and the Treasury site terms must be quoted in Phase 0. |
| Access method | Direct file download of the Excel workbook. No API. |
| robots.txt and terms checked (5 Dec 2026) | `www.treasury.gov.za/robots.txt` HTTP 200, `User-agent: *`, Disallow `/_layouts/`, `/_vti_bin/`, `/_catalogs/` only. `archive.treasury.gov.za/robots.txt` returned HTTP 500 on 5 Dec 2026 (not readable); the file is a plain public document link. |
| Refresh cadence | Annual with Gazette amendments (check weekly August to October). |
| POPIA exposure | None. Municipalities, projects and grants only. |
| Effort | M |
| Risk | Medium. Project names are free text and change between bills; matching is `candidate` only, with the municipality code and the year. |
| Status | Proposed (RFC only; not ingested; needs source-reviewer approval and an owner GO per phase) |

## Completeness check (expected universe and row counts)

Per the 26 Nov 2026 lesson, a source is not done until its output is compared with the expected universe, any shortfall is reported rather than dropped, and every published figure carries a per-source citation. Each phase below must ship these checks as a failing gate, not a note.

| Source | Expected universe | Expected rows or counts | Check that must fail the build |
|---|---|---|---|
| TW-N1 | Every award row in the register that names a construction supplier | A lookup result or `not looked up` per award | The coverage ratio (looked up over eligible awards) is printed with its date; no result is invented where access is blocked |
| TW-N2 | Every case on the Commission and Tribunal listings that mentions tendering | Case count from each listing against decisions fetched | Counts printed; a listed case not fetched stays `not fetched` |
| TW-N3 | Eskom, Transnet and SANRAL, each | One row per entity: `awards published`, `bulletin only` or `nothing found`, with the date | All three entities appear; none is silently dropped |
| TW-N4 | Every municipality in the reconciled municipal set (257 is the widely published figure, not read from a primary file here; to be set from the MDB file under RFC-WD-004) that appears on `MIG and WSIG Breakdown` or `RBIG Project List` | One row per grant line | Every municipality code resolves to the shared key; unresolved lines are listed |

Across the RFC: TenderWatch's existing rule stands that a match on name alone is `candidate`, never a finding, and the register reports the share of awards that carry a CIPC or CSD identifier.

## POPIA

TW-N1 is the high-exposure card: sole proprietors appear in the Register of Contractors. The one-person-business masking rule (CHG-2026-075 in the sister data repository, applied here) applies: no natural-person contractor name or identifier is published; only juristic names, grade, class and counts. TW-N2 and TW-N3 are juristic. TW-N4 holds no personal data. **POPIA verdict for this RFC text: PASS (no personal information in the file).** The POPIA reviewer's review is required for this pull request and before any phase that touches TW-N1.

## Considered, not proposed

- **CIPC company searches**: paid or login only, as recorded in CHG-TW-020.
- **Scraping the CIDB search page or bypassing its 403**: not proposed. Only an agreement, notices, or a reviewer's manual lookup.
- **Gauteng government sites**: `www.gauteng.gov.za/robots.txt` says `User-Agent: *` / `Disallow: /`, so no automated access.
- **Forum and rumour sites about tenders**: not sources.

## Phases (each a separate reviewed pull request and a separate named owner GO)

| Phase | Content | New hosts or pins? |
|---|---|---|
| 0 | Quote Treasury, Commission and Tribunal terms; write to CIDB; read the SOE terms pages; The POPIA reviewer reviews masking; approve or decline each card | None |
| 1 | TW-N4: grant project list extract with the shared municipal key and a count gate | Pin the workbook by size and SHA-256; archive host |
| 2 | TW-N2: case list as context rows, `candidate` matches only | `www.compcom.co.za`, `www.comptrib.co.za` |
| 3 | TW-N3 survey result recorded in the register; a collector only after a separate RFC | Depends on survey |
| 4 | TW-N1 only after CIDB replies; POPIA review first | Depends on agreement |

## Success (for this RFC)

- Every card has a URL, terms line, access method, robots and terms result, cadence, POPIA line, effort and risk.
- Every figure and date quoted here was read from the named source on the probe date, or is marked `to verify`.
- Reviewers can reproduce each probe with one request per URL.
- The completeness section names a universe and a count for every proposed source.
- No file other than this RFC and one STATUS row changes.

## Open questions for the owner

1. Approve or decline each of TW-N1 to TW-N4 and the order (proposed: TW-N4, TW-N2, TW-N3, TW-N1).
2. May a written data-sharing request go to CIDB? (This RFC does not send it; a request needs your GO and a named sender.)
3. Should a settled bid-rigging case be shown beside an award for the same company name, as a labelled candidate, or only on a separate page?

## Seen, not touched

- `archive.treasury.gov.za/robots.txt` returned HTTP 500 and `tenderbulletin.eskom.co.za/robots.txt` returned a script shell on 5 Dec 2026; neither was interpreted as permission or refusal.
- `registers.cidb.org.za` returns HTTP 403 to a scripted request with an identifying agent; no workaround was tried.

## Approval

This RFC grants no push of code, merge, deploy or ingest. The owner's GO of 5 Dec 2026 covers drafting only.

| Role | Name | Head approved | Date | Result |
|---|---|---|---|---|
| Author | author bot | | | |
| Reviewer A | reviewer | | | |
| Reviewer B | reviewer | | | |
| POPIA reviewer | reviewer | | | |
| Change authority | Owner | | | |
