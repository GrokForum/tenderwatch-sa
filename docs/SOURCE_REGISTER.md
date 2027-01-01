# SOURCE REGISTER — TenderWatch SA

**Status:** living register, started 3 Dec 2026 under data-source expansion. Records only. Push, opening a pull request, merge and publish stay gated with explicit authorisation naming the exact head. `publish_enabled` stays false.

**Relationship to `SOURCES.md`:** `SOURCES.md` is the 17 Nov 2026 feasibility survey (do public award sources already carry a CIPC or CSD number?). This file is the complete source register for expansion. It does not rewrite that survey. Where a later check updates a fact, this file says so and keeps the label honest.

**Survey pass for this file:** 3 Dec 2026, Africa/Johannesburg (SAST). Light, polite checks of official landing pages and `robots.txt` only. No logins, no paywalls, no bulk crawl, no CIPC or CSD account, no certificate pinning, and no award-file corpus saved in this repository.

Times below are in SAST unless a source timestamp carries its own zone, in which case it is converted.

## 1. Rules that apply to every source

* Only free, publicly visible data. No CIPC login and no paywalled or login-gated source without the owner's explicit authorisation. Manual lookups are not a pipeline.
* Respect site terms and robots. Link rather than scrape where terms forbid. Paths that robots disallow are not fetched.
* Fact labels: **Confirmed**, **Reported, Unconfirmed**, **Alleged**, **Disputed**, **Unknown**. "Reported, Unconfirmed" is one label (registration-number matching §13.7). **Alleged** and **Disputed** are reserved; nothing in this register uses them yet.
* A company and an award are matched only when at least two details agree (initial source survey §5). Typical pairs: organisation name and CIPC registration number; organisation name and CSD number (`MAAA…`); or name and a shared tender / TTS / OCID reference. A name alone is not enough.
* A CIPC registration number encodes the **registration year only, not the month**. A CSD number does not encode a year. The year is a neutral indicator, never an accusation.
* Only **Confirmed** registration years are published, each with its label. Reported, Unconfirmed years stay internal until confirmed (registration-number matching §13.6 B).
* POPIA: never publish ID numbers, home addresses, personal phones or emails, family or health details, or director-level personal data; never dox. The only contact address this project names is `privacy@grokforum.site`.
* Official-source material stays under the source's own terms and is not relicensed by this repository (`LICENSE-DATA`).

## 2. Ingest postures

| Posture | Meaning |
|---|---|
| In use | Already ingested in this repository under a named RFC, in DEV, subject to existing gates. |
| Available, not wired | Public, allowed in principle, not yet connected here. A later RFC would implement it. |
| Link and cite | Cite the official URL (and acknowledgement if required). Do not copy the file into a public register unless a later decision says otherwise. |
| Corroboration only | Not an award feed. May support an indicator or fact label when the two-detail rule holds. |
| Surveyed, no collector | Public listing confirmed or rechecked; terms, TLS or field coverage still block or defer a collector. |
| Blocked (terms) | Site terms do not allow reuse on a public register. Linking may still be allowed. |
| Blocked (TLS) | Certificate verification failed from this environment. Verification is never switched off. |
| Out of scope | Login, paywall, or otherwise excluded unless the owner names an authorisation. |
| Unused (recorded decision) | A later recorded decision left the source unused. |

## 3. Register (summary)

| ID | Source | Official entry URL | Format | Identifiers | Ingest posture | Last checked | Notes |
|---|---|---|---|---|---|---|---|
| SR-OCDS-BULK | National Treasury / OCPO eTenders OCDS monthly bulk | https://data.etenders.gov.za/Home/ReleasesFiles | OCDS 1.1 JSON, CSV, XLSX | Supplier name; CIPC almost never; CSD almost never as a field | Available, not wired (official monthly files). The pinned OCP compilation is **in use**. | 3 Dec 2026 (landing page and earlier measurements) | Licence wording unresolved (CC BY 4.0 / PDDL / LearnMore). Attribute and link to the source. |
| SR-OCDS-API | eTenders OCDS JSON API | https://ocds-api.etenders.gov.za/swagger/v1/swagger.json | JSON REST | As bulk | Available, not wired; known HTTP 500 / timeouts | 3 Dec 2026 (`robots.txt` 404); API behaviour from `SOURCES.md` (17 Nov 2026) | Delta source only; not a replacement for the pinned bulk file. |
| SR-OCDS-OCP | OCP Data Registry publication 143 | https://data.open-contracting.org/en/publication/143 | `full.jsonl.gz` and yearly extracts | As bulk. Measured: 0 CIPC on 9,551 winners | **In use** (pinned file; initial source survey, additional buyers) | 3 Dec 2026 (publication page); corpus pin 20 Sep 2026 | `robots.txt` allows all paths. Re-pin in a later change when the publisher refreshes the file. |
| SR-ETENDERS-UI | eTenders "Awarded" tab | https://www.etenders.gov.za/Home/opportunities?id=2 | HTML (JavaScript table) | Unknown (table body not retrieved 17 Nov 2026) | Link and cite (bulk OCDS is the sanctioned route) | 17 Nov 2026 | Not re-opened 3 Dec 2026. |
| SR-AGSA-PFMA | AGSA PFMA general report and annexures | https://www.agsa.co.za/reports and the 2024-25 report PDF cited in data-source expansion §8.2 | PDF; Excel annexures for some years | Auditee (organ of state), UIF&W amounts; supplier or tender reference only if the document names them | Corroboration only | 3 Dec 2026 (news page and microsite); Excel status for 2024-25 still Unknown | Not an award feed. Link to the auditee, never to a private person. Terms of reuse: Unknown. |
| SR-AGSA-MFMA | AGSA MFMA general report and annexures | https://mfma-2025.agsa.co.za/ | HTML microsite, PDF; Excel in earlier years | As PFMA, for municipalities and municipal entities | Corroboration only | 3 Dec 2026 | `robots.txt` allows all paths. 2024-25 annexures listed as Annexures 1–5; format of each file not re-downloaded here. |
| SR-COCT | City of Cape Town monthly award registers | https://www.capetown.gov.za/work-and-business/doing-business-with-the-city/tenders-rfqs-and-supply/tenders-awarded/ | Monthly PDF | Vendor name, decision date, tender refs; 0 CIPC and 0 CSD in the 2026 PDFs held | **In use** as the second source for Cape Town rows (supplier legal-form classification), under the current registration-number matching rule | `robots.txt` rechecked 3 Dec 2026 (`Allow: /`); terms and rule as registration-number matching | Publish City facts cited to the City document; PDFs never committed. See §5.1. |
| SR-JHB | City of Johannesburg awarded tenders and adjudication notices | https://joburg.org.za/work_/Pages/Work%20in%20Joburg/Tenders%20and%20Quotations/Tenders-and-Quotations.aspx | SharePoint HTML; monthly award PDFs under `/work_/Documents/` | Supplier name: yes in award PDFs (expected). CIPC: Reported, Unconfirmed (not measured here). CSD: Unknown | Surveyed, no collector | 3 Dec 2026 (`robots.txt` 404); listing recorded 17 Nov 2026 | Terms of reuse not opened: Unknown. TLS was not the blocking issue in additional buyers (Johannesburg was not in that TLS list). |
| SR-TSH | City of Tshwane awarded tenders | https://www.tshwane.gov.za/?page_id=16229 | XLSX and DOCX (additional buyers); quarterly files listed on the City page | Unknown in this repository (files not fetched) | Blocked (TLS) | 3 Dec 2026 (TLS failure reconfirmed) | Q-011-3: wait and log; do not pin in this change. Do not bypass HTTP 403. |
| SR-ETH-MUNI | eThekwini municipal award lists | https://www.durban.gov.za/pages/government/documents?d=Tenders%2FAwarded+Tenders and https://ethekwinisupplierportal.durban.gov.za/ | Monthly PDFs (additional buyers); portal HTML | Unknown for municipal files (not fetched while TLS fails) | Blocked (TLS) for `www.durban.gov.za`; portal `robots.txt` 404; login requirement for awarded lists Unknown | 3 Dec 2026 | eThekwini **OCDS** rows are in use in eThekwini and Mangaung coverage (SR-ETH-OCDS). |
| SR-ETH-OCDS | eThekwini awards in eTenders OCDS | same as SR-OCDS-OCP, buyer filter | OCDS 1.1 | Name without legal-form suffix in eThekwini and Mangaung coverage measurements; year Unknown | **In use** (additional buyers eThekwini and Mangaung coverage) | 20 Nov 2026 measurements | 80 rows in the eThekwini and Mangaung coverage DEV count. |
| SR-MAN-OCDS | Mangaung awards in eTenders OCDS | same as SR-OCDS-OCP, buyer filter | OCDS 1.1 | As eThekwini OCDS | **In use** (additional buyers eThekwini and Mangaung coverage) | 20 Nov 2026 measurements | 58 rows in the eThekwini and Mangaung coverage DEV count. |
| SR-MAN-MUNI | Mangaung municipal award lists | https://www.mangaung.co.za/ | Monthly PDFs (not fetched) | n/a | **Unused (recorded decision Q-011-4)**; also blocked (terms) | Terms read 20 Nov 2026 | Linking to municipal pages remains allowed; no collector. |
| SR-MDB | Municipal Demarcation Board geography | https://dataportal-mdb-sa.opendata.arcgis.com/ | Open-data municipality and boundary datasets | Municipal codes; used with Municipal Money `municipality.demarcation_code` | Available, not wired (cross-link key only) | 3 Dec 2026 (`robots.txt` read) | See §6. Official `www.demarcation.org.za` was not confirmed from this environment (TLS failure and a later HTTP 500 on a fetch). |
| SR-MM-API | National Treasury Municipal Money API | https://municipaldata.treasury.gov.za/api/cubes and https://municipaldata.treasury.gov.za/docs | JSON / CSV cubes | Demarcation codes; UIF&W at municipality level (not an award feed) | Available, not wired here; already used by PublicFunds SA | 3 Dec 2026 (docs page opened) | Geography and municipal finance corroboration, not a tender register. The municipal-officials cube is out of scope (personal information). |
| SR-CSD | National Treasury Central Supplier Database (public pages) | https://secure.csd.gov.za/ | HTML application | Restricted-supplier report may carry identifiers; full supplier search is for organs of state | Out of scope as a bulk source (registration-number matching S5) | 17 Nov 2026 | Terms restrict disclosure of supplier information by institutional users. Not a year source. |
| SR-RSR | OCPO Register of Restricted Suppliers | https://ocpo.treasury.gov.za/ | Public PDF / report | CIPC numbers for barred suppliers | Corroboration only (barred-and-awarded check); already in PublicFunds SA | 17 Nov 2026 | Not an awards file. Raw report can contain SA ID numbers for natural persons: never publish those. |
| SR-CIPC | CIPC company register | https://www.cipc.co.za/ | Login / paid search | Registration number, date, status (owner lookup only) | Out of scope for automation. Owner manual lookups only (registration-number matching §4) | 17 Nov 2026 | Never scrape. Terms restrict automated search and reuse. |
| SR-GAZ | Government Gazette / GPW | https://www.gov.za/documents?category=government-gazette ; https://www.gpwonline.co.za/ | HTML, PDFs | Unknown (no award gazette sample opened in the survey) | Link and cite; possible later corroboration | 17 Nov 2026 | Not a primary metro ingest. |
| SR-EKU | Ekurhuleni bids awarded | (municipal site; see additional buyers §7) | HTML tables | Unknown | Blocked (TLS), not in the starting set | 20 Nov 2026 | Later RFC, after TLS verifies and terms are read. |
| SR-BUF | Buffalo City awarded tenders | (municipal site; see additional buyers §7) | PDFs | Unknown | Survey later; 0 eTenders awards in that pass | 20 Nov 2026 | Not probed in additional buyers. |
| SR-WCPT | Western Cape provincial awarded tenders | https://www.westerncape.gov.za/tenders | HTML (destination was HTTP 404 on 17 Nov 2026) | Unknown | Survey later | 17 Nov 2026 | Provincial departments also appear as OCDS buyers. |

## 4. National Treasury / OCPO OCDS

### 4.1 What it is

The Office of the Chief Procurement Officer publishes procurement plans, tenders, awards and contracts that organs of state share with National Treasury, as OCDS 1.1, on the Transparency Portal. It is not a complete record of all South African procurement: municipal governments and state-owned entities are included only where they share data (LearnMore publication policy, recorded in `SOURCES.md` and still described on the OCP publication page on 3 Dec 2026).

### 4.2 URLs and access

| Role | URL | Notes |
|---|---|---|
| Transparency Portal | https://data.etenders.gov.za/ | Public, no login for data and downloads. Official and supplier logins on the portal are not used. |
| Monthly bulk listing | https://data.etenders.gov.za/Home/ReleasesFiles | JSON, CSV and XLSX monthly files. Opened 17 Nov 2026 (then Jan 2024–Jul 2026). Not re-downloaded 3 Dec 2026. |
| Publication policy | https://data.etenders.gov.za/Home/LearnMore | Reuse and republishing with a link to the original source. Controlling licence versus the homepage CC BY 4.0 notice and the OCP PDDL listing remains **Unknown**. |
| OCDS API spec | https://ocds-api.etenders.gov.za/swagger/v1/swagger.json | Opened 17 Nov 2026. |
| OCP mirror | https://data.open-contracting.org/en/publication/143 | Rechecked 3 Dec 2026: data range Feb 2017–Sep 2026; last retrieved 20 Sep 2026; licence PDDL; OCID prefix `ocds-9t57fa`. |
| eTenders portal | https://www.etenders.gov.za/ | Awarded tab is not the sanctioned bulk route. |

`robots.txt`: `data.open-contracting.org` allows all paths (rechecked 3 Dec 2026). `data.etenders.gov.za`, `ocds-api.etenders.gov.za` and `www.etenders.gov.za` returned HTTP 404 for `robots.txt` (rechecked 3 Dec 2026).

### 4.3 Fields that matter for TenderWatch SA

Measured on the pinned OCP compilation (9,551 award–supplier rows; `SOURCES.md`, additional buyers):

* Supplier organisation name: yes (structured).
* Buyer name: yes.
* Award or usable date: usually the release date; `award.date` often empty; `contract.dateSigned` on a minority.
* Award value: usually present; treat 0 and implausible amounts as untrusted (PublicFunds SA practice).
* CIPC registration number on the winner: **0**. The number encodes year only, so the year cannot be derived from this feed.
* CSD (`MAAA…`) as a structured field: almost never. A small number of winner *names* contain a token; tenderer lists contain more, but a tenderer token is not attached to a winner without the two-detail rule.
* Official API schema as surveyed: `Identifier.legalName` only, no `scheme` or `id`.

Initial two-metro coverage national rows (eThekwini and Mangaung from this feed) therefore show `Year: Unknown` and, in the DEV measurement, names without legal-form suffixes.

### 4.4 Ingest posture

Keep using the pinned publication-143 file already recorded in `config/chg-tw-001-dev.json` and `config/national.json`. Do not start a second eTenders ingest in this repository. Official monthly files and the API may be wired later, under their own RFC, as a refresh or delta path, with the same pin, hash and licence discipline. The API is not reliable enough to be the primary source.

## 5. Provincial and metro portals

### 5.1 City of Cape Town (current registration-number matching rule)

Follow the **current** rule in registration-number matching §13.2, not the superseded §13.1 link-only rule.

The owner's answer of 17 Nov 2026 21:51 SAST, received through an intermediary ("Public data is public data, act accordingly"), replaced City option (i). City of Cape Town register facts **may be published**, each **cited to the City document** it comes from. Links to those documents go into the public output. The site stays labelled DRAFT. Award-register PDFs may be downloaded and read in DEV after a robots check (`User-agent: *` / `Allow: /`, rechecked 3 Dec 2026) and are never committed. The City's website terms still restrict redistribution without express written permission; the it was decided to publish anyway; the permission letter remains drafted for the owner to send. Nothing is published under data-source expansion.

Cape Town rows in the register come from the supplier legal-form classification export, which already uses the City register as a second source. National staging excludes this buyer so the same awards are not also taken from eTenders alone.

Measured field coverage (nine 2026 monthly PDFs in the earlier DEV work): vendor name, tender and decision references, date of decision; no CIPC and no CSD numbers. Value columns are inconsistent across months.

### 5.2 City of Johannesburg

Starting metro for this expansion, alongside Tshwane and eThekwini. Official listing page as recorded on 17 Nov 2026: `https://joburg.org.za/work_/Pages/Work%20in%20Joburg/Tenders%20and%20Quotations/Tenders-and-Quotations.aspx`. Awarded-tender PDFs are published on the same host under `/work_/Documents/`. Public adjudication notices are listed on the same tenders section; they are meeting notices, not a complete award register, and may contain official contact details that must not be stored or published.

`robots.txt` on `joburg.org.za` and `www.joburg.org.za`: HTTP 404 on 3 Dec 2026. Website terms and copyright for reuse of the award lists: **Unknown** (a complete terms page was not opened in this pass). Verification before any collector: open the terms or copyright page, record the reuse rule, and only then choose link-and-cite or a DEV parser that publishes facts cited to the City document.

CIPC numbers in Johannesburg award PDFs: **Reported, Unconfirmed**. Public indexes of official 2026 awarded-tender PDFs suggest some files print a CIPC-shaped identifier next to the contracted service provider. That suggestion was not measured in this repository, and no supplier name or number is recorded here. If confirmed under a later robots- and terms-respecting pass, a CIPC number printed next to the winner in the award document would be a second detail under initial source survey §5, and the year derived from it would still take the Confirmed versus Reported, Unconfirmed label rules in registration-number matching.

Ingest posture: surveyed, no collector in this change.

### 5.3 City of Tshwane

Official awarded-tenders page: `https://www.tshwane.gov.za/?page_id=16229`. The page lists quarterly award files, including a 2026/27 first-quarter file (as reported on the City's site). Additional buyers recorded XLSX and DOCX formats, TLS certificate failure, and HTTP 403 on bare requests. From this environment on 3 Dec 2026, TLS certificate verification still failed (`unable to get local issuer certificate`).

Q-011-3 (26 Nov 2026): wait and keep logging; pin a certificate per host only if still failing after two weeks from 20 Nov 2026 (that date is 4 Dec 2026). This register does not pin a certificate, does not switch verification off, and does not use a browser-like user agent to get past a 403.

Field coverage, CIPC/CSD presence, and terms of reuse: **Unknown** until a TLS-verified, terms-respecting fetch is possible. Ingest posture: blocked (TLS); no collector.

### 5.4 eThekwini Municipality

Two official surfaces:

* Corporate document listing: `https://www.durban.gov.za/pages/government/documents?d=Tenders%2FAwarded+Tenders` (monthly PDFs in additional buyers). `www.durban.gov.za` still failed TLS certificate verification on 3 Dec 2026. Same Q-011-3 rule as Tshwane.
* Supplier portal: `https://ethekwinisupplierportal.durban.gov.za/` (home page is public; `robots.txt` HTTP 404 on 3 Dec 2026). Whether "Awarded Tenders" is visible without a supplier-portal login is **Unknown**. A login-gated list is out of scope without an explicit authorisation.

Additional buyers already stages eThekwini awards from eTenders OCDS (80 rows in the eThekwini and Mangaung coverage DEV count; names without suffixes; year Unknown). A municipal list would only be a second source, after TLS verifies and terms allow, using the two-detail rule.

Ingest posture: OCDS rows in use; municipal lists blocked on TLS; no municipal collector.

### 5.5 Mangaung Metropolitan Municipality

Decision Q-011-4 (26 Nov 2026): leave Mangaung's own lists unused. The terms read on 20 Nov 2026 at `https://www.mangaung.co.za/Privacy/` forbid redistribution and reproduction of site content except personal, non-commercial local copies (and copies to individual third parties for their personal use, with acknowledgement). A public register that reproduces award-list content is redistribution without express written permission. Linking to the municipality's pages remains allowed. No collector was built; none is proposed here.

Mangaung rows from eTenders OCDS remain in eThekwini and Mangaung coverage (58 rows in the DEV count).

### 5.6 Recorded, not in the starting set

Ekurhuleni (TLS failure), Buffalo City (not probed; no eTenders awards in that pass), and the Western Cape provincial awarded-tenders URL (HTTP 404 on 17 Nov 2026) stay on the later list. Each would need its own terms and robots check.

## 6. AGSA MFMA and PFMA irregular-expenditure tables

AGSA general reports are official public audit outcomes and annexures, not a complete award feed. TenderWatch SA may later use them as corroboration (registration-number matching indicator I6; `docs/LATER.md`: findings linked to the department, never to a private person).

**MFMA (local government).** Microsite for 2024-25: `https://mfma-2025.agsa.co.za/` (opened 3 Dec 2026). `robots.txt`: `User-agent: *` / `Disallow:` (empty). The site lists Annexure 1 (audit outcomes, qualification areas, compliance, unauthorised, irregular, and fruitless and wasteful expenditure), Annexure 2 (financial health, SCM findings, root causes), Annexure 3 (five-year opinions), Annexure 4 (key controls), and Annexure 5 (consultant costs). Files were not downloaded in this pass.

**PFMA (national and provincial).** AGSA news of 26 Mar 2026 records the tabling of the 2024-25 PFMA general report. A public interactive PDF is published under `https://www.agsa.co.za/storage/app/media/reporting/pfma/`. `www.agsa.co.za/robots.txt` returned HTTP 404 on 3 Dec 2026. Annexure Excel links for 2024-25 were not confirmed in this pass (**Unknown**). PublicFunds SA, at its last recorded check, had official Excel Annexures 1 and 3 for **2023-24** only, treated 2024-25 MFMA annexures as PDF only, and did not find PFMA 2024-25 Excel links. That status should be re-checked from each report site's own annexure links before any load.

**What the tables contain (as recorded by PublicFunds SA for the 2023-24 Excel annexures, Reported, Unconfirmed here until re-opened):** auditee name, audit group, province, opinion, and unauthorised, irregular, and fruitless and wasteful amounts at auditee level. Amounts in those workbooks were in R million despite an "Amount R" header. They are not a supplier award register. Material irregularities are not in those annexures.

**Fact-label and wording discipline.** An AGSA figure is **Confirmed** only as a fact about what that report or annexure states, cited to the official file and page or row. It is not a finding of theft, corruption or guilt. Irregular expenditure means a prescribed process was not followed. A link to a TenderWatch SA award is made only if the AGSA text names the tender or contract and the two-detail rule holds; otherwise the AGSA fact stays at auditee (buyer) level. Named officials are not shown next to outcomes. Right of reply stays draft-only; the owner sends it.

**Terms.** AGSA copyright and website reuse terms: **Unknown** (not fully read in this pass). No AGSA collector is added in this repository until a later RFC records terms, format and a pin, and, if anything would be published, completes a legal-review checklist in the same spirit as PublicFunds SA's draft checklist.

**Cross-project.** PublicFunds SA already ingests AGSA annexures into auditee-level warehouse tables and already uses Municipal Money UIF&W. TenderWatch SA should not rebuild that ingest. A later change may depend on, or cite, those official files.

## 7. Cross-link readiness (PublicFunds SA and PoliticianWatch SA)

### 7.1 Geography key (MDB)

The shared geography key for a municipal buyer is the Municipal Demarcation Board municipal code, the same family of codes National Treasury publishes on the Municipal Money API as `municipality.demarcation_code` (examples used in that API: CPT, JHB, TSH, ETH, MAN). Official MDB datasets are listed on `https://dataportal-mdb-sa.opendata.arcgis.com/`. `robots.txt` (3 Dec 2026) allows dataset collection with `Crawl-delay: 60` and disallows administrative, session, group, people and similar portal routes (including a route of that host named workspace); those disallowed paths are not fetched.

PublicFunds SA already models `gov_body` with a `demarcation_code` and a geography dimension, and already loads the Municipal Money municipalities and demarcation-changes cubes. PoliticianWatch SA uses official ward identifiers in the same geography family (municipality code plus ward number) for elected seats.

TenderWatch SA should store the buyer's MDB code when the buyer is a municipality, so a later join to PublicFunds SA (auditee, UIF&W, budget) and to PoliticianWatch SA (council geography) is possible. The join is the **place and the organ of state**, not a person. Demarcation changes over time must follow the official change tables; a code is not assumed stable across boundary reforms.

The official MDB corporate homepage was not confirmed from this environment on 3 Dec 2026 (certificate verification failed, and a subsequent fetch returned HTTP 500). The open-data portal above is the dataset entry used here. Exact attribute names in each 2026 MDB layer (beyond the Municipal Money field already named) are **TBD**: open the chosen dataset's data dictionary in a later change, with the crawl delay respected.

### 7.2 Supplier identifiers

| Key | When it may be used | Label and limits |
|---|---|---|
| CIPC registration number `YYYY/NNNNNN/NN` | Printed in a free public document tied to the award, or from an owner lookup (three fields only: number, registration date, status) | Year only, not month. Confirmed on the award only when registration-number matching §5 holds. Never from a CIPC scrape or login by the bot. |
| CSD number `MAAA…` | Printed as a public field tied to the winner, with an agreeing name | One detail, not a year. Name and CSD together can confirm identity. CSD portals are not a public bulk source. |
| Normalised organisation name | Always recorded; never a sole join key across buyers or across projects | With the buyer only, a name may support a Reported, Unconfirmed link, as already used for some City rows. |

PublicFunds SA matches restricted suppliers on registration number first, then normalised name, and treats CSD numbers and directors as not public (ADR-0006). TenderWatch SA should use the same order and the same conservative bias: under-match rather than over-match.

### 7.3 What is not a cross-link

* A PublicFunds SA irregular-expenditure total at a municipality is not, by itself, a fact about any supplier.
* A PoliticianWatch SA profile of an elected representative is not attached to a tender winner.
* Director, member, or beneficial-owner names are never stored or published.
* One-person and personal-looking names stay masked under local privacy holds, one-person business-name masking and registration-number matching §13.2.

## 8. Verification log (3 Dec 2026, SAST)

| Check | Result |
|---|---|
| `origin/main` at start of this change | `81dcc913e6acebdadfa7258ef4eb292b4f6a84ea` |
| OCP publication 143 page | Opened; last retrieved 20 Sep 2026; PDDL; data range Feb 2017–Sep 2026 |
| `robots.txt` on `data.open-contracting.org` | 200, allow all |
| `robots.txt` on `data.etenders.gov.za`, `ocds-api.etenders.gov.za`, `www.etenders.gov.za` | HTTP 404 |
| MFMA 2024-25 microsite and its `robots.txt` | Opened; annexures 1–5 listed; robots allow all |
| AGSA PFMA 2024-25 news page | Opened (dated 26 Mar 2026) |
| `www.agsa.co.za/robots.txt` | HTTP 404 |
| Cape Town `robots.txt` | 200, `Allow: /` |
| Johannesburg `robots.txt` | HTTP 404 on both hosts |
| Tshwane and eThekwini corporate `robots.txt` | TLS certificate verification failed (local issuer) |
| eThekwini supplier-portal `robots.txt` | HTTP 404 |
| MDB open-data `robots.txt` | 200; crawl-delay 60; admin and people paths disallowed |
| MDB corporate homepage | Not confirmed (TLS failure; later HTTP 500) |
| Municipal Money API docs | Opened |
| Award-file corpora, CIPC login, municipal logins | Not used |

## 9. Later implementation (not this change)

Each of the following needs its own RFC, review, and an explicit authorisation on that later head:

* Re-pin OCP publication 143 when the file changes.
* Connect official monthly eTenders files or the API as a refresh path.
* Read Johannesburg terms and, if allowed, a DEV award-PDF parser or a link-and-cite-only posture.
* After the Q-011-3 waiting period, a reviewed decision on Tshwane and eThekwini TLS (still wait, or pin per host; never switch verification off).
* An AGSA annexure load in this repository, or a documented dependency on PublicFunds SA, after terms are read.
* Storing MDB codes on municipal buyers and any cross-register join.
* Q-011-1 eThekwini and Mangaung coverage site publication (429 rows, 3 buyers), already decided as a later site change, not a publish authorisation on this head.

## 10. POPIA check of this file

PASS. No ID numbers, home addresses, personal phones or emails, family or health details, supplier names, or `data/local` contents. The only contact address named is `privacy@grokforum.site`. Organs of state and official publications are named as sources. Indicators, if later built from these sources, remain patterns in the public record, not findings about a person.
