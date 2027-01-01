# Data-source expansion RFC and complete source register

| Field | Value |
|---|---|
| Change | Data-source expansion |
| Type | RFC only (records: a complete source register and the expansion design). No code, no ingest, no data change, no site build and no deploy under this record. |
| Environment | DEV (records only). TEST: the existing test suite in a clean export, which must stay green. PROD: none in this change; `publish_enabled` stays false; `GrokForum/tenderwatch-site` is not touched. |
| Branch | data-source expansion branch, from `origin/main` at `81dcc913e6acebdadfa7258ef4eb292b4f6a84ea`. |
| Rollback reference | `81dcc913e6acebdadfa7258ef4eb292b4f6a84ea`. Revert the merge; no reset, no force push. |
| Author | the author |
| Independent checks | the first assessor and the second assessor |
| Basis | Explicit authorisation of 3 Dec 2026 (received through an intermediary): new data sources must be a complete record. This change is records only. Push, opening a pull request, merge and publish stay gated on a later explicit authorisation that names the exact head. |
| Status | Awaiting review. Push, opening a pull request, merge and publish stay gated with explicit authorisation naming the exact head. `publish_enabled` stays false. |

## 1. Goal

Record a complete, living source register for TenderWatch SA and the design for expanding official public sources, without implementing any new collector, changing any ingest, or publishing anything.

The register must cover, as a complete record:

1. National Treasury / OCPO eTenders OCDS bulk archives and API.
2. Auditor-General of South Africa (AGSA) MFMA and PFMA irregular-expenditure tables.
3. Provincial and metro tender portals, starting with the City of Johannesburg, the City of Tshwane and eThekwini Municipality, with the City of Cape Town handled under the current registration-number matching rule, and with already-decided exclusions (including Mangaung's own lists) left unused.
4. Cross-link readiness to PublicFunds SA and PoliticianWatch SA, using the Municipal Demarcation Board (MDB) geography key and public supplier identifiers, under the existing Confirmed versus Reported, Unconfirmed registration-year rules.

## 2. What changes (exact files)

* `docs/SOURCE_REGISTER.md` (new): the complete source register. It extends, and does not rewrite, the 17 Nov 2026 feasibility survey in `SOURCES.md`. Official-source facts stay under each source's own terms (see `LICENSE-DATA`).
* This RFC.

`STATUS.md` is not edited (feature and RFC pull requests do not add STATUS rows; that is a later docs change).

## 3. What stays

* `publish_enabled` and `push_log` stay false; `GrokForum/tenderwatch-site` is not touched; `CNAME` is not touched; `robots.txt` remains `User-agent: *` / `Disallow: /`.
* No collector, parser, config, site builder, nightly routine or warehouse file is changed.
* No CIPC login, no paywalled or login-gated source, and no certificate pinning.
* Forward-only history after this branch is published: no rebase, no force push.
* Existing decided rules are recorded, not reopened: the two-detail match rule (initial source survey §5); fact labels, including **Reported, Unconfirmed** as one label (registration-number matching §13.7); publication of only Confirmed registration years (registration-number matching §13.6 B); City of Cape Town register facts cited to the City document (registration-number matching §13.2); Mangaung's own lists left unused (additional buyers Q-011-4); TLS verification is never switched off, and hosts that fail it are waited on and logged (additional buyers Q-011-3).

## 4. Success

* The full pytest suite passes in the work tree and in a clean `git archive` export. Counts are recorded in the commit and notes.
* The register covers all four areas in §1, cites official public URLs where verified, and marks anything not opened or not established as **Unknown** or **TBD** with a verification step.
* No committed file contains a box path, an agent name, a private person's personal information, a supplier name, an identity number, or any contact address other than the role address `privacy@grokforum.site`.
* Mutation is not applicable to behaviour (records only). A later implementation change needs its own RFC, tests and an authorisation on that head.

## 5. Rollback

Revert the merge of this branch into `main` (or revert this commit if it is still a single commit on the branch). Pre-change commit: `81dcc913e6acebdadfa7258ef4eb292b4f6a84ea`. The published site is not changed by this RFC.

## 6. POPIA

No private person's personal information, no supplier names, no identity numbers, no personal phones, emails or home addresses, and no `data/local` contents are added. Company and organ-of-state names already present in earlier surveys are not repeated here. The only contact address named is the existing role address `privacy@grokforum.site`. AGSA figures, if used later, are auditee-level (the organ of state), never a private person, and are indicators from the official source, not findings of wrongdoing about a person.

## 7. CIPC registration-number explainer (already on main; not in this change)

The owner-approved explainer is already on `origin/main`. It is not prepared again and is not edited here.

* Landed in commit `45646078782f5bb3d662de9e8fe03186c601265b` (registration-number explainer, pull request #26), which remains an ancestor of `81dcc913e6acebdadfa7258ef4eb292b4f6a84ea`.
* RFC: `docs/rfc/registration-number-explainer.md`.
* Route: `/method/registration-numbers/` (built file `method/registration-numbers/index.html`), linked from the site navigation, the footer, and the Sources and method page.
* Tests and checks: `tests/test_site_build.py` (`test_registration_numbers_page_is_intended_policy` and the expected page set), `tw/check_live.py` page list, and `tw/dq.py` page list.
* The register still has no registration-number column. The page is intended-policy wording, DRAFT, and `noindex, nofollow`, as on every other built page.

## 8. Expansion design (summary)

Detail, URLs, robots, terms, field coverage and ingest posture live in `docs/SOURCE_REGISTER.md`. The design, in short:

### 8.1 National Treasury / OCPO OCDS bulk archives

The sanctioned award feed remains the official eTenders OCDS publication, already used via the pinned Open Contracting Partnership (OCP) publication 143 file (`config/national.json`, additional buyers). Official monthly bulk files (JSON, CSV, XLSX) are listed at `https://data.etenders.gov.za/Home/ReleasesFiles`. The JSON REST API is at `https://ocds-api.etenders.gov.za/` (known instability recorded in `SOURCES.md` and by PublicFunds SA). The OCP mirror (`https://data.open-contracting.org/en/publication/143`) was last retrieved 20 Sep 2026, with data range Feb 2017–Sep 2026, rechecked on the publication page on 3 Dec 2026. `robots.txt` on `data.open-contracting.org` allows all paths; the official eTenders data and API hosts still have no `robots.txt` (HTTP 404, rechecked 3 Dec 2026).

The data model is OCDS 1.1. Structured winner fields include supplier name, buyer, a usable date and usually a value; they do not include a supplier CIPC registration number or a structured CSD (`MAAA…`) field (0 of 9,551 winners had a CIPC number in the pinned corpus; CSD tokens are rare and messy). A CSD number does not encode a registration year. National rows therefore show `Year: Unknown` until a matching second detail arrives from a free public source (additional buyers). Licence wording remains unresolved as between the portal's CC BY 4.0 notice, the OCP mirror's PDDL, and the LearnMore publication policy; attribution and a link to the source stay mandatory. Do not re-ingest eTenders from scratch: reuse or depend on the PublicFunds SA OCDS connector and row shape, as `SOURCES.md` already recommended.

Ingest posture: **in use** (pinned OCP file, City-excluded national staging under additional buyers). Official monthly files and the API remain **available, not newly wired**. Re-pinning publication 143 when the publisher refreshes it is a later change.

### 8.2 AGSA MFMA and PFMA irregular-expenditure tables

AGSA general reports and annexures are public corroborating sources, not a complete award feed (registration-number matching S11; `docs/LATER.md`). Useful later as indicator I6 ("an Auditor-General report or annexure that names the tender reference or contract"), cited with page, never as an accusation, and linked to the auditee (the department, municipality or other organ of state), never to a private person.

Verified on 3 Dec 2026:

* MFMA 2024-25 microsite `https://mfma-2025.agsa.co.za/` is public. `robots.txt` is `User-agent: *` / `Disallow:` (empty). The site lists Annexures 1–5 (audit outcomes and UIF&W; financial health and SCM; five-year opinions; key controls; consultant costs).
* The PFMA 2024-25 general report was tabled (AGSA news, 26 Mar 2026) and a public PDF is at `https://www.agsa.co.za/storage/app/media/reporting/pfma/PFMA-GR-2024-25-Interactive.pdf`. `www.agsa.co.za/robots.txt` returned HTTP 404 (same as the 17 Nov 2026 survey).
* PublicFunds SA already describes official Excel annexures for **2023-24** (MFMA and PFMA Annexures 1 and 3) as auditee-level UIF&W and opinion tables, and records that **2024-25 MFMA annexures were PDF only** and that **PFMA 2024-25 Excel annexures were not linked** from the AGSA site at that project's last recorded check. This pass did not download annexure files. Whether 2024-25 Excel files have since been posted is **Unknown**; verification is to follow each report site's own "Annexures to the report" links and record format, sha256 and field lists in a later change.
* AGSA website copyright and reuse terms were not fully read in this pass: **Unknown**. PublicFunds SA's legal-review checklist for publishing AGSA figures is still a prerequisite before any AGSA-sourced page. Amounts and legal definitions must be shown as the AGSA reports them (irregular expenditure means a process was not followed, not that money was lost or stolen).

Annexures are typically auditee-level (the organ of state and amounts), not a supplier award register. A finding that names a tender reference or contract may be linked to an award only under the two-detail rule. A finding that names only the auditee is a fact about that organ of state, not a supplier link. Material irregularities, if used later, need their own change: they are not a substitute for the annexure tables.

Ingest posture: **corroboration, not an award ingest**. No AGSA collector is added in this repository by this RFC.

### 8.3 Provincial and metro tender portals

**City of Cape Town — current registration-number matching rule (follow this, not the superseded link-only rule).** The §13.1 "link-only" rule (City option (i): cite the City URL and carry no City-derived facts in the public output) was **superseded** by the owner's answer of 17 Nov 2026 21:51 SAST, received through an intermediary: "Public data is public data, act accordingly" (registration-number matching §13.2, Q10/Q11). The current rule is:

* City of Cape Town register facts **may be published**, each **cited to the City document** it comes from, with links to those documents in the public output.
* The public site stays labelled **DRAFT**.
* City award-register PDFs may be read locally in DEV (robots allow `/`; one request at a time) and are **never committed**.
* For the record: the City's website terms still restrict redistribution without express written permission; the it was decided to publish anyway; the permission letter to the City remains drafted for the owner to send. Nothing is published under this RFC.

The City remains the second source for Cape Town rows (supplier legal-form classification export). National staging **excludes** "City of Cape Town" so those rows are not double-ingested from eTenders alone (`config/national.json`).

**City of Johannesburg (starting metro).** Official tenders and quotations listing: `https://joburg.org.za/work_/Pages/Work%20in%20Joburg/Tenders%20and%20Quotations/Tenders-and-Quotations.aspx` (recorded in `SOURCES.md`, 17 Nov 2026). Monthly awarded-tender PDFs are published under paths on `joburg.org.za` (for example under `/work_/Documents/2026-Tenders/`). `robots.txt` on `joburg.org.za` and `www.joburg.org.za` returned HTTP 404 on 3 Dec 2026 (same class of result as 17 Nov 2026). Website terms and copyright for reuse of award lists were **not** opened as a complete terms page in this pass: **Unknown**. Verification before any collector: open the site's terms or copyright page, record whether redistribution of award lists is allowed, and only then decide link-and-cite versus a DEV parser. Public indexes of official awarded-tender PDFs suggest some 2026 files print a CIPC-shaped identifier next to the contracted service provider; that was **not measured in this repository** and is labelled **Reported, Unconfirmed**. No supplier name or number is recorded here. Field coverage, completeness and matching quality remain a verification step. Ingest posture: **surveyed, no collector**.

**City of Tshwane (starting metro).** Official awarded-tenders page: `https://www.tshwane.gov.za/?page_id=16229` (public listing of quarterly award files, including a 2026/27 Q1 file, as reported on the City's site). Format in earlier records: XLSX and DOCX (additional buyers §7). From this environment on 3 Dec 2026, `https://www.tshwane.gov.za/robots.txt` failed TLS certificate verification (`unable to get local issuer certificate`), the same class of failure recorded on 20 Nov 2026. Additional buyers Q-011-3: wait and keep logging; pin a certificate per host only if still failing after two weeks (that waiting period ends 4 Dec 2026). This RFC does not pin a certificate and does not fetch past a TLS failure or an HTTP 403. A browser-like user agent is not used to get past a 403. Ingest posture: **blocked on TLS until a later reviewed decision**; no collector.

**eThekwini Municipality (starting metro).** Official document listing: `https://www.durban.gov.za/pages/government/documents?d=Tenders%2FAwarded+Tenders`. Supplier portal home: `https://ethekwinisupplierportal.durban.gov.za/` (public home page; whether awarded-tender lists are available without a supplier login is **Unknown**). `www.durban.gov.za` still failed TLS certificate verification from this environment on 3 Dec 2026; the supplier-portal `robots.txt` returned HTTP 404. Additional buyers already stages eThekwini **from eTenders OCDS** (eThekwini and Mangaung coverage). A municipal PDF parser would be a second source for those rows, only after TLS verifies and terms allow. Ingest posture: **OCDS rows in use for eThekwini and Mangaung coverage; municipal lists blocked on TLS**; no municipal collector.

**Mangaung Metropolitan Municipality.** Decision Q-011-4 (26 Nov 2026): leave Mangaung's own lists unused. The municipality's published terms do not allow redistribution of award-list content on a public register (additional buyers §7.1). Linking to the municipality's pages remains allowed under the URL-reference sentence. Initial two-metro coverage already includes Mangaung rows **from eTenders OCDS only**. This RFC does not reopen that decision.

**Other metros and provinces**, recorded but not in the starting set: Ekurhuleni (TLS failure, additional buyers); Buffalo City (not probed; 0 eTenders awards in that pass); Western Cape provincial awarded-tenders URL was HTTP 404 on 17 Nov 2026. Government Gazette remains a possible corroborating source (registration-number matching S10), not a primary ingest.

### 8.4 Cross-link readiness to PublicFunds SA and PoliticianWatch SA

Shared public keys, when present, are:

* **MDB geography key** for the buyer as a municipality: the Municipal Demarcation Board municipal code used by National Treasury's Municipal Money API as `municipality.demarcation_code` (short codes such as CPT, JHB, TSH, ETH, MAN). Official MDB boundary and municipality datasets are published on the MDB open-data portal `https://dataportal-mdb-sa.opendata.arcgis.com/` (`robots.txt` allows the dataset collection, with a 60-second crawl delay, and disallows `/admin/`, `/sessions/`, `/people/` and similar; those paths are not fetched). PublicFunds SA already models `gov_body.demarcation_code` and a geography dimension. PoliticianWatch SA uses official ward identifiers in the same geography family (municipality code plus ward number) for elected seats. The cross-link is the **buyer's geography**, not a link from a supplier to a private person.
* **CIPC registration number** (`YYYY/NNNNNN/NN`), when printed in a free public document tied to the award, or from an owner lookup under registration-number matching. The number encodes the **registration year only, not the month**. It is a neutral indicator, never an accusation. PublicFunds SA already matches restricted-supplier rows on registration number first (ADR-0006).
* **CSD number** (`MAAA…`), when printed as a public field tied to the winner. A CSD number does not encode a registration year. CSD search and director data are not a public bulk source (registration-number matching S5).

**Matching (unchanged).** A company and an award, or a TenderWatch row and a PublicFunds SA or PoliticianWatch SA record, are linked only when at least two details agree: typically the organisation name (normalised under the existing rules) **and** a CIPC registration number, or the organisation name **and** a CSD number, or another pair already allowed by initial source survey §5 (for example name and a shared tender / TTS / OCID reference). A normalised name alone is not enough. Under-matching is acceptable; over-matching is not.

**Registration-year labels (unchanged, registration-number matching §5, §6, §13.6 B).** `registration_year_label` is **Confirmed** only when the two-detail chain holds. If the entity is confirmed but the award link is only name-and-buyer, the year on that award is **Reported, Unconfirmed**. Only Confirmed registration years are published, each with its label. Reported, Unconfirmed years, and Reported, Unconfirmed age bands, stay internal until confirmed. A CSD number is never a year.

**POPIA for cross-links.** Never publish ID numbers, home addresses, personal phones or emails, family or health details, or director-level personal data. One-person and personal-looking names stay masked under the existing rules. PoliticianWatch SA profiles of elected representatives in their public role are a separate register; a tender award does not attach a supplier to a councillor or any other private person.

Ingest posture: **keys reserved, no cross-register join implemented in this change**.

## 9. Open questions

None that reopen a decided rule. Implementation of any collector, a Joburg or Tshwane or eThekwini parser, an AGSA annexure load in this repository, a PublicFunds SA dependency, or a eThekwini and Mangaung coverage site publication, each needs its own later RFC and an explicit authorisation on that later head. Q-011-1 (publish eThekwini and Mangaung coverage) remains a later site change, not a publish authorisation on this head. Q-011-3 (TLS pinning after the waiting period) is not decided here.

A later review may ask the awaiting confirmation, once terms are read, the ingest posture for Johannesburg award PDFs (link-and-cite only, or a DEV parser that publishes facts cited to the City document, analogous to Cape Town). That question is not put in this RFC because the terms page has not yet been opened.

## 10. Seen, not touched

* `STATUS.md`, `SOURCES.md`, `docs/LATER.md`, `config/`, `tw/`, tests, samples, the nightly, and `publish_enabled`.
* `GrokForum/tenderwatch-site`.
* Registration-number explainer explainer page copy and tests.
* No-JavaScript visitor counter, watch-network footer link and corrections notice, already on `main`.
* PublicFunds SA and PoliticianWatch SA repositories (read for conventions only; not edited).
* Any login, paywalled source, certificate pin, or live fetch of municipal award-file corpora.

Result: records only, awaiting review. Push, opening a pull request, merge and publish stay gated with explicit authorisation naming the exact head. `publish_enabled` stays false.
