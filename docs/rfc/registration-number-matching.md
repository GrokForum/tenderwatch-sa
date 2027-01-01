# A second independent detail: registration numbers from free public documents, owner CIPC lookups, and churn tracking

| Field | Value |
|---|---|
| Change | Registration-number matching |
| Type | RFC only (survey, measurement, design). No code, no data change, no build under this record. |
| Environment | DEV (records only) |
| Branch | Revision 8: registration-number matching branch, from `origin/main` at `905562ad649dc07427d77c515f687e84825d09a4` (PR #7 squash merge). Revision 7: registration-number matching branch, from `origin/main` at `a644332620176db675e8fd9ff04c3bc9395c9f89` (PR #6 merge). Revisions 1–6: registration-number matching branch, on `origin/main` at `75acab22d260a896937e8ca78e491b3ac53de298` (PR #5 merge after the project lead's history rewrite of 17 Nov 2026; files byte-identical to the pre-rewrite merge `e87c6cb3`) |
| Rollback reference | Revision 8: `905562ad649dc07427d77c515f687e84825d09a4`; snapshot tag `snapshot-2026-11-17-pre-tw-pr7` → `a6443326`. Revision 7: `a644332620176db675e8fd9ff04c3bc9395c9f89`. Revisions 1–6: `75acab22d260a896937e8ca78e491b3ac53de298`; snapshot tag `snapshot-2026-11-17-pre-tw-pr5-rw` → `113432644a902aa7f7bd76af3cd299a5ff3a9bf8` |
| Author | the author |
| Independent checks | the first assessor (project lead), the second assessor |
| Basis | Exact registered-name matching §9.1 Q5 (decided by the project lead, confirmed by the owner): the next change is an RFC for a second independent detail from CIPC or CSD numbers in free public documents. Owner input on his own manual CIPC lookups, given in the author's chat on 17 Nov 2026 at 18:16 SAST (summarised in §4, not quoted). Revision 7: owner's answers, 17 Nov 2026 21:51 SAST, received through an intermediary (§13.2). |
| Status | Revisions 1–6 merged via [PR #6](https://github.com/GrokForum/tenderwatch-sa/pull/6) (`a6443326`). Revision 7 records the owner's answers to §13 Q1–Q11 (as reported, §13.2) and the legal basis (§15); draft for change-control board on its own pull request. Records only. Owner questions §13.6 A–E: all closed (answers received through an intermediary, 22:29–22:30 SAST). Revision 7 merged via [PR #7](https://github.com/GrokForum/tenderwatch-sa/pull/7) (`905562ad`). Revision 8 (masked year placeholder, §13.8): draft for change-control board on its own pull request; records only. |

## 1. Summary

* **Free public documents almost never print a supplier's registration number on the award.** On the DEV data, **0 of 291** rows and **0 of 59** Reported, Unconfirmed rows can gain a CIPC or CSD detail from the free public documents already held (eTenders OCDS and nine City of Cape Town monthly award registers, Feb–Oct 2026). 2 of 291 releases (1 of the 59) contain a CSD token, but it belongs to a tenderer list and cannot be tied to the winner.
* **Owner CIPC lookups** are therefore the only practical source of a registration number and year. This RFC limits them to three fields (registration number, registration date, status), ranks a short list by value, and sets how a lookup becomes Confirmed.
* **A lookup alone does not upgrade a Reported, Unconfirmed link.** It confirms the entity behind the City name; the City-to-award link still needs a second independent detail (initial source survey §5, exact registered-name matching §6). On today's data, lookups give a Confirmed registration year on at most **6** award rows (6 eligible entities whose links are already Confirmed; the seventh Confirmed-link entity is a JV and is excluded); the other **39** eligible entities (behind 54 of the 59 Reported, Unconfirmed rows; the other 5 are held) would carry a year labelled Reported, Unconfirmed.
* **CIPC's terms restrict reuse** of what is seen on its site (§4.6). The public output would carry only the derived registration year and our label, and this RFC recommended holding even that until the owner clears the terms. The owner has since decided to publish the year with its label (§13.2, Q1); the terms point is unchanged.
* **City data:** the link-only rule (City option (i), §13.1) is superseded by the owner's answer "Public data is public data, act accordingly" (§13.2): City register facts may be published, cited to the City document, on a site labelled DRAFT. Knock-on in §13.5.
* **Owner answers and legal basis (revision 7):** §13.2–§13.6 record the answers, a proposal for the 192 bare-name rows and a neutral indicator list; §15 quotes the verified provisions (Companies Act ss11(3), 32(4), 186, 187; Companies Regulations, 2011, regs 174 and 177).
* **Churn indicators** are defined as private working notes for the owner only (§7).

## 2. Scope

In scope (design only): (1) a survey of free public documents that might print CIPC (`YYYY/NNNNNN/NN`) or CSD (`MAAA…`) numbers, with access rules; (2) owner CIPC lookups: fields, ranking, batch, template, labels and terms; (3) snapshots and churn indicators; a POPIA check for one-person businesses; how the age indicator gets its sourced year; data model, tests, risks, rollback and owner questions.

Out of scope: any build; any use of the owner's CIPC login by the bot; any automated query of CIPC or CSD; any message to CIPC or a supplier; TEST, PROD and the public site.

## 3. Part 1 — Free public documents: what prints a registration number

All links opened or re-checked on **17 Nov 2026**. Labels: **Confirmed** = seen in the source or measured on the data; **Reported, Unconfirmed** = stated by the publisher or by an earlier survey, not re-measured here; **Unknown** = not established. **Label rule (owner, 17 Nov 2026 22:31 SAST, given in the project lead's chat and received through an intermediary; the author and the second assessor have not heard it from the owner directly):** anywhere the label Reported is used, it is written **"Reported, Unconfirmed"**, as one label. This file applies it from revision 7; earlier merged RFCs and history rows keep their original wording (§13.7). "Link" means cite the URL and do not copy the file; "scrape" means automated download is acceptable within the stated rules.

| # | Source | Prints supplier CIPC / CSD on the award? | Label | robots.txt (17 Nov 2026) | Terms | Link or scrape |
|---|---|---|---|---|---|---|
| S1 | eTenders OCDS bulk and API — https://data.etenders.gov.za/ ; https://ocds-api.etenders.gov.za/ ; OCP mirror https://data.open-contracting.org/en/publication/143 | CIPC: 0 of 9,551 winners. CSD: 11 of 9,551 winner names contain a `MAAA` token, no field. (`SOURCES.md`) | Confirmed (measured) | None (HTTP 404 on all three eTenders hosts) | Data "licensed under Creative Commons BY 4.0" (data.etenders.gov.za home page); OCP mirror licence PDDL | Scrape (bulk download with attribution; already reused via the PublicFunds pin) |
| S2 | OCDS tenderer lists (bid-opening data inside the same releases) | 194 award-releases carry a CSD token in `tender.tenderers`; 68 of 9,551 award rows (0.71%) join a CSD-bearing tenderer to the winner (`SOURCES.md`) | Confirmed (measured) | As S1 | As S1 | Scrape (same files) |
| S3 | eTenders bid documents (PDF), e.g. https://www.etenders.gov.za/home/Download/?blobName=a53d7e4d-77da-41c3-9bdb-03bf515f53ad.pdf&downloadedFileName=COM02-2026+SUPPLY+AND+DELIVERY+OF+HIGH+DENSITY+REFUSE+BAGS+FOR+CITY+OF+MBOMBELA.pdf | No. Bid documents are blank forms issued before award ("CSD REG NO: MAAA___"); they never name the winner. They do print officials' names, phones and emails. | Confirmed (two documents read) | None (404) | No reuse terms found on the portal (privacy statement only): Unknown | Link only; do not store (contact details) |
| S4 | eTenders portal "Awarded" tab — https://www.etenders.gov.za/Home/opportunities?id=2 | Same records as S1 in HTML | Reported, Unconfirmed | None (404) | Unknown | Link only (S1 is the sanctioned bulk route) |
| S5 | CSD public pages — https://secure.csd.gov.za/ ; terms https://secure.csd.gov.za/Home/Terms | Supplier search is for organs of state. Terms §2.7.1: institutional users "may not disclose the supplier information to any person" except as an organ of state instructs. No public bulk data. | Confirmed (terms read) | None (404) | Restrictive (above) | Neither; not a source for this change |
| S6 | OCPO Register of Restricted Suppliers (public PDF/report via https://ocpo.treasury.gov.za/ and CSD) | Carries identifiers, including CIPC numbers, for **barred** suppliers only (`SOURCES.md` §2) | Reported, Unconfirmed | `ocpo.treasury.gov.za/robots.txt` HTTP 500 | Unknown | Link; usable only as a barred-and-awarded check, not a general detail |
| S7 | City of Cape Town monthly award registers — https://www.capetown.gov.za/work-and-business/doing-business-with-the-city/tenders-rfqs-and-supply/tenders-awarded/ | **0** CIPC and **0** CSD numbers in all nine 2026 PDFs held (Feb–Oct); no registration column | Confirmed (measured 17 Nov 2026) | `User-agent: * / Allow: /` | Copyright © City of Cape Town (https://www.capetown.gov.za/general/terms-of-use/, retrieved 17 Nov 2026): redistribution or reproduction is prohibited except (a) printing or downloading extracts to a local disk for personal, non-commercial use, and (b) copying the content to individual third parties for their personal use, if the City's website is acknowledged as the source. Any other distribution or commercial use needs the City's **express written permission**, with enquiries to the City webmaster; each permitted reference must acknowledge that the information resides at and is the property of the City of Cape Town. Unless otherwise specified, URL references for non-commercial purposes are permitted on the condition that each acknowledges that the information resides at and is the property of the City of Cape Town. Confirmed. | **Link only** (recorded decision, City option (i), §13.1): cite the City URL with that acknowledgement, and carry no City-derived facts in the public output. Local downloads for DEV analysis only. Superseded by the owner's answer to Q10/Q11 (§13.2): City facts may be published, cited to the City document |
| S8 | Other metros: Johannesburg (https://joburg.org.za/), eThekwini supplier portal "Awarded Tenders" (https://ethekwinisupplierportal.durban.gov.za/) | Not opened in this pass | Unknown | joburg.org.za: 404; durban.gov.za: fetch failed | Unknown | Link only until surveyed |
| S9 | Departmental lists — www.gov.za awarded-tenders hub (https://www.gov.za/awarded-tenders); Correctional Services sample (https://www.dcs.gov.za/?page_id=199) | DCS page showed invitations and bid-opening lists, no award register; hub links look historic (`SOURCES.md`) | Unknown | www.gov.za: fetch failed today; dcs.gov.za: 404 | Unknown | Link only |
| S10 | Government Gazette — https://www.gpwonline.co.za/ ; https://www.gov.za/documents?category=government-gazette ; mirror https://gazettes.africa/ | No gazette PDF opened; whether award notices print registration numbers is not known | Unknown | gpwonline: 404; gazettes.africa: content-signal robots with terms | Unknown (GPW); gazettes.africa terms at /terms-of-use/ | Link only |
| S11 | AGSA reports — https://www.agsa.co.za/reports | Audit findings and annexures, not an award feed | Reported, Unconfirmed | www.agsa.co.za: 404 | Copyright page exists, not read: Unknown | Link; corroboration only |
| S12 | CIPC site and e-services — https://www.cipc.co.za/ ; https://eservices.cipc.co.za/ | Enterprise search and disclosures need a customer login | Confirmed | cipc.co.za: 404; eservices: disallows Bingbot only | Terms §3(c) bar "any technology to search and gain any information from this site without the prior written permission of CIPC"; §4 below | **Never scrape.** Manual owner lookups only (§4) |

**Measurement on DEV data (counts only).**

| Measure | All 291 rows | 59 Reported, Unconfirmed rows |
|---|---|---|
| Supplier CIPC number in the OCDS release | 0 | 0 |
| CSD token anywhere in the OCDS release | 2 | 1 |
| CSD token tied to the winner (winner field, or a tenderer whose folded name equals the winner) | 0 | 0 |
| CIPC or CSD number in the linked City register rows (508 rows, 9 PDFs) | 0 | 0 |
| **Rows that can gain a second detail from free public documents held today** | **0** | **0** |

So part 1, on its own, adds nothing today. It stays worth a cheap periodic check (S2 tenderer joins, S8 metros, S10 gazettes), but the realistic second detail now is an owner lookup.

## 4. Part 2 — Owner CIPC lookups

### 4.1 Rules (owner input, 17 Nov 2026 18:16 SAST, author's chat)

* The owner has a CIPC login as a company owner and does manual lookups himself. **The bot never uses, asks for, stores or automates that login.** No automated CIPC query of any kind (S12 terms §3(c)).
* A lookup records **only** three facts about the enterprise: **registration number**, **registration date**, **status** (as CIPC shows it, e.g. in business, deregistration process, final deregistration). Never director or member names, ID numbers, addresses, contact details, or any other CIPC field.
* Each lookup carries the source `owner CIPC lookup` and the lookup date.
* A lookup's link to an award is labelled **Confirmed only once the two-detail rule holds** (§5).

### 4.2 Who goes on the list (eligibility)

* Only entities with a **registered name from a source** (a statutory suffix printed by the City or OCDS, supplier legal-form classification `confirmed_juristic`). On DEV that is **49** distinct registered names.
* **Excluded:** POPIA-held names (3 of the 49), queue rows (personal-looking, trust, mismatch, no suffix), trusts (Master's Office, not CIPC), JVs and multi-entity names. A bare name with no suffix (192 queue rows) is not looked up: a name search on a bare name is ambiguous and could surface the wrong entity (§13 Q6).
* **Eligible on DEV: 45 entities** (6 with an already-Confirmed link, 39 Reported, Unconfirmed). Of the 49, 3 are held and 1 is a JV (its link is Confirmed), so 49 − 3 − 1 = 45.

### 4.3 Ranking (value per minute of the owner's time)

Score each eligible entity and take the highest first. The counts below are reproduced by `scripts/count_chg_tw_004_lookup_pool.py` (counts only; its output is committed as `scripts/count_chg_tw_004_lookup_pool.out.json`).

| Factor | Points | Why |
|---|---|---|
| Award value at the buyer (see method below) | at or above Q75: 3; at or above Q50 and below Q75: 2; above 0 and below Q50: 1; missing: 0 | Larger public spend first |
| Young-company **candidate** (internal proxy; rule below) | 3 | The age indicator matters most here; the proxy is weak and never published |
| Buyer concentration (3 or more of the 291 award rows at the buyer) | 2 | Repeat winners at one buyer |
| Link already Confirmed | 2 | The year becomes Confirmed at once (§5) |
| Link Reported, Unconfirmed | 1 | The lookup is one detail of two; still useful for checks |

**Method (exact).**

* *Entity:* one distinct registered `legal_name` among supplier legal-form classification `confirmed_juristic` rows. It is excluded if any of its rows is held, has sub-type JV or trust, or is a multi-entity name. Its link is Confirmed if any of its rows has a Confirmed link.
* *Value:* the sum of `value_amount` over the entity's rows whose `value_note` is empty. Rows marked `zero_placeholder`, `implausible_high` or `implausible_low`, and rows with no amount, count as missing. An entity whose rows are all missing scores 0 and is left out of the quartile set.
* *Quartiles:* the quartile set is the list V of the positive entity values of the 45 eligible entities, **sorted ascending**, with duplicates kept. Cut points use the lower nearest-rank rule with no interpolation: Q(p) = V[floor(p × (n − 1))], used for p = 0.50 and 0.75. A value equal to a cut point takes the higher band. There is no separate bottom-quartile band: every positive value below Q50 scores 1.
* *Young-company rule:* first_seen is the earliest OCDS release `date` in the pinned eTenders file (SHA-256 `a2849a63…5225`) of any release whose award supplier name has the same `norm_name` as one of the entity's supplier names. The entity is a candidate only if both dates are known, first_seen is on or after 2022-06-01, **and** its earliest award date is 0 to 365 days after first_seen (a first_seen later than the award is not young).
* *Date parsing (strict):* a date must be `YYYY-MM-DD`, optionally followed by a `T` time that ends in `Z`, in a `±HH:MM` offset (converted to UTC before the date is taken), or in nothing (bare time; the written date is kept). Any other shape (e.g. `20240101`, `2024-W01-1`, trailing text) and any invalid calendar date is unknown. The whole string must match (a trailing newline is rejected), digits must be ASCII, `-00:00` counts as UTC, and the end-of-day form `24:00` is unknown. The pinned eTenders file uses only `YYYY-MM-DDTHH:MM:SSZ` for release dates (35,309 of 35,309); `awards[].date` is empty in all 9,551 award entries; the warehouse `award_date` is a plain `YYYY-MM-DD` (291 of 291).
* *Why the UTC calendar day:* the pinned eTenders source gives every release date in UTC (`Z`), so taking the UTC day gives one consistent calendar for all dates rather than mixing UTC and SAST days. As a result, `2022-06-01T00:30+02:00` (00:30 SAST on 1 June) falls on 2022-05-31 UTC and is before the young-company cut-off.
* *Unknown dates:* a missing or placeholder date (empty, any shape other than the above, 9999-12-31, 1900-01-01, 1970-01-01, 0001-01-01, or a year outside 1990–2099; `tw/lookup_pool.py`) is never filled in. It scores **0** young points, and an unknown earliest award date sorts last in the batch order. On the DEV data: **0** entities (0 rows) have an unknown first-seen date; **0** entities (0 rows) have an unknown earliest award date; **0** entities have a first-seen date after their earliest award.
* *Batch order (tie-break):* score descending, then value descending, then number of rows descending, then earliest award date ascending, then smallest internal award id: all-digit ids compare numerically ('9' before '10') and come before non-numeric ids, which compare as strings. An unknown award date or id sorts last. Batch 1 is the first 10.

**DEV result (counts only; script output, identical on two runs):** 45 eligible (6 Confirmed-link, 39 Reported, Unconfirmed); 30 with a usable value (value points: 3: 9, 2: 7, 1: 14, 0: 15); 23 young-company candidates; 4 with 3+ rows. Score spread: 7 pts: 4, 6: 5, 5: 11, 4: 12, 3: 4, 2: 1, 1: 8. **Batch 1 (top 10): 2 Confirmed-link and 8 Reported, Unconfirmed entities, 8 young-company candidates, 2 repeat winners, all 10 with a usable value; scores 7, 7, 7, 7, 6, 6, 6, 6, 6, 5.** Five batches of 10 cover all 45 (the fifth has 5).

*Note on the first draft:* its table said "top 3, second 2, third 1, none or unusable 0", which reads as giving the bottom quartile 0 points. The counts were in fact computed with the method above, where every positive value below Q50 scores 1, and the counts are unchanged. Only the wording was ambiguous.

*Note on revision 4 (the second assessor):* revision 3 of the script filled a missing first-seen date with 9999-12-31, and that fill passed the young-company test, so an unknown date would have scored as young. On the DEV data, no eligible entity has a missing or placeholder date, so no count changed. The fix in `tw/lookup_pool.py` is covered by `tests/test_lookup_pool.py`.

*Note on revision 5 (the first assessor):* the date parser is now strict and converts offsets to UTC, and award ids compare numerically when they are all digits. Two runs gave byte-identical output that matches the previous `.out.json`. No count changed, and the full batch order (including batch 1) is the same.

*Note on revision 6 (the first assessor):* the parser now uses a full-string match with ASCII-only digits (no trailing newline, no non-ASCII digits). Tests pin 24:00 as unknown, 2024-02-29 as kept, 2023-02-29 as unknown, `-00:00` as UTC, and the SAST-midnight example above. Two runs gave byte-identical output matching the committed `.out.json`; no count changed.

### 4.4 Batch and template

* **Batch size: 10.** The next batch is generated only after the previous one is returned.
* Template (git-ignored): `data/local/cipc_lookups/batch-YYYY-MM-DD.csv`, generated by a future build with these columns only:

| Column | Filled by | Content |
|---|---|---|
| `lookup_id` | build | Internal id |
| `rank`, `score` | build | From §4.3 |
| `name_to_search` | build | The registered name as printed by the source (local file only) |
| `cipc_reg_no` | owner | `YYYY/NNNNNN/NN` or blank |
| `registration_date` | owner | `YYYY-MM-DD` |
| `status` | owner | One of a fixed list (in business; deregistration process; final deregistration; business rescue; liquidation; other) |
| `result` | owner | `found` / `not_found` / `several_matches` |
| `lookup_date` | owner | `YYYY-MM-DD` |
| `source` | build | Fixed `owner CIPC lookup` |

No free-text column. The loader rejects any extra column, any 13-digit number, email, phone pattern or address-like text, so personal data cannot be pasted in by accident.

### 4.5 What a lookup feeds

* `registration_year` = the `YYYY` of `cipc_reg_no`; it must agree with the year of `registration_date`. If they disagree (for example after a conversion), the year stays Unknown and the row goes to the owner.
* A plausibility check: `registration_date` must be on or before the award date. If not, the name may have passed to a newer entity (exact registered-name matching L10): the link is marked as a conflict and stays Reported, Unconfirmed, and a churn note is raised (§7).
* `status` is stored with its `lookup_date` for the churn snapshots; it is never published.

### 4.6 CIPC terms of use (finding)

CIPC Terms and Conditions (https://www.cipc.co.za/?page_id=11883, same text at https://eservices.cipc.co.za/TermsConditions.aspx; read 17 Nov 2026; no version date shown):

* §4(3): a visitor or customer "may not reproduce, duplicate, publish … display, or distribute or in any way exploit any of the contents". **Confirmed.**
* §4(4): content "can be used, transmitted or distributed for private or personal purposes". **Confirmed.**
* §4(5): business use only as part of a service to specified clients, limited to them. **Confirmed.**
* §4(6): permission requests in writing to CIPC Legal Services. **Confirmed.**
* §4(7): "strictly prohibited from creating works and/or software materials derived from or which are based on the contents found on this site". **Confirmed.**
* §3(c): no use of "any technology to search and gain any information" without written permission. **Confirmed.**
* CIPC's privacy page cites Companies Act s187(4)(c): CIPC must make the information in its registers efficiently available to the public (https://eservicese.cipc.co.za/privacy.aspx). **Reported, Unconfirmed** (not checked against the Act in this pass).
* Whether a registration **year**, as a bare fact derived from a lookup, is "content" under §4 or a "derived work" under §4(7): **Unknown**. No legal view has been taken.

**Consequence.** Until the owner clears the terms (written permission, or his own legal view), the public output never carries CIPC records, registration numbers from lookups, dates, statuses, or anything copied from a CIPC screen. This RFC goes one step further than the minimum: because §4(7) may reach derived facts, it recommends that even the derived year and age band stay internal until a decision is made (§13 Q1). If the owner allows it, the public output carries only `registration_year`, `age_band` and our label. Revision 7: the owner has decided to publish the year with its label (Q1) and to keep Reported, Unconfirmed age bands internal (Q2) (§13.2); §15 quotes s187(4)(c), which this section labelled Reported, Unconfirmed.

## 5. The two-detail rule for lookups

A lookup is evidence about an **entity**: the registered name with suffix and its number. It is one detail. Linking it to an **award** needs a chain in which every step is tight:

1. **Lookup → source row:** the CIPC name equals the source's registered name with suffix under exact registered-name matching rule A normalisation (same stem, same canonical suffix, same RF flag, no `t/a`). This step confirms the entity behind the City row (or OCDS row).
2. **Source row → award:** already Confirmed (`same_record`, or `tender_ref` + buyer), **or** confirmed by another independent detail: a registration or CSD number printed in a public document tied to that award (part 1), or a later rule.
3. **No conflict:** registration date on or before the award date; status not final deregistration before the award (only knowable from a dated public notice, otherwise Unknown); no other entity found under the same name (`result` = `found`, not `several_matches`).

Labels: `registration_year_label` = Confirmed only when steps 1–3 hold. If step 2 is only a name-and-buyer link (the 59), the year is a Confirmed fact about the City entity but its use on the award is **Reported, Unconfirmed**. `registration_year_source` = `owner CIPC lookup YYYY-MM-DD` (internal), shown publicly (if allowed) as "registration year from a CIPC lookup".

**Effect on DEV if all 45 were looked up:** up to 6 award rows (the 6 eligible Confirmed links) could get a Confirmed year and age band; the 59 Reported, Unconfirmed rows stay Reported, Unconfirmed; no row changes its supplier legal-form classification status.

## 6. Age indicator: where the year comes from

Unchanged definition (initial source survey §6): `same` (registration year = award year), `-1`, `-2` (trend only), `older`, `unknown`; the young-supplier indicator is `yes` only for `same` and `-1`; computed only for juristic suppliers; a CSD number is never a year.

Source order for `registration_year`:

1. A CIPC number printed in a free public document tied to the award (part 1). Label per §5.
2. An owner CIPC lookup (§4), label per §5.
3. Otherwise `unknown`.

`age_band_label` is the weaker of the year label and the link label. Public display (if allowed, §13 Q1–Q2): `age_band` only when its label is Confirmed; a Reported, Unconfirmed age band stays internal and the public row shows `unknown`.

## 7. Part 3 — Snapshots, deregistration and churn (private)

### 7.1 Snapshots

Each refresh writes a dated snapshot under `data/local/snapshots/YYYY-MM-DD/` (git-ignored): per entity `name_key`, registered name, canonical suffix, `cipc_reg_no` and `registration_year` (if looked up), last known `status` with its `lookup_date`, buyer, award ids. Snapshots are append-only; the churn job compares the newest snapshot with all earlier ones.

### 7.2 Churn indicators (definitions)

| Id | Indicator | Fires when |
|---|---|---|
| C1 | Name reappears under a newer registration | The same normalised registered name is later seen with a **different** registration number whose year is later than the earlier one |
| C2 | Status change | A looked-up entity's status differs from its previous lookup (e.g. in business → deregistration process → final deregistration, or reinstatement) |
| C3 | Award after deregistration | An award date falls after a dated final-deregistration notice from a public source (status alone has no date and does not fire C3) |
| C4 | Young winners clustered at one buyer | 3 or more distinct entities with `age_band` `same` or `-1` win at one buyer within 365 days (threshold 3: owner's answer, §13.2) |
| C5 | Registration after award | `registration_date` is later than the award date (§4.5) |
| C6 | Name with two suffixes | A stem appears with two canonical suffixes across sources or snapshots (exact registered-name matching Q4 conflict) |

### 7.3 Privacy of churn notes

* Churn flags are **private working notes for the owner** in `data/local/churn/` (git-ignored). They are **never published**, never written to the public export, and never placed next to a supplier name in any public data. Tests enforce this (§9).
* A churn flag is a prompt for the owner to look, not a finding about anyone.

## 8. POPIA

* **One-person businesses.** CIPC does not register sole proprietors, and a one-person company can carry a personal name. Rows that are personal-looking (supplier legal-form classification `looks_like_personal_name`, `trust_personal_name`, initials-and-surname names, or a personal name followed only by a suffix) are **held**: their details stay unpublished until the two-person check (supplier legal-form classification), whatever a lookup shows. They are not put on the lookup list by default (§13 Q5). If the owner looks one up, the record still carries only number, date and status.
* **Never recorded from CIPC:** director or member names, ID numbers, dates of birth, addresses, phone numbers, emails. The template has no column for them and the loader rejects such patterns (§4.4).
* **Bid documents (S3)** print officials' contact details; they are linked, never stored.
* **Per-name files stay local.** Lookup batches, snapshots and churn notes are git-ignored; committed files carry counts only and invented examples.
* **No automated CIPC or CSD access**; no login used by the bot.

## 9. Test plan (invented names only)

* Loader accepts a valid row for "Qwertane Widget Supplies (Pty) Ltd": `2024/123456/07`, `2024-03-12`, in business, found, `2026-11-20`.
* Loader rejects: an extra column; a 13-digit number anywhere; an email; a phone number; address-like text; a status outside the fixed list; a malformed `cipc_reg_no`; a registration year that disagrees with `registration_date`.
* Two-detail: Confirmed link (`tender_ref`) + exact name with suffix → `registration_year_label` Confirmed, award 2025 → `age_band` `-1`, indicator `yes`.
* Reported, Unconfirmed link (name + buyer only) + lookup → year stored, `age_band_label` Reported, Unconfirmed, public row shows `unknown`.
* Name mismatch ("Zephyra Holdings (RF) (Pty) Ltd" in CIPC vs "Zephyra Holdings (Pty) Ltd" at the City) → no link, conflict noted.
* `several_matches` → no year.
* C5: registration date 2025-06-01, award 2025-03-01 → conflict, link stays Reported, Unconfirmed, churn note written locally.
* C1: "Testburg and Sons (Pty) Ltd" seen with `2015/…/07`, later with `2025/…/07` → C1 note.
* C2: status in business → final deregistration between two lookups → C2 note.
* C4: three invented young entities win at one buyer within 365 days → C4 note; two → none.
* Privacy: public export has no `cipc_reg_no`, `registration_date`, `status`, churn or score columns; no churn file is tracked by git; a held row ("J Q Testerman and Associates (Pty) Ltd") stays withheld after a lookup.
* Ranking: deterministic order on a fixture; batch size 10; held, trust, JV and bare-name rows never appear.
* Regression: DEV re-run over the 291 rows changes no supplier legal-form classification status; with no lookups loaded, every year stays `unknown`.

## 10. Data model and files (proposed)

* New git-ignored paths: `data/local/cipc_lookups/` (batches and returned files), `data/local/snapshots/YYYY-MM-DD/`, `data/local/churn/`.
* New internal fields on the classified award rows: `cipc_reg_no_source`, `registration_date` (internal), `cipc_status` + `cipc_status_seen_on` (internal), `registration_year_source`, `registration_year_label`, `age_band_label`, `lookup_conflict` (internal).
* Public export (only if allowed, §13 Q1): `registration_year`, `registration_year_label`, `age_band`, `age_band_label`. Nothing else from lookups.
* Code (future build): `tw/lookups.py` (template, loader, validation, ranking), `tw/churn.py` (snapshots and C1–C6), tests `tests/test_lookups.py`, `tests/test_churn.py`.

## 11. Risks and concerns

* **City copyright (S7).** The City's terms (https://www.capetown.gov.za/general/terms-of-use/, retrieved 17 Nov 2026) prohibit redistribution or reproduction of its content, except personal non-commercial extracts and copies to individual third parties for their personal use with the City's website acknowledged as the source. Anything else needs the City's express written permission (enquiries to the City webmaster). Non-commercial URL references are permitted only if each acknowledges that the information resides at and is the property of the City of Cape Town. The initial source survey public-site plan republished City-derived names and fields; the owner has since chosen City option (i) (§13.1): City data is link-only, and published facts come only from eTenders. A letter asking the City for permission is drafted for the owner to send himself; its outcome is pending. Revision 7: the owner has replaced link-only with "Public data is public data, act accordingly" (§13.2).
* **CIPC derived-works clause (§4.6).** Even a derived year may fall under §4(7). Recommendation: keep it internal until a decision is made.
* **Owner time.** 45 eligible entities ≈ 5 batches; returns may be slow. The ranking puts value first.
* **Weak young-company proxy.** "First seen on eTenders" reflects publication coverage, not company age. It is used only for ranking and never shown.
* **Name reuse and conversions.** A name can pass to a new entity (exact registered-name matching L10); a converted close corporation may show a number year that differs from its company registration. Mitigation: §4.5 checks; conflicts stay Reported, Unconfirmed.
* **Status has no date.** A current status says little about the status at the award date; C3 fires only with a dated public notice.
* **Over-reading.** Age and churn are indicators, never findings; wording rules from initial source survey apply.

## 12. Rollback

RFC only: this commit changes `docs/rfc/registration-number-matching.md` and `STATUS.md`. Before merge, delete the branch. After a merge, `git revert` the merge commit on a review branch, or reset a branch to `75acab22d260a896937e8ca78e491b3ac53de298`. Tag `snapshot-2026-11-17-pre-tw-pr5-rw` (`11343264`) is unchanged. For a future build: the lookup files, snapshots and churn notes are local and git-ignored; deleting them returns every year to `unknown`.

Revision 7 (records only) changes `docs/rfc/registration-number-matching.md` and `STATUS.md` on registration-number matching branch. Before merge, delete the branch; after a merge, `git revert` the merge commit on a review branch, or reset a branch to `a644332620176db675e8fd9ff04c3bc9395c9f89`. The City PDFs downloaded for the owner (§13.2) are outside the repository and are not part of any rollback.

## 13. Owner questions

1. **Publication of derived years:** keep the derived registration year and age band internal until CIPC's terms are cleared (recommended), or publish year + label now?
2. **Reported, Unconfirmed age bands:** keep them internal (recommended), or show them labelled Reported, Unconfirmed?
3. **Ranking weights (§4.3):** accept them, or put the 6 eligible Confirmed-link entities first so the first batch yields Confirmed years at once?
4. **Batch size:** 10, or another number?
5. **One-person businesses:** keep personal-looking names off the lookup list until the two-person check (recommended)?
6. **Bare names (192 no-suffix queue rows):** out of the lookup list (recommended), or allow the owner to search some by name?
7. **CIPC permission:** answered in §13.1 (a letter to CIPC Legal Services is drafted for the owner to send himself).
8. **C4 threshold:** 3 young winners at one buyer within 365 days, or another value?
9. **Periodic part-1 checks:** survey other metros (S8) and gazettes (S10) in a later records-only change?
10. **Local DEV reading of City registers under option (i):** may the City PDFs still be downloaded and read locally in DEV (never published) to find links and conflicts?
11. **Public legal form under link-only (knock-on of City option (i), §13.1).** What may the public export say about legal form while the City's permission is pending?
    *Recommendation:*
    * Internally, keep using City data for classification, the POPIA gate and lookup ranking.
    * In the public export, show only eTenders facts. For City-derived rows, show the eTenders supplier name with legal form "Unknown (pending source permission)" and a link to the City source document, carrying the acknowledgement the City's terms require.
    * Publish a confirmed legal form only for the 2 rows whose suffix eTenders itself prints, until the City replies.
    * Make no code change under this RFC; the export change needs its own CHG and authorisation.
    * One open point for the owner: whether to show an eTenders name at all when the only basis for treating it as a company (and so publishable under the POPIA gate) is a City fact the public cannot see. The safer reading is to show it, because the name is an eTenders fact, while the public row states plainly that the legal form is unconfirmed.

### 13.1 Decisions

* **City option (i), decided on 17 Nov 2026 at 20:07 SAST, received through an intermediary.** City of Cape Town data is **link-only**: the public output cites City URLs with the acknowledgement the City's terms require and carries no City-derived facts. Published facts come only from eTenders (CC BY 4.0). The author reads this as still allowing City registers to be read locally in DEV to find links and conflicts (awaiting confirmation, §13 Q10). **Superseded** by the owner's answer to Q10/Q11 (17 Nov 2026 21:51 SAST, reported; §13.2).
* **Two letters**, one to the City of Cape Town (permission to reuse its award registers) and one to CIPC Legal Services (reuse of information seen on its site), are drafted for the owner to send himself. They are not part of this repository. **Outcome: pending.**
* **Knock-on of option (i)** (as measured under link-only; recomputed in §13.5) (verified by `scripts/count_chg_tw_004_lookup_pool.py`):
  * 64 of the 66 supplier legal-form classification confirmed legal-form rows take their suffix and legal name from the City register; only 2 take them from eTenders (OCDS).
  * All 59 Reported, Unconfirmed links are City-derived.
  * Of the 45 eligible lookup entities, 44 have a City-derived registered name and 1 an eTenders-derived one.
  * Under link-only, the public export could name only the **2 OCDS-suffix rows** as confirmed legal entities until the City grants permission (§13 Q11).
* **What this means for the public site** (under link-only; superseded by §13.5)**.** Until the City replies, the public site would be little more than a re-presentation of eTenders award data for one buyer. It would show award, buyer, date and usable value from eTenders, with links to City documents, but a confirmed legal form on only 2 of 291 rows and no age indicator on any row. The work that makes TenderWatch useful (legal-form confirmation, City cross-links, lookups, ages and churn notes) stays internal. A public launch under these limits would add little over eTenders itself, so the owner may prefer to wait for the City's answer before publishing.

### 13.2 Owner answers (revision 7, records only)

**Provenance.** Owner's answers, 17 Nov 2026 21:51 SAST, given in the project lead's chat and received through an intermediary; the author has not heard them from the owner directly. the second assessor reviewed revision 7 against the owner's answers as received through an intermediary and did not hear them from the owner directly.

**Provenance (§13.6 answers).** Owner's answers to §13.6 C–E, 17 Nov 2026 22:29 SAST, and to §13.6 B, 17 Nov 2026 22:30 SAST (after briefly reconsidering it), given in the project lead's chat and received through an intermediary; the author and the second assessor have not heard them from the owner directly.

**Numbering.** The answers were reported as Q1–Q11. The questions in this file are §13 Q1–Q11 (this RFC has no §9.1; that section number belongs to exact registered-name matching). Q1–Q6 match by number and topic. From Q7 on, the reported numbers are one lower than this file's, because §13 Q7 (CIPC permission) was already answered in §13.1. The author maps them by topic as below. The owner's text for reported Q8 was literally "8 yes, keep development structured"; the project lead confirmed that it answers §13 Q9 (§13.6 A, closed).

| Communicated indirectly | §13 question | Owner's answer (as reported) | Recorded effect |
|---|---|---|---|
| Q1 | Q1 Publication of derived years | Publish the registration year with its fact label. | `registration_year` and `registration_year_label` may go into the public export in a later build CHG. The recommendation to hold the year internal (§4.6) is not adopted. The CIPC terms point (§4.6, §4(7)) is unchanged and the letter to CIPC Legal Services stays drafted for the owner to send. |
| Q2 | Q2 Reported, Unconfirmed age bands | Reported, Unconfirmed age bands stay internal, as recommended. | The public row shows `unknown` for any age band whose label is not Confirmed (§6, unchanged). On the year itself (§13.6 B, closed): only Confirmed years are published, each with its label; Reported, Unconfirmed years stay internal until they are confirmed, and then they show. |
| Q3 | Q3 Ranking weights | Ranking accepted as is. | §4.3 unchanged. |
| Q4 | Q4 Batch size | Batch of 10 accepted. | §4.4 unchanged. |
| Q5 | Q5 One-person businesses | One-person businesses may be on the lookup list, but the public display masks the name to its first and last letter (example given: `C*****************a`), so only someone who already knows the name can match it. | The 3 held registered names (5 rows, all Reported, Unconfirmed links) may join the lookup list: 48 entities by count (6 Confirmed-link, 42 Reported, Unconfirmed). The §4.3 ranking and batch order are **not** recomputed in this records-only revision; the build CHG re-runs the script. The 14 personal-looking bare names (27 rows) have no suffix, so §4.2 still keeps them off the list. Public display uses the fixed-length mask defined below (§13.6 C). POPIA note below. |
| Q6 | Q6 Bare names (192 no-suffix rows) | The 192 bare-name rows must be recorded; the RFC proposes how. | Proposal in §13.3. |
| Q7 | Q8 C4 threshold | The C4 threshold of 3 young winners at one buyer within 365 days is accepted. Also: indicators for repeat awards to the same supplier and for other patterns worth a closer look, as a neutral, sourced list. | C4 threshold fixed at 3 (§7.2). Indicator proposal in §13.4. |
| Q8 | Q9 Periodic part-1 checks (mapping confirmed by the project lead) | "8 yes, keep development structured" | **Yes.** The S8 (other metros) and S10 (gazettes) surveys go ahead in a later records-only CHG; every later step goes through its own CHG, with RFC, review and the explicit authorisation, as now. |
| Q9 | Q10 Local DEV reading of City registers | Publish links to the City documents, and download the City award PDFs to the box for the owner to read. | Done for reading only (below). Links to City documents go into the public output with each City fact. |
| Q10/Q11 | Q10 and Q11 (and §13.1 City option (i)) | "Public data is public data, act accordingly." | Replaces the link-only rule of §13.1 (below). |

**Q5 POPIA note and the fixed-length mask (owner's answer to §13.6 C).** The first draft of the mask kept the name's length, which leaked a great deal about the name. The owner has chosen a **fixed-length mask**, which resolves that point:

* **Mask definition.** Take the name stem: the name as printed with any legal-form suffix (supplier legal-form classification suffix list) and any outer brackets removed. Take its first and last letter or digit (ASCII-folded; the first shown in upper case, the last in lower case). The mask is that first character, then **exactly five asterisks**, then that last character: always **7 characters**, whatever the name's length (invented example: "Qwertane Widget Supplies" → `Q*****s`). A stem with fewer than two letters or digits shows `*******`. The length, word count, spacing and suffix of the name are never shown.
* **No other identifying detail next to a mask.** A masked row shows only the award facts the register exists for: buyer, award date, usable value and tender title. It shows no tender reference, OCDS id or release link, no registration number or year, no CIPC status and no indicator (the year cell shows only the fixed texts in §13.8, never a year digit); the legal form shows only as a category (for example "private company") on the 5 held company rows, and as Unknown on the 27 personal-looking rows. (This list is the author's reading of "no extra identifying detail", for review in the build CHG.)
* **Citation at register level only.** A masked row cites the City register document (or the eTenders dataset page) as a whole, never the row or release.
* **Residual risk, stated plainly.** A reader who searches the public source by buyer, date, value and title may still find the row. The mask is pseudonymisation against casual matching, not anonymity; the controls above keep it from being trivial.
* The POPIA rules in §8 stay: only number, date and status are recorded from a lookup, and no ID numbers, addresses or contact details are recorded or shown.

**Q9 City PDFs (done).** On 17 Nov 2026 the author downloaded every award-register PDF linked from the City's tenders-awarded page (https://www.capetown.gov.za/work-and-business/doing-business-with-the-city/tenders-rfqs-and-supply/tenders-awarded/): **150 PDFs** (150 links, 0 errors after one retry of a timed-out file; about 82 MB; registers from 2016 to 2026). robots.txt (`User-agent: * / Allow: /`) was checked first; one request at a time with a 2-second pause and an identifying user agent. They are stored in a private folder outside the repo for the owner to read and are **never committed**. A private manifest in a private folder outside the repo (SHA-256 `5a5259a9…1fc4`) records the count and, per file, the URL, size, SHA-256 and retrieval time. They are not parsed or used for any count in this revision.

**Q10/Q11 Public data is public data.** The owner's answer replaces City option (i): City of Cape Town register facts may be published, each cited to the City document it comes from. The public site stays labelled **DRAFT**. If challenged, the answer is that it is a draft built only from the public record, presented as found. For the record, once: the City's website terms (§3 S7, §11) do not permit redistribution of its content without the City's express written permission; the owner has decided to publish anyway, and the permission letter to the City remains drafted for him to send. Nothing is published under this revision; the export and site changes need their own CHG and the explicit authorisation on the exact head.

### 13.3 Proposal: recording the 192 bare-name rows (Q6)

On the DEV data, 192 award rows (157 distinct names) carry no legal-form suffix in any source and have no City cross-link (supplier legal-form classification `no_suffix`). A bare name can be a company written without its suffix, or a sole proprietor trading under a personal name, which a reader cannot tell apart. Proposal (for a later build CHG; nothing changes here):

1. **Every row is recorded and shown** as an award: buyer, award date, usable value, tender reference and title, all from eTenders (CC BY 4.0), with links to the eTenders source.
2. **Legal form: "Unknown"** with the fact label **Unknown** and the reason "no legal-form suffix in any source". No age indicator (it needs a juristic supplier, §6).
3. **Name display.** The supplier name is shown only after the two-person check (supplier legal-form classification) finds that it is not a personal name. Until then the row shows "Supplier name pending check", so no personal name is exposed. If the owner prefers, the fixed-length mask (§13.2) can be used instead.
4. **Two-person check queue.** The 157 names go through the existing queue, ranked by usable value; each check records only the outcome (`not_personal`, `personal`, `unclear`) and the date, in the git-ignored local file. A `personal` outcome keeps the name withheld; `unclear` stays pending.
5. **Upgrade path.** A row leaves the Unknown state only on a sourced suffix (a later City register, a public document under part 1, or an owner lookup that matches under §5), never on a guess.
6. Counts in the public method page: rows recorded, rows with legal form Unknown, names pending check.

### 13.4 Proposal: neutral, sourced indicator list (Q7)

Rules for every indicator: it is a pattern in the public record that may merit a closer look, never a finding about anyone. It cites its source documents, states counts and dates rather than adjectives, carries "Right of reply: pending", and uses the wording below. The private churn notes C1–C6 (§7) stay private; C4's threshold is now fixed at 3 (owner, reported). The thresholds marked "proposed" were accepted by the owner as proposed (§13.6 D, closed). DEV measurements are counts on the 291 rows (one buyer, City of Cape Town; award dates 2021-08-20 to 2025-11-07).

| Id | Indicator | Definition | Data source | Threshold | Public wording (template) | DEV measurement | Status |
|---|---|---|---|---|---|---|---|
| I1 | Repeat awards to one supplier | Number of awards and total usable value to the same supplier (same `name_key`; same registration number once looked up) at one buyer, per municipal financial year (1 July to 30 June) and per rolling 365 days | eTenders OCDS (S1); City register (S7) cited per award | Shown for every supplier with 2 or more awards; highlighted at 3 or more in one financial year (proposed) | "This supplier received N awards (R X usable value) from [buyer] in financial year YYYY/YY. Source: [links]. This is a count from the public record." | 224 suppliers: 17 with 2 awards and 3 with 3 awards in one financial year; none with more | Ready to build |
| I2 | Awards just under a procurement threshold | Two or more awards to the same supplier at one buyer within 30 days, each below the competitive-bidding threshold for that kind of buyer, together at or above it | eTenders OCDS values; threshold from the Municipal SCM Regulations as amended (§15.3) | Metro: R750 000 (VAT included); 30-day window (proposed) | "N awards to this supplier from [buyer] within D days were each below the R750 000 competitive-bidding threshold for a metro and together total R X. Source: [links]." | 0 windows. Only 4 rows with a usable value are below R750 000, because eTenders mostly carries competitive bids; whether OCDS values include VAT is Unknown | Built only with a quotation-level source; Unknown until then |
| I3 | Deviations and contract expansions | An award made through a deviation from the normal procurement process (Municipal SCM Regulation 36), or a contract expanded or varied above the limit in the applicable Treasury instruction | City reports of deviations to council and the notes to its annual financial statements; OCDS contract amendments where present | Any listed deviation tied to an award by tender reference; any expansion above the cited limit | "The [buyer] reported this award as a deviation under SCM Regulation 36 in [document, page]." / "The contract value was increased by P% on [date]. Source: [link]." | Not measured: no deviation or amendment source held | Source survey needed (own CHG). Regulation 36 text: Reported, Unconfirmed (§15.3); expansion limits: Unknown |
| I4 | Registered shortly before the bid closed | Company registration date within 365 days before the tender's closing date | Registration date from an owner CIPC lookup (§4); closing date from OCDS `tender.tenderPeriod.endDate` | 365 days (proposed) | "Registered in YYYY; the bid closed on [date]. Sources: CIPC lookup (registration year), eTenders." Only the year is public (Q1); the day gap stays internal | Closing date present on 278 of 278 releases behind the 291 rows; registration dates: none yet (no lookups returned) | Ready once lookups return |
| I5 | Deregistered or in liquidation at award | An award dated after a dated public notice of final deregistration, winding-up or liquidation of the winner | Dated public notices (Government Gazette S10, court or Master's notices); CIPC status from a lookup is undated and internal (§4.5) and never fires I5 | Notice dated before the award date | "A [notice type] dated [date] ([Gazette no., page]) concerns a company with this name and number; the award is dated [date]." | Not measured: no Gazette notices held | Needs the S10 survey (own CHG) |
| I6 | AGSA finding that names the award | An Auditor-General report or annexure that names the tender reference or contract | AGSA reports (S11), cited with page | Any finding that names the award | "The Auditor-General's [report, year, page] refers to this award: '[short quote]'." | Not measured | Needs the S11 survey; AGSA copyright terms Unknown, so link and quote briefly |
| I7 | Single-bid award | An award where the published bid-opening record shows one bid | OCDS `tender.numberOfTenderers`, or a bid-opening list published as complete | Exactly one bid, where the data shows it | "The published bid record lists one bid for this tender. Source: [link]." | `numberOfTenderers` absent on all 278 releases; a tenderer list is present on 24, with one entry on 21. Whether a one-entry list means one bid is Unknown (a list may carry only the winner) | Not enabled until a complete bid-opening record is confirmed |
| C4 | Young winners clustered at one buyer | As §7.2 | As §7.2 | 3 or more within 365 days (owner, reported) | Private churn note only (§7.3) | Not measured (no lookups yet) | Threshold fixed |

General wording on the method page (draft): "An indicator is a pattern in the public record that may merit a closer look. It is not a finding that anyone did anything wrong. Every indicator links to its sources, and each supplier named has a right of reply."

### 13.5 Knock-on recomputed (public data is public data; §13.6 B, C and E)

Counts from the same DEV outputs as §13.1 (`data/local/warehouse/awards_classified_chg_tw_002.jsonl`, 291 rows; the `.out.json` counts are unchanged). "Can show" means allowed under the owner's answers, subject to the POPIA gate; nothing is published under this RFC. "Before" is revision 7 as first drafted (`d4e6a239`); "after" applies the §13.6 answers.

| Measure | Under link-only (§13.1) | Revision 7, before §13.6 answers | After §13.6 B–E |
|---|---|---|---|
| Confirmed legal-form rows (66) shown with a legal form | 2 | 61 unmasked; 5 held rows only if the mask applied (open) | **61 unmasked** (59 City-derived, 2 OCDS) + **5 masked** (3 names; legal form as a category) = 66 |
| Of the 61 unmasked, award link label | n/a | 7 Confirmed, 54 Reported, Unconfirmed | 7 Confirmed, 54 Reported, Unconfirmed (unchanged) |
| City cross-links (59 Reported, Unconfirmed) shown | 0 | 54 (+5 if masked) | **54** with a row-level City citation + **5 masked** with a register-level citation |
| Lookup entities whose name can show | 1 | 45 (48 with Q5, masking open) | **45 unmasked + 3 masked = 48** |
| Personal-looking rows (27 rows, 14 names) | withheld | withheld (open, E) | **27 rows shown masked** (14 names); legal form Unknown; register-level citation |
| Rows shown masked, in total | 0 | 0 | **32 rows, 17 names** (5 held company rows + 27 personal-looking rows; = all 32 POPIA-held rows) |
| Bare-name rows (192 rows, 157 names) | not addressed | award facts shown, name pending the two-person check | unchanged: award facts shown, legal form Unknown, name pending the check (§13.3) |
| Name-mismatch rows (6 rows, 6 names) | withheld | withheld | **still withheld**, pending the two-person check |
| Rows with a Confirmed registration year after all lookups (§5) | 6, internal | 6, published with label | **at most 6**, published with label (§13.6 B); none of them is masked |
| Rows whose year would be Reported, Unconfirmed | 54, internal | 54 (59 with held), open | **59, internal** until confirmed (§13.6 B); a year that becomes Confirmed then shows on the 54 unmasked rows; the 5 masked rows never show a year digit; they show `Year: Unknown` or the `Year: ****, Reported, Unconfirmed` placeholder (§13.8, F) |
| Age band on Reported, Unconfirmed rows | internal | internal (Q2) | internal (Q2) |

Every one of the 291 rows is accounted for: 61 unmasked + 32 masked + 192 name-pending + 6 withheld = 291.

Revision 8: the year cell for each of these rows (Confirmed year, `Year: ****, Reported, Unconfirmed` placeholder, `Year: Unknown`, or the fixed masked-row text) is counted in §13.8. Today the placeholder shows on 0 rows; after all lookups, on at most 59 (54 unmasked + 5 held masked rows; §13.6 F).

**What this means for the public site.** The §13.1 conclusion (that the site would add little over eTenders) no longer holds. A later export CHG could show a sourced legal form on 66 of 291 rows (61 unmasked, 7 of them with a Confirmed award link; 5 masked), City cross-links with citations, Confirmed registration years from lookups as they return, and the indicators in §13.4. 32 rows show masked, 192 rows carry an Unknown legal form with the name pending the check, and 6 mismatched rows stay withheld.

### 13.6 New owner questions (revision 7) and answers

* **A. Numbering. Closed.** The reported Q8 ("8 yes, keep development structured") answers §13 Q9 (periodic part-1 checks) with a plain yes; the mapping was confirmed by the project lead.
* **B. Reported, Unconfirmed years. Closed** (owner, 22:30 SAST, reported, after briefly reconsidering it): publish only Confirmed registration years, each with its label. Reported, Unconfirmed years stay internal until they are confirmed, and then they show. This matches Q2 (Reported, Unconfirmed age bands internal).
* **C. Mask safeguard (Q5). Closed** (owner, 22:29 SAST, reported): a fixed-length mask with no extra identifying detail next to it, and the City citation at register level only. The mask also covers the 5 held rows of confirmed companies. Defined in §13.2.
* **D. Indicator thresholds (§13.4). Closed** (owner, 22:29 SAST, reported): I1 to I7 thresholds accepted as proposed (I1: 3 or more in one financial year; I2: 30 days and the metro threshold; I4: 365 days).
* **E. Personal-looking rows. Closed** (owner, 22:29 SAST, reported): the 27 personal-looking rows (14 names) show masked. **POPIA note:** these may be sole proprietors who are private individuals. The controls are the fixed-length mask, the register-level citation and no other identifying detail next to the mask (§13.2); the existing rule stays that no ID numbers, addresses or contact details are recorded or shown. The two-person check still runs on these names; its outcome is recorded locally only.
* **F. Year cell on masked rows (revision 8). Closed** (owner, 17 Nov 2026 23:09 SAST, given in the project lead's chat and received through an intermediary; the author and the second assessor have not heard it from the owner directly): the 5 held masked company rows show `Year: ****, Reported, Unconfirmed` wherever their year is Reported, Unconfirmed; the 27 personal-looking rows keep `Year: not shown (masked row)`. The author's recommendation (the fixed text on all 32) was not adopted. Details in §13.8.

### 13.7 Label rule: "Reported, Unconfirmed" (owner, 22:31 SAST, reported)

The owner's rule (17 Nov 2026 22:31 SAST, given in the project lead's chat and received through an intermediary; the author and the second assessor have not heard it from the owner directly): anywhere the label Reported is used, write **"Reported, Unconfirmed"**. It is one label (the comma is part of it), with the same meaning as before: stated by a source, or linked by name and buyer only, and not confirmed by a second independent detail. §13.6 B stands: only Confirmed registration years are published; Reported, Unconfirmed years stay internal until confirmed.

**Applied in this records-only commit:** the fact-label uses in this RFC and in the revision 7 lines of `STATUS.md`. Ordinary English uses of "reported", quotes of earlier merged RFCs and earlier STATUS history rows are unchanged.

**Not applied here (a follow-up build change, with its own CHG and authorisation).** Applying the label across code, data, UI and the other docs. Files and fields that carry the label today (grep of tracked files for `Reported`, 17 Nov 2026):

| Area | File | Field or use |
|---|---|---|
| Code | `tw/supplier_type.py` | link label set for `name_and_buyer_only` (`legal_form_fact_label`) |
| Code | `tw/export.py` | `LABEL_BY_LINK` (`name_and_buyer_only`), feeding `supplier_name_fact_label` in the public export |
| Code | `tw/classification_report.py` | label counts in the classification report |
| Code | `tw/lookup_pool.py` | entity `link` value (docstring and scoring) |
| Script and output | `scripts/count_chg_tw_004_lookup_pool.py`, `scripts/count_chg_tw_004_lookup_pool.out.json` | `link` value; keys of `eligible_by_link`, `award_rows_behind_eligible_by_link`, `batch1.by_link` |
| Tests | `tests/test_classification_chg_tw_002.py`, `tests/test_lookup_pool.py` | expected label values |
| Data (local, git-ignored) | `data/local/warehouse/awards_classified_chg_tw_002.jsonl`; `data/local/export/chg-tw-002/public_awards.csv` and `.jsonl` | `legal_form_fact_label`, `supplier_name_fact_label` |
| Proposed fields (this RFC, not built) | §5, §6, §10 | `registration_year_label`, `age_band_label` |
| Other docs | `docs/rfc/initial-source-survey.md`, `docs/rfc/supplier-legal-form-classification.md`, `docs/rfc/exact-registered-name-matching.md`, `docs/dev/supplier-classification-report.md`, earlier `STATUS.md` rows | label wording |
| UI | public site repo (`GrokForum/tenderwatch-site`) | any label text, once built |

`SOURCES.md` does not use the label today (grep: 0 hits); it is checked again in the build change.

### 13.8 Masked year placeholder (revision 8, records only)

**Provenance.** The owner's preference, 17 Nov 2026 22:41 SAST, given in the author's chat, in his own words: "show fully masked placeholders with Reported, Unconfirmed. That way it can be seen as being tracked while full privacy upheld. If that works, maybe do it. If it ends up being a screen full of junk, don't. Up to you." The author judged it workable in a single cell (below), and the project lead said to go ahead (as reported). the second assessor has not heard the preference from the owner directly.

**Rule (refines §13.6 B; the published-year rule is unchanged).** The year sits in one column, one cell per award row, with no extra rows or blocks:

| Internal year label | Year cell shows exactly |
|---|---|
| Confirmed | `Year: YYYY, Confirmed` (the year with its label) |
| Reported, Unconfirmed | `Year: ****, Reported, Unconfirmed` |
| Unknown (no year) | `Year: Unknown` |

The placeholder never carries any digit of the year: the four asterisks are fixed. A Reported, Unconfirmed year still stays internal (§13.6 B); the placeholder shows only that a year is being tracked. When the year becomes Confirmed, the cell switches to the Confirmed form.

**Masked-name rows (owner's answer to F, 17 Nov 2026 23:09 SAST, given in the project lead's chat and received through an intermediary; the author and the second assessor have not heard it from the owner directly).**

* **5 held masked company rows (3 names):** the same year-cell rules as unmasked Reported, Unconfirmed rows, and never a year digit. Before a lookup, and when a lookup returns `not_found` or `several_matches`, the cell shows `Year: Unknown`, as on unmasked rows. When a lookup returns `found` with a Reported, Unconfirmed year, it shows `Year: ****, Reported, Unconfirmed`. These rows have Reported, Unconfirmed links (name and buyer only), so they never show a Confirmed year (§5). `Year: Unknown` before a lookup is accurate (no year is held) and contradicts nothing: §13.2 bars a year digit on masked rows, not the Unknown label.
* **Recorded once:** on these rows, the placeholder shows that an owner lookup returned a result for that masked name; the owner accepted this.
* **27 personal-looking rows (14 names):** always `Year: not shown (masked row)`. They are never looked up (no suffix, §4.2), so no other text would be accurate.
* The author's earlier recommendation (the fixed text on all 32 masked rows) was not adopted.

**Screen check ("a screen full of junk").** The placeholder adds no rows or blocks. On today's data it shows on 0 rows (no lookups returned); after all lookups (the 45 eligible entities plus the 3 held names under Q5) it shows on at most 59 of 291 rows, in the one year column.

**Counts (DEV data, 291 rows; nothing published).**

Each column is one group of rows; every column and the total add up as shown (Unm. = unmasked with a sourced legal form; Pend. = name pending the two-person check; Held = held masked company rows; Pers. = personal-looking masked rows; Wh. = name-mismatch rows withheld, no cell).

*Today (no lookups returned):*

| Year cell | Unm. | Pend. | Held | Pers. | Wh. | Total |
|---|---|---|---|---|---|---|
| `Year: YYYY, Confirmed` | 0 | 0 | 0 | 0 | 0 | 0 |
| `Year: ****, Reported, Unconfirmed` | 0 | 0 | 0 | 0 | 0 | 0 |
| `Year: Unknown` | 61 | 192 | 5 | 0 | 0 | 258 |
| `Year: not shown (masked row)` | 0 | 0 | 0 | 27 | 0 | 27 |
| Row withheld (no cell) | 0 | 0 | 0 | 0 | 6 | 6 |
| **Total** | **61** | **192** | **5** | **27** | **6** | **291** |

*After all lookups return `found` (upper bound for the placeholder):*

| Year cell | Unm. | Pend. | Held | Pers. | Wh. | Total |
|---|---|---|---|---|---|---|
| `Year: YYYY, Confirmed` | at most 6 | 0 | 0 | 0 | 0 | at most 6 |
| `Year: ****, Reported, Unconfirmed` | at most 54 | 0 | at most 5 | 0 | 0 | at most 59 |
| `Year: Unknown` | at least 1 (the JV row) | 192 | 0 | 0 | 0 | at least 193 |
| `Year: not shown (masked row)` | 0 | 0 | 0 | 27 | 0 | 27 |
| Row withheld (no cell) | 0 | 0 | 0 | 0 | 6 | 6 |
| **Total** | **61** | **192** | **5** | **27** | **6** | **291** |

A lookup that returns `not_found` or `several_matches` moves a row from the first two lines to `Year: Unknown`; the totals stay 291.

*Change from revision 8 as first pushed (`f3259ee2`):* the placeholder's upper bound is now 59 (was 54); `Year: not shown (masked row)` is now 27 (was 32); `Year: Unknown` today is now 258 (was 253).

**Follow-up build fields (own CHG and authorisation; nothing built here).** `registration_year_display` (new public text field holding the exact cell text above); `registration_year` and `registration_year_label` stay internal except on Confirmed rows; the mask flag (`popia_hold` / masked display) together with the supplier legal-form classification classification (held company row vs `looks_like_personal_name`) chooses the year cell: held company rows follow the unmasked rules (never a digit), personal-looking rows always get the fixed text; a lookup `result` (`found`, `not_found`, `several_matches`) drives placeholder versus `Year: Unknown`; `tw/export.py` (public row builder and `LABEL_BY_LINK`), `tw/lookups.py` (proposed, §10), the public export `data/local/export/…/public_awards.csv` and `.jsonl` schema, tests (`tests/test_classification_chg_tw_002.py` and new tests: no digit ever appears in a placeholder cell or on any masked row; a held masked row shows `Year: Unknown` before a lookup and on `not_found` or `several_matches`, and the placeholder on `found` with a Reported, Unconfirmed year; a held masked row never shows a Confirmed year; a personal-looking row always shows `Year: not shown (masked row)`; the year-cell counts add up to the row count), and the year column on the public site.

## 14. change assessment

Independent checks: **the first assessor** (project lead) and **the second assessor**, four checks (expert, shadow, charter, drift). Two passing independent checks are required on the exact head; each iteration and its outcome is recorded in the pull request. A PASS is not an authorisation to merge, build or publish; only the owner gives that, on the exact head. A build needs its own CHG and authorisation.

**Result:** pending.

## 15. Legal basis (for the RFC now; later for the site's sources and method page)

All sources below were opened by the author on **17 Nov 2026**. Acts Online (acts.co.za) is a private consolidation; its wording was cross-checked against the Act as published in the Government Gazette (copy hosted by Parliament). Labels: **Confirmed** = wording read in the opened source; **Reported, Unconfirmed** = seen only in a secondary copy; **Unknown** = not established. No legal view is taken: the provisions are quoted as found.

### 15.1 Name, registration number and legal form (Companies Act 71 of 2008)

* **s32(4)** (Confirmed): "Every company must have its name and registration number mentioned in legible characters in all notices and other official publications of the company, including such notices and publications in electronic format as contemplated in the Electronic Communications and Transactions Act, and in all bills of exchange, promissory notes, cheques and orders for money or goods and in all letters, delivery notes, invoices, receipts and letters of credit of the company."
  Source: https://www.acts.co.za/companies_act_2008/32_use_of_company_name_and_registration_number (accessed 17 Nov 2026). Same wording in the Act as published, Government Gazette No. 32121, Notice No. 421, 9 April 2009: https://www.parliament.gov.za/storage/app/media/Acts/2008/Act_71_of_2008_Companies_Act.pdf (accessed 17 Nov 2026; file SHA-256 `6387b2fd…dd40`).
* **s32(1)(a)** (Confirmed, same sources): a company must "provide its full registered name or registration number to any person on demand".
* **s11(3)(c)** (Confirmed): "a company name, irrespective of its form or language, must end with one of the following expressions, as appropriate for the category of the particular company: (i) The word "Incorporated" or its abbreviation "Inc.", in the case of a personal liability company. (ii) The expression "Proprietary Limited" or its abbreviation, "(Pty) Ltd.", in the case of a private company. (iii) The word "Limited" or its abbreviation, "Ltd.", in the case of a public company. (iv) The expression "SOC Ltd." in the case of a state-owned company. (v) The expression "NPC", in the case of a non-profit company."
  Source: https://www.acts.co.za/companies_act_2008/11_criteria_for_names_of_companies (accessed 17 Nov 2026); same wording in Gazette No. 32121. s11(3)(b) ("(RF)") reads differently in the two: the consolidation adds "restricting or prohibiting the amendment of any particular provision of the Memorandum". Which amending Act made that change: Unknown (not opened).

### 15.2 The companies register is public (Companies Act and Companies Regulations, 2011)

* **s187(4)** (Confirmed): "The Commission must— (a) establish and maintain in the prescribed manner and form— (i) a companies register; and (ii) any other register contemplated in this Act, or in any other legislation that assigns a registry function to the Commission; (b) receive and deposit in the registry any documents required to be filed in terms of this Act; (c) make the information in those registers efficiently and effectively available to the public, and to other organs of state; …"
  Source: https://www.acts.co.za/companies-act-2008/187_functions_of_commission (accessed 17 Nov 2026); same wording for s187(4)(a) and (c) in Gazette No. 32121. This confirms the s187(4)(c) citation on CIPC's privacy page that §4.6 labelled Reported, Unconfirmed.
* **s187(5)** (Confirmed, same sources): "Subject to the provisions of subsections (6) and (7), any person, on payment of the prescribed fee, may— (a) inspect a document filed under this Act; …". **s187(6)**: "Subsection (5) does not apply to any part of a filed document if that part has been determined to be confidential, or contain confidential information, in accordance with section 212."
* **s186(1)(b)** (Confirmed, https://www.acts.co.za/companies_act_2008/186_commission_objectives and Gazette No. 32121): an objective of the Commission is "the maintenance of accurate, up-to-date and relevant information concerning companies, … and the provision of that information to the public and to other organs of state".
* **Companies Regulations, 2011** (Confirmed): Government Notice No. R. 351, Government Gazette No. 34239 (Regulation Gazette No. 9526), 26 April 2011, made under s223 of the Act. The brief's reference is verified. Sources: https://www.gov.za/sites/default/files/gcis_document/201409/34239rg9526gon351.pdf (Part A, title page; SHA-256 `4daa96e5…e490`) and https://www.gov.za/sites/default/files/gcis_document/201409/34239rg9526gon351d.pdf (Part D; SHA-256 `a790ebe5…3663`), both accessed 17 Nov 2026.
  * **Reg 174(1)** (Gazette p. 157): "A regulatory agency must keep any register required in terms of the Act in an official language of the Republic, in a manner sufficient to provide an adequate information base to— … (b) provide simple and efficient access to the public to information required to exercise any right in terms of the Act, or any other applicable law."
  * **Reg 177(1)** (Gazette p. 160): "Any person, upon payment of the prescribed fee, may inspect or copy any record of a regulatory agency— (a) if it is not restricted information; …". Reg 176(2) lists the five classes of restricted information (confidential information under s212, a complainant's identity, complaint material, internal deliberative documents, and records a public body may withhold under PAIA).
* **s26** (Confirmed, https://www.acts.co.za/companies_act_2008/26_access_to_company_records, accessed 17 Nov 2026): it gives access to records held **by a company** (for example its Memorandum of Incorporation and director records), not to CIPC's register. It is not the provision that makes the register public.

### 15.3 Procurement thresholds and deviations (for the indicators in §13.4)

* **Municipal SCM Regulations, regulation 19(b), as substituted on 14 Dec 2023** (Confirmed): "no requirement for goods or services above an estimated transaction value of— … (iii) R750 000 (VAT included), in the case of a metropolitan municipality, may deliberately be split into parts or items of lesser value merely for the sake of procuring the goods or services otherwise than through a competitive bidding process." The same notice sets the competitive-bidding threshold for a metro above R750 000 (VAT included) in regulation 12(1)(d)(iii). Source: Notice No. 4198, Government Gazette No. 49863, 14 December 2023, https://mfma.treasury.gov.za/RegulationsandGazettes/Municipal%20SCM%20Amendment%20Regulations.pdf (accessed 17 Nov 2026; SHA-256 `abf57842…05af`). It amends the regulations published under General Notice No. 868 of 30 May 2005.
* **Regulations 32 and 36** of the Municipal SCM Regulations (Government Gazette No. 27636, 30 May 2005): the brief's "s32 and s36 of the MFMA" are read as these regulations (32: goods and services under contracts secured by other organs of state; 36: deviation from, and ratification of minor breaches of, procurement processes). Titles and regulation 36 wording seen only in search-result extracts of municipal SCM policies that reproduce them (the policies were not opened): **Reported, Unconfirmed**. The Gazette text was not opened (the National Treasury page links a different file under that title): **Unknown**.
* **Contract expansion limits** (MFMA Circular 62, and the PFMA-side Treasury instruction): not opened, **Unknown**. Seen only as 20% (construction) and 15% (other) in a search-result extract of a municipal SCM policy (not opened): Reported, Unconfirmed.

### 15.4 What stays Unknown

* Whether ss187(4)–(5) and regs 174 and 177, which make the register available and allow inspection and copying, permit **republication** of what a CIPC lookup shows, given CIPC's website terms §4(3) and §4(7) (§4.6). No legal view taken: Unknown. The letter to CIPC Legal Services stays drafted for the owner to send.
* Whether regs 174, 176 and 177 have been amended since 26 April 2011: not checked, Unknown.
* The City's website terms (§3 S7) are website terms, not statute; how they interact with the public-access provisions above: Unknown, no legal view taken.

### 15.5 Draft text for the sources and method page (not published; a later site CHG)

"TenderWatch SA is a DRAFT built only from the public record and presented as found. Award data comes from the National Treasury eTenders portal (Creative Commons BY 4.0) and from the City of Cape Town's published award registers, each cited to its document. A company's legal form comes from its name, which the Companies Act requires to end with an expression such as "(Pty) Ltd" (s11(3)(c)), and every company must print its name and registration number on its notices and publications (s32(4)). The Companies and Intellectual Property Commission must make the information in its registers efficiently and effectively available to the public (Companies Act s187(4)(c); Companies Regulations, 2011, reg 174(1)(b)). Indicators are patterns in the public record, not findings about anyone. Private individuals are not identified."

---
*POPIA check: PASS. No supplier or personal names; counts only; examples invented. No ID numbers, contact details or addresses. CIPC fields limited to registration number, registration date and status. Revision 7: the mask example is the owner's own, is reproduced as reported, and matches no supplier name in the DEV data (checked: no name of that length with that first and last letter); the downloaded City PDFs are outside the repository.*
