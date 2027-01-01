# Water-tanker lead: Tshwane tanker spend, water losses and sabotage claims, with a metro comparison (research RFC)

**Status:** DRAFT (RFC only). Branch water-tanker research branch. Opened as a draft pull request for review. Not merged, not published. Merge needs two passing results (the first assessor and the second assessor) on the same head and the explicit authorisation; the POPIA independent check must also pass it.
**Environment:** DEV. Documentation only: this file. No code, data file, pin, host list, workflow, built page, `robots.txt`, CNAME or setting changes. Nothing is sent to the site repository.
**Pre-change SHA (rollback base):** `6772971393b60d9665eb5b278e703f41db3189c3` (`origin/main`, 9 Dec 2026, Africa/Johannesburg).
**Date:** 9 Dec 2026 (Africa/Johannesburg). All research was done on this date from one network.
**Repo:** https://github.com/GrokForum/tenderwatch-sa
**Owner ask:** explicit authorisation of 9 Dec 2026 18:06 (Africa/Johannesburg), received through an intermediary: research the "water-tanker mafia" lead, City of Tshwane first; tanker awards and spend against reported leakage and sabotage; sourced facts only; sabotage claims labelled "Reported, Unconfirmed"; open as an RFC in a draft PR; no merge, no publish.
**Numbering:** `water-tanker research`. 026 is the latest on `origin/main`; 025 is held by an open draft PR; 027 is held by a parallel change in flight (fresh data run). Provisional if another PR takes 028 first. The RFC lives in `docs/rfc/` because that is this repository's RFC folder; there is no `changes/` folder in this repository, and none is created.

Rollback is git: close the pull request, or check out the pre-change SHA. Nothing live changes.

## Goal

Answer four questions with labelled, dated, linked facts, so the owner can decide whether TenderWatch should carry a water-tanker context panel, and whether the "mainly Tshwane" premise holds:

(a) Tshwane water-tanker awards and spend per financial year; (b) Tshwane water losses; (c) reported sabotage used to justify tanker spend; (d) the other seven metros, where sources allow.

## Rules applied

- Free, public, unauthenticated sources only; `robots.txt` read before fetching files from a host (one exception, disclosed under "Robots incident"). No login, no paywall bypass. Paywalled articles are cited only for their free headline and standfirst.
- Labels: **Confirmed** (official record opened), **Reported** (credible outlet, or an official body quoting a party's own submission), **Alleged** (an allegation made in an official forum), **Disputed** (sources conflict), **Unknown** (no source found). Every sabotage claim without an official record is "Reported, Unconfirmed".
- A supplier and an award are matched only when at least two details agree. This file names no supplier. Supplier-level detail from official award lists, and the companies named in media, are held in the git-ignored local DEV folder for review only.
- Percentages marked "derived" were computed here from official volumes or rand amounts in the cited source.
- Financial years run July to June.

## Findings

### (a) Tshwane tanker awards and spend

**Official award record (Confirmed).** The City's awarded-tenders page (https://www.tshwane.gov.za/?page_id=16229) linked 18 award files on 9 Dec 2026, which were fetched with verified TLS (the host's `robots.txt` returned HTTP 404, so no paths are restricted). Of 298 award rows, 2 are water-tanker awards: batches 3 and 4 of one Human Settlements tender for the hire of 10 000–15 000 litre drinking-water tankers for informal settlements, as and when required, for three years from 15 February 2025, awarded on 7 February 2025. The two batches list 32 supplier entries (31 unique names). **No contract value, rate or ceiling is published.** Batches 1 and 2 are not in any file linked today: **Unknown**.

**eTenders OCDS (Confirmed, nil).** The pinned OCP mirror (Feb 2017 to 19 Sep 2026) has 255 Tshwane releases, 10 of them with awards, and **0** water-tanker releases for Tshwane. Across all buyers it has 126 tanker-keyword rows, 4 of them from metros (Johannesburg Water 2, eThekwini 1, Cape Town 1), none with a usable award value. The live eTenders OCDS API returned HTTP 500 for every request on 9 Dec 2026 (known instability), so 19 Sep to 9 Dec 2026 is **Unknown**.

**Spend by year.**

| FY | Tshwane tanker spend | Label | Source |
|---|---|---|---|
| 2021/22 | R47m | Reported | SAHRC Gauteng water inquiry report (PDF dated 29 Oct 2026, released 2 Nov 2026), City section, citing the City's written submission: https://sahrc.org.za/index.php/publications/638-inquiry-report-into-the-state-of-water-and-sanitation-service-delivery-in-gauteng-2/viewdocument/638 |
| 2022/23 | R74m | Reported | SAHRC (as above) |
| 2023/24 | R140m (SAHRC; News24), or R322.95m including R179.9m of invoices unpaid in that year (the executive mayor, 23 Oct 2025) | **Disputed** | SAHRC; Business Day, 23 Oct 2025: https://www.businessday.co.za/news/2025-10-23-tshwane-mayor-nasiphi-moya-refutes-r777m-water-tanker-spending-claim/ |
| 2024/25 | R777m (a purchase-order extract; SAHRC records it as expenditure; Parliament's SCOPA records the City calling it "a R777 million scandal"), or R441.1m (R621m paid less R179.9m prior-year accruals; the executive mayor, who says R156m of the R777m was cancelled, duplicate or unprocessed orders) | **Disputed** | SAHRC; SCOPA draft report on metro hearings (PDF dated 1 Oct 2026), §5.10: https://groundup.org.za/media/uploads/documents/draft_report_on_hearings_with_metropolitan_municipalities.pdf ; EWN, 23 Oct 2025: https://www.ewn.co.za/tshwane-municipality-disputes-that-it-spent-r777m-on-water-tankers-in-one-year |
| 2025/26 | R362m (SAHRC report text; a TimesLIVE summary of the same report gives R326m) | Reported (inconsistent) | SAHRC; TimesLIVE, 2 Nov 2026: https://www.timeslive.co.za/news/south-africa/2026-11-02-municipalities-must-stop-spending-money-on-water-tankering-says-sahrc/ |
| 2026/27 | About R126.7m contracted-tanker budget (proposed), stated as 79% below peak; 35 to 41 City-owned tankers | Reported (budget, not spend) | Sowetan, 1 Jun 2026: https://www.sowetan.co.za/news/2026-06-01-tshwane-and-emfuleni-spend-nearly-r190m-on-water-tankers/ ; SABC, 19 Apr 2026: https://www.sabcnews.com/sabcnews/tshwane-metro-buys-41-tankers-to-address-hammanskraal-water-crisis/ |
| Any year | Audited, line-item tanker expenditure | **Unknown** | Not found in a free AFS or AGSA document |

**Payees named in media (Reported, not matched).** Two outlets and one political party's submission name 4 companies as large Tshwane tanker payees (reported amounts from R1.7m to R125m in one year). Two are reported as owning no tankers, and two are reported as linked to city political office-bearers. **0 of 4** appear as a tanker award in the City's published award lists. One shares its name with the holder of a non-tanker Water and Sanitation contract extension in the same lists, but no registration or CSD number is published in either source, so whether it is the same entity is **Unknown**. Under the two-detail rule, no match is recorded. Sources: Sunday Times, 14 Mar 2026: https://www.sundaytimes.timeslive.co.za/news/2026-03-14-the-anc-bigwigs-who-truck-water-but-have-no-tankers/ ; Sunday Times, 11 Apr 2026: https://www.sundaytimes.timeslive.co.za/politics/2026-04-11-tanker-bonanza-rdp-homeowner-receives-r95m-tshwane-water-payment/ ; a political party's request of 13 Oct 2026: https://www.politicsweb.co.za/news/da-demands-investigation-into-tshwanes-water-tanker-mafia-cilliers-brink

**Investigations (Tshwane).**
- SCOPA §5.10 (Reported): the City "engaged the SIU to investigate historical transactions". No proclamation number was found, so whether there is a proclamation is **Unknown**.
- The executive mayor ordered an independent forensic investigation on 23 Oct 2025 (Newsday, 23 Oct 2025: https://newsday.co.za/south-africa/8127/tshwane-mayor-challenges-r777-million-water-tanker-figures/). Outcome: **Unknown**.
- A Public Protector complaint (Business Day, 26 Oct 2025) and a section 106 request to the Premier (13 Oct 2026) were filed by a political party. Outcomes: **Unknown**.
- Official, but not about tankers: SIU Proclamation R138 of 2023 covers Rooiwal wastewater works procurement (about R147.8m irregular; 13 disciplinary and 6 criminal referrals), per SCOPA §5.12. The SIU statement of 7 Dec 2026 lists Rooiwal as an active water-sector matter: https://www.sanews.gov.za/south-africa/siu-recovers-more-r569-million-cash-assets-2012 . Rooiwal's failure is the stated reason for permanent tankering in Hammanskraal (the City, 23 Oct 2025: R84m for Hammanskraal tankering and R24m for Rooiwal farmers; Reported: https://centralnews.co.za/tshwane-mayor-moya-denies-r777m-water-tanker-spend-reveals-actual-figure-of-r610m-amid-investigations/).
- An earlier tanker tender was cancelled before award on 18 Jun 2024 over leaked evaluation documents (Reported: https://www.thesouthafrican.com/news/tshwane-cancels-water-tanker-tender-over-corruption-concerns/).

### (b) Tshwane water losses

| Measure | Value | Label | Source |
|---|---|---|---|
| No Drop 2023 water balance | System input 361.7 Mm³/a; non-revenue water (NRW) 117.9 Mm³/a = **32.6%** (derived) | Confirmed | DWS data in parliamentary reply RNW3499, Annexure A, 13 Dec 2023: https://static.pmg.org.za/RNW3499-2023-12-13-ANNEXURE-A.pdf |
| Physical losses, June 2023 | 25.4% | Confirmed | Minister of Water and Sanitation, written reply, 7 Nov 2025: https://www.pa.org.za/speech/410695267 |
| Audited AFS 2023/24, note 65 | NRW **34.4%** (June 2024); 113.4 Mm³; R1.331bn (2022/23: R1.116bn) | Confirmed | https://lg.treasury.gov.za/supportingdocs/TSH/TSH_Financial%20Statement%20Audited_2024_Y_20250320T133152Z_tsakanin.pdf |
| AGSA 2024/25 | Water losses **R1.699bn = 39.1%** of water purchased (technical R1.359bn; non-technical R339.95m) | Confirmed (AGSA as reported to Parliament) | SCOPA draft report §5.10 |
| DWS, 31 Mar 2026 | NRW 33.1% | Reported (official, quoted by SAHRC) | SAHRC report |
| City dashboard | 42.6% (12-month average) | Reported (party claim; dashboard not opened) | Politicsweb, 13 Oct 2026 (as above) |

**Tie to tanker spend (derived, 2024/25 only, where both sources cover the same year):** tanker spend of R441m to R777m against R1.699bn of AGSA-reported water losses. Tanker spend was therefore equal to about **26% to 46%** of the value of water lost. The City reported "no water" complaints rising from 14 988 (2023/24) to 23 746 (2024/25), up 58% (Reported, Newsday, 23 Oct 2025). No source ties tanker spend to specific outages or sabotage incidents: **Unknown**.

### (c) Sabotage claims (Tshwane)

| # | Claim | Label | Source |
|---|---|---|---|
| 1 | A suspended metro-police inspector testified that criminals vandalise reservoirs and pump stations so that illicit tanker operators can sell water drawn from hydrants. He was answering procurement allegations against himself at the time. No company was named. | **Alleged** (sworn testimony at the Madlanga Commission, 23 Apr 2026); untested | EWN, 23 Apr 2026: https://www.ewn.co.za/water-tanker-mafia-suspended-tmpd-inspector-reveals-modus-operandi-behind-infrastructure-sabotage |
| 2 | The then utilities MMC said pipes and valves had been tampered with in several areas, and that the City relied on police to investigate. | Reported, Unconfirmed | EWN, 1 Aug 2024: https://www.ewn.co.za/2024/08/01/water-tanker-mafia-creating-instability-in-tshwane-so-they-can-benefit-outa |
| 3 | A former MMC alleged deliberate vandalism to create demand for tankers; a City spokesperson said there was no proof of sabotage. | Reported, Unconfirmed; **Disputed** | Scrolla, 30 Jan 2025: https://scrolla.africa/tanker-mafia-cash-in-on-tshwanes-water-crisis/ |
| 4 | Armed attackers vandalised the Temba wastewater works in Oct 2024. No official source links this to tankers. | Reported, Unconfirmed | Mail & Guardian, 1 Aug 2025: https://mg.co.za/the-green-guardian/2025-08-01-water-mafias-its-like-working-in-a-war-zone-say-municipal-workers/ |
| 5 | In its own evidence to the SAHRC, under "vandalism, theft, sabotage and security", the City cites only illegal connections (with a weekly removal programme). The SAHRC found that no conclusion on tanker-procurement corruption could be reached on the evidence before it. | Confirmed (official report) | SAHRC report |
| 6 | A SAPS case, arrest, charge, court record or SIU finding linking any tanker supplier to sabotage in Tshwane | **Unknown** (none found) | — |

No supplier is named as a saboteur, and none may be: no official record names one.

### (d) Metro comparison and the "mainly Tshwane" premise

| Metro | Tanker spend (rand, FY) | Label | NRW, No Drop 2023 (derived) | Latest reported loss (source in cell) |
|---|---|---|---|---|
| eThekwini | R102.6m (2020/21) rising to **R814.8m (2024/25)**; R657m irregular expenditure linked to misuse of procurement regulations; about R1.8bn over five years (Reported) | Confirmed (SCOPA §6.9) | **56.2%** | 58.7%, R2.92bn (AGSA 2024/25, SCOPA §6.9) |
| Tshwane | R47m (2021/22) rising to R441m–R777m (2024/25), then R362m (2025/26) | Disputed / Reported (above) | **32.6%** (lowest, level with Cape Town) | 39.1%, R1.699bn (AGSA 2024/25, SCOPA §5.10) |
| Johannesburg | About R130m a year over five years (Johannesburg Water's submission to the SAHRC); R130.5m (2024/25) and R93.8m (2025/26 to January) (City); more than R650m over five years (GroundUp). A R263m tanker contract was declared invalid by the High Court in Dec 2025, with an appeal pending (Reported). | Reported | 44.2% | 32.9%, about R2.8bn (2024/25, SCOPA §7.2). SAHRC gives 44.8% and R2.82bn, and DWS gives 47.3% NRW (Mar 2026); the bases differ, so this is **Disputed** |
| Ekurhuleni | R34.2m (2023/24), R35.1m (2024/25), R20.6m (2025/26 to May) (City); average R32.4m a year (SAHRC) | Reported | 35.8% | 25.4%, R1.27bn (City to SAHRC); DWS gives 29.8% NRW (Mar 2026) |
| Buffalo City | R48.5m, Jan 2021 to Mar 2024, while 16 of its 18 own tankers were awaiting repair; the AG second assessorised outsourced tankers (News24, 4 Apr 2025: https://x.com/News24/status/1908221909575127374) | Reported | 36.3% | Unknown |
| Cape Town | **Unknown** | Unknown | 32.7% | Unknown |
| Nelson Mandela Bay | **Unknown** | Unknown | 45.4% | Unknown |
| Mangaung | **Unknown** | Unknown | 46.0% | AGSA could not verify the R495.5m of water distribution losses disclosed (SCOPA §3.1) |

Sources for the table: the SCOPA draft report and the SAHRC report (as above); RNW3499 Annexure A (as above); Sowetan, 25 May 2026: https://www.sowetan.co.za/news/2026-05-25-listen-gauteng-municipalities-reliance-of-water-trucks-is-becoming-too-costly/ ; GroundUp via allAfrica, 8 Jun 2026: https://allafrica.com/stories/202606080382.html ; Daily Dispatch, 28 Jan 2025: https://www.dailydispatch.co.za/news/2025-01-28-bcm-ratepayers-cough-up-r485m-for-water-delivery-bill/ ; NovaNews, 2 Oct 2026: https://novanews.co.za/da-billboard-attacking-water-tanker-mafia-removed-after-ethekwini-officials-threaten-legal-action/ . National context: the AG reported that 59 municipalities spent R2.32bn on water tankering in 2023/24, R419m of it irregular (Reported; The Citizen, 2 Dec 2025: https://www.citizen.co.za/news/agsa-reports-r2-32bn-municipalities-water-tanker-expenditure/).

**Verdict on "mainly Tshwane": not supported by the evidence.**
- On the only year where Parliament's record covers both metros (2024/25), eThekwini's tanker spend (R814.8m, Confirmed) was at least equal to Tshwane's highest figure (R777m, Disputed), and well above Tshwane's lower figure (R441m).
- eThekwini also carries R657m in tanker-linked irregular expenditure, an active SIU water-and-sanitation proclamation (248 of 2025), and the worst water losses of any metro.
- Tshwane had the lowest NRW of the eight metros in No Drop 2023 (32.6%, level with Cape Town at 32.7%). In 2024/25 its audited losses (39.1%) were below eThekwini's (58.7%) and above the figures reported for Johannesburg (32.9% on the AGSA basis) and Ekurhuleni (25.4%).
- Tshwane's distinguishing features are the steepest rise (about R47m to R441m–R777m in three years), unresolved disputes over its own figures, and the most detailed media reporting of politically connected payees.
- Johannesburg (about R130m a year, plus a court-invalidated R263m contract) and Ekurhuleni (about R35m a year) are smaller but not negligible.
- Spend for Cape Town, Nelson Mandela Bay and Mangaung is Unknown, so the ranking is incomplete.
- Fair framing: **a multi-metro problem in which Tshwane and eThekwini have the largest documented tanker bills**, not a Tshwane-mainly problem.

## Overlap with the planned PoliceWatch portal

Flag these for cross-linking only after that portal's own review and POPIA pass. No linking is done here.

1. Madlanga Commission testimony by a suspended metro-police inspector about tanker-linked sabotage (police conduct and procurement).
2. Media reports that tanker payees are linked to political office-bearers (a deputy mayor who is also the finance MMC, and a regional party treasurer). These are allegations about politicians and are Reported only.
3. Weekly joint metro police, emergency services and SAPS operations against illegal connections (the City's evidence to the SAHRC).
4. Any future SAPS, Hawks or NPA case on infrastructure sabotage. None was found in Tshwane on 9 Dec 2026.

## Gaps, and what would need a login or PAIA

- **Audited tanker expenditure per metro and year:** Unknown. The route is AGSA management reports or the metro's own annual report notes; check each 2024/25 annual report as it is published.
- **Tshwane supplier-level payments (the payment ledger for tanker vendors, 2021/22–2025/26)**, the forensic investigation report ordered on 23 Oct 2025, and the batch 1 and 2 award lists: not public. This needs a **PAIA request** to the City.
- **Johannesburg Water tanker suppliers since 2024:** Johannesburg Water told a journalist to file a **PAIA request**.
- **eThekwini top-10 tanker providers and five-year payments:** requested by SCOPA. Watch for publication on PMG before considering a PAIA request.
- **SIU engagement on Tshwane tankers (proclamation or not):** Unknown. Watch the Government Gazette and SIU statements.
- **CSD supplier detail** (ownership, tanker fleet) needs a CSD login. **CIPC director data** needs a CIPC login. Both are excluded without the owner's explicit authorisation, and director data would also need a POPIA review.
- **eTenders OCDS API**, 19 Sep to 9 Dec 2026: HTTP 500 on 9 Dec 2026. Retry under the weekly refresh path; no workaround.
- **No Drop 2023 full report** on `ws.dws.gov.za`: that host's `robots.txt` disallows generic agents, so it is not used. The per-metro volumes come from the parliamentary annexure instead.
- Cape Town, Nelson Mandela Bay and Mangaung tanker spend: no free source found.

## Robots incident (disclosed)

At about 18:09 (Africa/Johannesburg) on 9 Dec 2026, the No Drop Watch Report 2023 PDF on `ws.dws.gov.za` was downloaded once, in the same command that first read that host's `robots.txt`. The robots file disallows all paths for generic agents. The only use of the file was one text search for metro names; no figure was read or kept. The copy was deleted within the minute, and nothing in this RFC comes from it. Corrective rule for any future collector: read and evaluate `robots.txt` in a separate step before fetching anything else from a host.

## POPIA

- This file names no supplier and no private person.
- Public officials appear by role only.
- Media items that name a political office-bearer's spouse, or describe a company owner's home, are cited by link only; those details are not repeated here or in the local DEV folder.
- Supplier names from the City's official award list (31 unique) and the 4 media-named companies stay in the git-ignored DEV folder, as indicators from source and never as findings of wrongdoing.
- Verdict for this file: PASS, pending the POPIA independent check.

## What changes, what stays

- **Changes:** `docs/rfc/water-tanker-research.md` (this file) only. `STATUS.md` is not edited.
- **Stays:** every build input, pin, schema, workflow, licence file, built page, `robots.txt`, `noindex`, DRAFT markers, the site repository, and the live site, which remains stamped 19 Oct 2026.

## Proposed next step (needs its own reviewed change and an explicit authorisation)

A neutral **"Water tankers: what is known"** context panel on the DRAFT site.
- It would carry aggregates only, per metro and year, each with its label and source link, and Unknown shown as Unknown.
- It would carry no supplier names until a supplier is matched to an official award on two details.
- It would carry no sabotage attribution without an official record.
- It would go behind the same build gates as other context.

This RFC does not propose any PAIA request. Sending one is a recorded decision.

## How success is proven

- Every figure above carries a label and a dated source link.
- The diff against the pre-change SHA touches only this file.
- `public-content scanner --base origin/main` shows no new finding from this file.
- The test suite still passes (counts in the pull request body).

## Seen, not touched

- `docs/SOURCE_REGISTER.md` (row SR-TSH, §5.3) records TLS failure for `www.tshwane.gov.za` as of 3 Dec 2026. On 9 Dec 2026 the host verified TLS and served the award page and files. The register is not edited here; refreshing that row is a separate change.
- The eTenders OCDS API instability is already recorded in `SOURCES.md`.

## Approval

This RFC grants no merge, publish, ingest or PAIA request.

| Role | Name | Head approved | Date | Result |
|---|---|---|---|---|
| Author | author | | | |
| the first assessor | independent check | | | |
| The second assessor | independent check | | | |
| POPIA independent check | independent check | | | |
| Change authority | Owner | | | |
