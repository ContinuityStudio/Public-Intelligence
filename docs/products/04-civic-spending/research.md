# 04 Civic spending: research report

Question: **"Where does public money go, and what did it deliver?"**
MVP on the board: 1 department, 1 year, budget plus tender awards, shown as a money-trail view.
Jurisdiction: South Africa, City of Cape Town first.
Research date: 8 December 2026. Every source in section 5 was opened or queried on that date unless marked otherwise.

Note on method: the web search budget ran out part-way through this research. After that, claims were checked by opening known official URLs and by querying the data directly. Where something could not be checked, it is marked "(unverified)".

---

## 1. Summary

- **Verdict: go with changes.** For Cape Town the data is better than the plan assumed. The City publishes its full budget in National Treasury's A-schedule workbook. That workbook includes a project-level capital list (table SA36) with project numbers, wards and GPS points. The City also publishes its own tender award decisions (17,967 rows) and quotation (RFQ) awards (92,013 rows) through an open ArcGIS API. The MVP should be built on the City's own data, not the national eTenders feed.
- **Best data:** (1) the CCT 2025/26 adopted and adjusted budget workbooks (Water & Sanitation operating spend R14.94 bn; capital R4.93 bn across 127 funded projects); (2) the CCT tender awards and RFQ awards feature services; (3) National Treasury's Municipal Money API for actual spend by function (quarterly).
- **The known risk is confirmed: there is no shared key between budget and contracts.** None of the 17,967 tender decisions mentions a capital project number (CPX). The tender layer also has no directorate field. Of 206 water-related tender decisions in FY2025/26, only 13 state a fixed value and 41 a rates-based budget value. Links between budget and contracts will be few, and most will be fuzzy or manual. The product has to show link coverage openly.
- **eTenders OCDS is not enough for Cape Town.** Municipalities do not have to share data with eTenders. The City had about 303 tenders on the portal, against 1,153 City tender decisions in FY2025/26 alone. The OCDS API returned HTTP 500 for every date query on 8 Dec 2026. The latest monthly bulk file was July 2026.
- **Biggest value:** a public, checkable view, per directorate, of budget → actual spend → awards → projects by ward. It would state honestly how much of the money can be traced. No existing South African tool joins a metro's own budget to its own award data. Municipal Money shows totals only. eTenders shows procurement only.
- **Biggest risk:** reputational and legal harm from supplier-level outputs. Some suppliers are natural persons, and POPIA also protects juristic persons. Concentration or repeat-award signals can easily be read as accusations of corruption. Supplier-level patterns should wait for legal review. The MVP should publish directorate-level totals and concentration indices, with no ranking of named suppliers.
- **Context:** local government is weak on procurement nationally. The AGSA found R40.14 bn of irregular expenditure in 2024-25, 87% of it caused by procurement and contract-management non-compliance. Cape Town is one of only two metros with an unqualified opinion. That makes it a good, low-conflict place to build and test the method before moving to weaker metros.

## 2. The problem in South Africa

**Scale (Auditor-General, MFMA 2024-25 general report, tabled 24 June 2026) [1][2]:**
- Local government managed an estimated **R622.56 bn** expenditure budget in 2024-25. Municipalities also received R99.92 bn in equitable share and R59.46 bn in grants.
- Only **39 municipalities (15%)** received clean audits. Together they managed about 8% of the local government budget. **No metro** received a clean audit.
- Municipalities and their entities have incurred **R145.21 bn** of irregular expenditure since 2021-22, of which **R40.14 bn** was in 2024-25 alone. **87%** of it came from non-compliance with procurement and contract-management law. 40% of auditees were qualified on, or still investigating, the completeness of their irregular expenditure figures, so the real totals may be higher.
- The AGSA audited **10,830 awards worth R65.12 bn**. **216 municipalities (85%)** did not comply with procurement legislation, and the non-compliance was material at 60%. This led to R32.03 bn of irregular expenditure in one year.
- Accountability is weak. Of R117.93 bn of irregular expenditure dealt with since 2021-22, **99% was written off**. Only R1.21 bn has been recovered or is being recovered.
- National Treasury's MFMA compliance report (13 May 2026) puts the national balance of unauthorised, irregular, fruitless and wasteful expenditure at **R268.13 bn** for 2024/25, up from R264.10 bn. These figures are pre-audit [3].

**Budget transparency is high, but participation is low.** In the Open Budget Survey 2023, South Africa scored 83/100 on transparency (4th of 125 countries), but only 35/100 on public participation and 76/100 on oversight [4]. IBP's current South Africa page shows 86 / 19 / 81. The page does not say which survey round these come from, so this is (unverified as to round) [5]. In short, the documents exist, but citizens rarely use them.

**Cape Town specifically [1]:**
- The City received an unqualified audit opinion with findings, the same outcome as in 2020-21. Only Cape Town and eThekwini had unqualified opinions on their own financial statements.
- The AGSA rated the City as one of two metros with good financial health indicators. It was the only metro without material findings on performance reporting.
- The AGSA still reported, as unresolved, one award of R3.63 m to a supplier in which an employee's close family member or business associate had an undisclosed interest. It also described a City forensic investigation, completed in September 2024, into procurement in the urban waste directorate. That investigation led to disciplinary steps and a referral to SAPS.
- Water & Sanitation is the City's second-largest vote: **R14.94 bn of R71.68 bn** budgeted operating spend in 2025/26 (20.8%), plus **R4.93 bn of R12.79 bn** of the capital programme (38.5%). This comes from the City's adopted budget workbook, tables A3, A5 and SA36 [6].
- Capital under-spending is a delivery signal. For 2024/25, the W&S capital budget was adjusted to R4.71 bn, but the full-year forecast was R3.89 bn (about 83%) [6].

**Why it matters:** water is the first slice of Public Intelligence (product 05 Infrastructure). Being able to say "this much was budgeted for water in your ward, this much was spent, these contracts were awarded, and this much of the money we can and cannot trace" links residents' service complaints to the public money meant to fix them. That is the step missing from today's portals.

**Law is changing.** The Public Procurement Act 28 of 2024 has been passed, but it takes effect only when its regulations are in force. Draft General Regulations were open for comment until 15 July 2026 [7][8]. The Open Contracting Partnership's submission notes that the Act requires open publication of procurement data, but the draft regulations contain no open-data clause and no list of fields to publish [9]. Until the Act starts, the MFMA applies. MFMA s75 already requires each municipality to post its budgets, quarterly reports and "all supply chain management contracts above a prescribed value" on its website [10].

## 3. Who needs it

| User group | Real use case | What they need from us |
|---|---|---|
| Ward councillors and ward committees; the City's subcouncils | Prepare for budget hearings (IDP/budget comment in April–May). Check what capital money is planned for their ward and whether it was spent. | SA36 projects by ward, with the budget shown next to the actual spend where it can be traced. Plain-language notes. |
| Community organisations, e.g. the Asivikelane coalition (IBP SA) | Asivikelane already tracks water, sanitation and refuse in informal settlements across 10 municipalities. Its analysis finds that metros allocate too little to informal settlements [5]. | Ward- and project-level water capital, plus awards for sanitation services (for example, the container and portable toilet tenders in the City's award data). |
| Journalists (e.g. GroundUp, amaBhungane) | Check a tip quickly: is there a contract? Who decided it, when, and at what value? Was it extended or changed? | A searchable list of award decisions with links back to the original source records. Change history (the "Expansion", "Amendment" and "Deviation" decisions in the City data). |
| Oversight bodies: the Council's public accounts committee (exact name unverified), AGSA, Western Cape Provincial Treasury, Parliament's SCOPA | Find where to look: deviations, emergency awards, repeat extensions, and unspent capital. | Indicators shown as "signals for review", with the method documented. |
| Small suppliers and business chambers | Understand who wins work in their sector and how open the market is. | Concentration (HHI) and number of suppliers per directorate and commodity group. No naming and shaming. |
| Researchers and students (e.g. UWC Dullah Omar Institute, UCT) | Test the link between budgets and delivery across years. | Clean downloadable tables, a link table with confidence levels, and version history. |
| The City itself | Its open-data team can see how its data is used and fix gaps, for example by adding a directorate to the tender layer. | Data-quality feedback through the corrections pathway. |

## 4. Existing work

| Project | Who | What it does well | Gap left |
|---|---|---|---|
| **Municipal Money** (municipaldata.treasury.gov.za) | National Treasury with OpenUp | Every municipality's budget, actuals, capital, grants, audit opinions and UIFW expenditure. Open API with OLAP cubes. Updated quarterly [11]. | Totals by function or item only. No projects, no contracts, no suppliers, no wards. |
| **vulekamali** | National Treasury with IMALI YETHU | National and provincial budgets, infrastructure projects, budget documents [12]. | Not municipal. CKAN API unreachable on 8 Dec 2026. |
| **eTenders Transparency Portal** + **Procurement Payments Dashboard** | National Treasury OCPO | OCDS data from 2021, an API and bulk files. New payments dashboard from BAS + CSD for national and provincial departments [13]. | Municipalities share voluntarily (partial). Payments dashboard does not cover municipalities. Disclaimer: "must not be used for any critical decision making". |
| **AGSA MFMA reports and interactive site** | Auditor-General | The authoritative findings per municipality [1][14]. | PDFs and an interactive site; no structured bulk download found. Annual, with a ~1-year lag. |
| **Asivikelane** | IBP South Africa and partners | Resident-reported service data linked to metro budget analysis [5]. | Survey-based. Does not trace procurement. |
| **PSAM** (Rhodes University) | Public Service Accountability Monitor | Long track record of social-accountability monitoring, e.g. its analysis of Makana's near R1 bn of irregularities (July 2026) [15]. | Eastern Cape focus. Case work, not a reusable data tool. |
| **Corruption Watch, Open Secrets, amaBhungane** | NGOs and investigative media | Investigation, whistle-blower intake, litigation [16][17][18]. | Case-by-case. Not systematic public data. Their remit includes accusing wrongdoers, which we must not do. |
| **OpenUp** | Civic tech NPO | Built Municipal Money and vulekamali. Runs PMG and Wazimap [19]. | No current procurement tool seen on its homepage (8 Dec 2026). |
| **Dullah Omar Institute (UWC)**, Multilevel Government programme | University | Local government law and finance research; Local Government Bulletin [20]. | Research, not data products. |
| **Open Contracting Partnership** (international) | NGO | OCDS standard, Data Registry (holds SA's feed [21]), a guide to 73 red flags [22], the **Cardinal** red-flag library [23], the Budget Breakdown extension for linking budgets [24]. | Not local. Its Lift programme is "not currently active" [25]. |
| **Government Transparency Institute / opentender.eu** | Research institute | Corruption-risk indicators from procurement data (EU-wide) [26]. | Europe-focused. opentender.eu blocked automated access (not opened). |
| **USAspending.gov** | US Treasury | The reference model for linking budget accounts to awards, enabled by a law (the DATA Act) that requires shared award IDs [27]. | Shows that linking needs a legal mandate for shared identifiers. SA has none at municipal level. |
| **OpenSpending / Fiscal Data Package** | Open Knowledge | An open format for budget and spend data [28]. | Generic tooling. |

**The gap Public Intelligence can fill:** a reproducible, metro-level "money trail" with an honest **link-coverage score**. It would join (a) the City's own budget workbook, at vote and project level, (b) actuals from Municipal Money, (c) the City's own award decisions and RFQs, and (d) project wards and GPS points. Every link would carry a recorded method and confidence. Nobody does this today. It also feeds product 05 (water service requests by ward).

**Potential partners:** IBP South Africa (Asivikelane, water and sanitation in informal settlements); OpenUp (built Municipal Money, knows the API); the City of Cape Town open data team (data fixes); Open Contracting Partnership (method, red-flag guidance, PPA advocacy); PSAM (methods for social-accountability monitoring).

## 5. Data sources

Access types: open API / open file / registered / restricted. "Verified" means opened or queried on the date shown.

| Source | Publisher | URL | Access type | Format | Coverage and update frequency | Licence | Verified? (date) | Quality notes |
|---|---|---|---|---|---|---|---|---|
| **CCT Approved Budgets** (current year: adopted + adjustments) | City of Cape Town | https://cctegis.maps.arcgis.com/home/item.html?id=e03847be3bc844d9af97ee4f42337e74 | Open file | ZIP → XLSX (NT A-schedule workbook: A1–A10, SA1–SA38, `LGDB_EXPORT` sheet) | Listing still shows **2025/26** adopted budget (June 2025) and adjustments of Aug 2025, Jan 2026 and Mar 2026. Updated per budget event. 2026/27 not yet on the portal. | CCT open data Terms of Use: no named open licence; "as is" [29] | Yes, downloaded and parsed (8 Dec 2026) | A3 = operating spend by vote; A5 = capital by vote; **SA36 = 2,762 capital projects** with project number (CPX), ward/subcouncil/"City-Wide"/"Corp Inf", GPS. SA36 W&S total (R4,926,374,373) **matches** A5 Vote 13, so the sum check passes. Headers say "R thousand" but values are in rand: check units. Only ~97 of 278 W&S projects have a ward number. |
| **CCT Historic Budget Data** | City of Cape Town | https://cctegis.maps.arcgis.com/home/item.html?id=3c0e59cbe9154976a5546c0c8d9ad2d1 | Open file | ZIP → XLSX | 2011/12 to the previous year (gap: 2021/22 and 2022/23 not in the listing) | Terms of Use | Yes (8 Dec 2026) | The item's download file name (2024-25) does not match its title; pin by item ID. |
| **CCT Tender Awards 2021 to October 2026** | City of Cape Town (SCM) | https://services6.arcgis.com/nyYfO9SxHU2ChQd9/arcgis/rest/services/Tender_Awards_2021_to_2026/FeatureServer/0 | Open API (ArcGIS REST) | JSON / CSV / GeoJSON (non-spatial table) | 17,967 decisions, 27 Jun 2021 – 26 Oct 2026; contracts above the RFQ threshold. Older years in separate files (2013–2022). Roughly monthly. | Terms of Use [29] | Yes, full download (8 Dec 2026) | One row per **bid committee decision**, not per contract. 1,957 of 2,149 references have several decisions. **No directorate field.** Vendor blank in 38.6%, fixed value blank in 90.1%, rates-based budget blank in 58.9%. Values are text ("R167 445 657.02"). Decision types: award, preferred bidder, expansion, amendment, deviation, cancellation. "Not Applicable"/"N/A" used as vendor names. |
| **CCT Requests for Quotations Awarded** | City of Cape Town | https://services6.arcgis.com/nyYfO9SxHU2ChQd9/arcgis/rest/services/Requests_for_Quotations_Awarded_2020_to_April_2026/FeatureServer/0 | Open API | JSON / CSV | 92,013 orders, Jan 2020 – 5 Dec 2026, despite "April 2026" in the service name. Orders below R750,000 (threshold raised from R200,000 on 14 Dec 2023). | Terms of Use | Yes, full download (8 Dec 2026) | Has **Directorate**, commodity group, supplier, B-BBEE level, value. **104 distinct directorate spellings** (e.g. "Water and Waste", "WATER & SANITATION", plus commodity text put in the directorate field). Some B-BBEE values are 5-digit numbers (data-entry errors). Some supplier names are natural persons or numeric vendor IDs. Monthly counts uneven (May 2026: 43 rows). FY2025/26 W&S: 542 orders, R36.7 m, so RFQs are a tiny share of W&S spend. |
| **CCT Open Tenders** | City of Cape Town | https://cctegis.maps.arcgis.com/home/item.html?id=5ab2395a5dbd4fa7a0a7de8f76b79a37 | Open file | XLSX | Latest data April 2025 | Terms of Use | Yes, metadata only (8 Dec 2026) | Appears stale (last modified May 2025). |
| **CCT Open Data Portal** (hub) | City of Cape Town | https://odp-cctegis.opendata.arcgis.com/ | Open API (Hub search API) | — | — | Terms of Use [29] | Yes (8 Dec 2026) | No SDBIP, performance or project-milestone datasets found by searching "SDBIP", "capital projects" or "performance". |
| **Municipal Money API** | National Treasury + OpenUp | https://municipaldata.treasury.gov.za/api/cubes (docs: /docs) | Open API | JSON / CSV (OLAP cubes) | All municipalities. v1 2008/09–2018/19; v2 (mSCOA) from 2019/20. Quarterly; docs say "latest 2026 Q2 data", and the API holds FY2026/27 budgets plus partial actuals. Cubes include `incexp_v2`, `capital_v2` (function codes 4201 Water Treatment, 4202 Distribution, 4203 Storage, 4304 Waste Water…), `grants_v2`, `uifwexp`, `audit_opinions`. | Free to use, "subject to the Terms of Use" (no named licence) [11] | Yes, queried CPT (8 Dec 2026) | "Only as complete and trustworthy as that provided by the municipality"; corrections arrive as later adjustments; treat nulls as 0; never mix v1 and v2. Aggregating across items double-counts. Always cut by item. |
| **eTenders OCDS API** | National Treasury OCPO | https://ocds-api.etenders.gov.za/swagger/ (spec: /swagger/v1/swagger.json) | Open API | OCDS 1.1 JSON | From May 2021 (policy says data scope 1 Apr 2022 onward). Endpoints `/api/OCDSReleases` (dateFrom and dateTo required, up to 20,000 per page) and `/release/{ocid}`. | Spec says PDDL; portal home says CC BY 4.0. **Conflicting**: treat as CC BY 4.0 (attribute) [13][21] | Partly: spec loads, but **every date query returned HTTP 500** (8 Dec 2026). The earlier URL `/swagger/index.html` returns 404. | Municipalities need not share. City of Cape Town listed as a buyer (~303 tenders on the dashboard). The July 2026 bulk file held 849 releases, 8 from CCT, 42 with awards. Its header shows "PageNumber=4", so it may be one page only (unverified). The earlier note "twice daily" is not confirmed; OCP's registry retrieves monthly. |
| **eTenders bulk monthly files** | National Treasury OCPO | https://data.etenders.gov.za/Home/ReleasesFiles | Open file | JSON / CSV / XLSX per month | 31 months listed; **latest July 2026** (about a 4-month lag) | As above | Yes, July 2026 JSON downloaded (8 Dec 2026) | See above. Publication policy: "not guaranteed to be accurate… must not be used for any critical decision making or legal purposes" [13]. |
| **OCP Data Registry: South Africa feed** | Open Contracting Partnership (re-publishing NT) | https://data.open-contracting.org/en/publication/143 | Open file | JSONL.gz / CSV / XLSX | Feb 2017 – Sep 2026; retrieved monthly; 35,309 tenders, 9,551 awards, 1,691 contracts; implementation stage empty | PDDL | Yes (8 Dec 2026) | Cleaner, stable mirror. Notes duplicate releases and a missing `parties` array in most processes [21]. Best fallback while the NT API fails. |
| **Procurement Payments Dashboard** | National Treasury OCPO | https://data.etenders.gov.za/Home/SpendData | Open (dashboard) | Interactive | National and provincial payments from BAS + CSD | Not stated | Page loads (8 Dec 2026); no export tested | Does not cover municipalities. Useful later for products 07 and 09 (provincial health and education). |
| **vulekamali** | National Treasury + IMALI YETHU | https://vulekamali.gov.za/datasets | Open file; CKAN API at data.vulekamali.gov.za | CSV / XLSX / PDF | National and provincial budgets; per budget cycle | Not checked | Site yes; **CKAN API did not respond** (8 Dec 2026) | Not needed for the Cape Town MVP. |
| **AGSA MFMA 2024-25 general report** | Auditor-General SA | https://www.agsa.co.za/storage/app/media/reporting/mfma-2025/mfma_report_2024_25.pdf (index: https://www.agsa.co.za/reports/mfma-reports) | Open file | PDF (+ interactive site mfma-2025.agsa.co.za) | Annual; tabled 24 Jun 2026 | Not stated (public report) | Yes, PDF downloaded and text extracted (8 Dec 2026) | No structured download found. Metro chapter names City findings. Use for context only, not in the MVP. |
| **MFMA (Act 56 of 2003)** | Parliament / gov.za | https://www.gov.za/sites/default/files/gcis_document/201409/a56-03.pdf | Open file | PDF | — | Public law | Yes (8 Dec 2026) | s75 website publication duties. |
| **CCT SDBIP and quarterly performance reports** | City of Cape Town | capetown.gov.za (exact URL not found) | Open file (expected) | PDF | Quarterly | — | **No (unverified)**: guessed URLs returned 404 | Needed for the "what did it deliver" part. Required to be published by MFMA s75. |
| **Central Supplier Database (CSD)** | National Treasury | https://secure.csd.gov.za/ | Restricted (registered suppliers and officials) | — | — | — | Login page only (8 Dec 2026) | No public bulk or API found. |
| **CIPC company register / beneficial ownership** | CIPC | — | Restricted | — | — | — | Per earlier research (28 Nov 2026), not re-checked | No free bulk data. The BO register is not public. Do not plan ownership analysis. |
| **Product 05 service requests** (context for "delivery") | City of Cape Town | see `docs/research/za-data-sources.md` §3 | Open API | GeoJSON / CSV | Jan 2023 – Dec 2026 | Terms of Use | Earlier (6 Dec 2026) | Can sit next to ward capital spend as context, never as proof of delivery. |

**Corrections to the earlier source list (`za-data-sources.md`):**
- CCT tenders are ArcGIS feature services, not CSV files, and include RFQ awards with directorate.
- The eTenders Swagger path has moved.
- The eTenders API is failing.
- The eTenders licence is inconsistent.
- The vulekamali CKAN API is unreachable.
- Municipal Money now holds FY2026/27.

## 6. Methods

**State of the art**
- **Standardised procurement data plus red flags.** OCP's red-flags guide (73 indicators, mapped to OCDS) [22] and its open-source **Cardinal** tool (v0.0.9, 29 Oct 2026; indicators such as single bid, short submission period, late bid won) [23]. Academic corruption-risk indices from the Government Transparency Institute [26]. Most need bid-level data (number of bids, disqualifications), which the City data does not have.
- **Linking budgets to awards.** Best practice is a shared identifier set by law: USAspending under the US DATA Act [27], or OCDS `planning.budget` with the Budget Breakdown extension [24]. Without a shared ID, linking relies on entity resolution and text matching (e.g. Splink, as the plan says), with human review.
- **Market concentration.** HHI and top-N share per buyer and commodity, number of distinct suppliers, and the share of value through deviations or emergencies.
- **Budget execution.** Original vs adjusted vs actual by vote and function, using Municipal Money amount types `ORGB` / `ADJB` / `ACT` / `AUDA`, the standard approach used in Treasury's own reports.

**Recommended method for the MVP (Water & Sanitation, FY2025/26: 1 Jul 2025 – 30 Jun 2026)**
1. **Budget layer.** Parse the adopted and March 2026 adjusted workbooks (A3, A5, SA36) for Vote 13. Run sum checks: SA36 must equal A5 (already confirmed for the adopted budget). Record units, since the "R thousand" header is wrong.
2. **Actuals layer.** Municipal Money `incexp_v2` and `capital_v2` for CPT, water and waste-water function codes, amount types ORGB/ADJB/ACT. Label the source "Section 71 return, pre-audit".
3. **Award layer.**
   - RFQs: filter by a normalised directorate. Build a mapping table for all 104 spellings, reviewed by a person.
   - Tender decisions: the dataset has no directorate. Classify each decision as water-related or not from its description, with an AI classifier (touchpoint C) plus keyword rules. Have a person review all positives and a sample of negatives, and publish precision.
   - Deduplicate decisions into a "contracting process" keyed on `TTS_Reference`, keeping each decision as a dated event (award → expansion → amendment).
   - Parse rand text into numbers. Keep "fixed value" and "rates-based budget value" in separate fields; never add them together.
4. **Link layer (`trail_link`).** Link SA36 projects to tender processes only where there is evidence: shared words in the description plus location or asset type, confirmed by a reviewer. Record `link_method` (manual / fuzzy text / none) and confidence. Expect low coverage.
5. **Outputs.**
   - (a) A money-trail "waterfall": budget → adjusted → actual → value we can trace to a named award. Show the **untraceable share** as a visible bar, not hidden.
   - (b) W&S capital projects by ward (only the ~97 projects with a ward number; "City-wide" and "Corporate" shown separately).
   - (c) Award activity: number of decisions by type (awards, expansions, deviations, emergencies), with values where given.
   - (d) Concentration for RFQs: FY2025/26 W&S HHI is about 263 (low) and the top-5 share 26.7%, with no supplier names in the first release.

**Known pitfalls and biases**
- **Decision ≠ contract ≠ payment.** A bid committee decision or a rates-based ceiling is not money spent. Never call award values "spending".
- **Term tenders.** Many water contracts are multi-year "term tenders" with rates, not fixed prices. A ceiling over several years cannot be placed in one year without assumptions.
- **Missing values are not zero.** 90% of tender decisions have no fixed value. Totals of award values are lower bounds only.
- **Reorganisation drift.** Directorates were renamed (e.g. "Water and Waste" became "Water and Sanitation"), and votes differ between years. Compare years only through a mapping table.
- **Selection bias.** Only decisions the City chose to publish are included. RFQs below R750k are complete only if the layer is complete; monthly counts suggest gaps.
- **Unit and sign errors** in workbooks, and double counting when summing Municipal Money items.
- **Pre-audit vs audited.** Section 71 actuals change after the audit. Show the vintage.
- **Survivorship in red flags.** A "single responsive bid" or "deviation" is a lawful category under the SCM regulations. Treat it as a signal only, as the governance rules already say.

**Showing uncertainty**
- Every total carries "known / estimated / unknown" parts, shown as stacked bars.
- A link-coverage percentage is shown on every money-trail page (rand linked ÷ rand budgeted).
- Link confidence (high / medium / low) appears on each link, and the method appears on hover.
- Value ranges are given where only ceilings are known.
- Pre-audit labels and "last updated" dates for each source.
- The precision of the water classifier is published.

## 7. Legal, ethical and safety risks

| Risk | Detail | Mitigation (fits the 03 governance principles) |
|---|---|---|
| **POPIA: natural persons** | Some supplier names in the RFQ and tender data are individuals (sole proprietors), and some are vendor ID numbers. POPIA covers "identifiable, living, natural" persons [30]. | Tag suppliers as company or possible individual using a legal-form pattern plus human review. Do not show names for possible individuals on the public role. The MVP shows no supplier names at all. |
| **POPIA: juristic persons** | POPIA's definition of personal information also covers "an identifiable, existing juristic person" [30]. Company data is therefore not automatically free of POPIA. | Rely on s15 (further processing of information from public records, compatible purpose), with data minimisation. Get a legal opinion before showing supplier-level data. The journalistic exclusion (s7) applies only "solely" to journalism under a code of ethics [31], so do not rely on it. |
| **B-BBEE level and race-linked data** | RFQ data includes supplier B-BBEE level, which is linked to ownership by race. | Do not analyse or display it in the MVP. Revisit with a reviewer only for aggregate "equitable procurement" questions. |
| **Data licences** | CCT terms name no open licence and disclaim accuracy [29]. Municipal Money says free "subject to Terms of Use" [11]. eTenders states PDDL and CC BY 4.0 at different places [13]. | Licence registry entry per source. Attribute all three. Ask the City in writing for an explicit open licence (e.g. CC BY 4.0) before public launch. Mirror the eTenders disclaimer. |
| **Defamation** | Showing "repeat awards" or "concentration" next to a company name can imply wrongdoing. South African law allows a reasonable-publication defence for the media, but a data platform still carries risk (unverified as applied to data platforms). | No supplier rankings in the MVP. Award-pattern outputs stored as `association` claims labelled "signal for review, not proof". Causal-language blocklist ("corruption", "irregular", "fraud", "inflated") unless quoting the AGSA verbatim with a citation. Right-of-reply and correction pathway before any supplier-level release. Pre-publication legal review (e.g. Media Defence or Legal Resources Centre, to be approached). |
| **Political sensitivity** | Cape Town is governed by a different party from national government. Comparisons with other metros, or timing near the 2026 local elections, can be read as partisan. | No ranking of metros or wards (governance rule). Publish method before results. Same template for every municipality. Neutral language. Advisory review by a non-partisan body such as IBP or the Dullah Omar Institute. |
| **Harm to communities** | A map of "capital spent per ward" can be read as "this community gets less", or used to stigmatise areas. | Show ward capital as absolute project lists with context (City-wide projects serve everyone). No per-capita ranking in the MVP. Sit it next to need indicators only after the method gate. |
| **Harm to officials** | Bid committee decision references are public, but naming officials is out of scope. | Do not ingest official names. Decision references are kept as identifiers only. |
| **Misuse of untraceable share** | "R10 bn untraceable" could be read as "R10 bn missing". | Use the label "not linkable from public data". Explain why (no shared ID, rates-based contracts, payments not published). |

## 8. Experts and reviewers to approach

Organisations and units only. Contact through their official channels.
- **National Treasury, Office of the Chief Procurement Officer**: owner of eTenders and OCDS. Report the API failure and licence conflict (public feedback address on the portal: cpo@treasury.gov.za) [13].
- **National Treasury, MFMA / Local Government Budget Analysis**: Municipal Money and the A-schedule format [11].
- **City of Cape Town**: open data team (portal "Policy and Strategy" / "Digital Transformation and Governance" item owners) and Supply Chain Management. Ask for a directorate and contract number in the tender layer, and an explicit open licence.
- **Auditor-General of South Africa**: method review of how audit findings are described [1].
- **International Budget Partnership South Africa** (Asivikelane): budget analysis for water and sanitation in informal settlements [5].
- **OpenUp**: technical review of Municipal Money use [19].
- **Open Contracting Partnership**: red-flag method review, Cardinal, PPA open-data advocacy [9][22][23].
- **PSAM, Rhodes University**: social-accountability method [15].
- **Dullah Omar Institute, UWC, Multilevel Government programme**: local government law and finance [20].
- **Government Transparency Institute**: corruption-risk indicator method [26].
- **Information Regulator**: POPIA guidance on public-record company data (https://www.inforegulator.org.za/).
- **Media Defence** and **Legal Resources Centre**: defamation and publication review [32][33].
- **Corruption Watch**: whether signals are useful to its intake, and safe referral pathways [16].

## 9. Funding angles

| Funder | Fit | Link | Status checked 8 Dec 2026 |
|---|---|---|---|
| **RAITH Foundation** (SA) | Strong. Long-term goal: "Government is more accountable, effective and responsive". Discretionary project grants of R100,000–R350,000; core grants up to 3 years. | https://raith.org.za/apply/ | Verified. The site has conflicting application windows (Core: Jan–Apr or 1 Feb–31 Mar). Confirm with RAITH. |
| **Ford Foundation**, Southern Africa office | Possible (civic engagement / governance) | https://www.fordfoundation.org/about/offices/southern-africa/ | Office page exists; current programme fit (unverified). Ford is reorganising ("The Transition Underway"). |
| **Open Society Foundations**, Africa | Possible (transparency, accountability) | https://www.opensocietyfoundations.org/ | Africa region page returned "page doesn't exist"; current SA programme (unverified). |
| **Luminate** | Possible (data and digital rights, civic tech) | https://luminategroup.com/ | Site live; Africa or SA open-call status (unverified). |
| **C.S. Mott Foundation**, Civil Society | Possible | https://www.mott.org/work/civil-society/ | Live; SA focus not shown on the page (unverified). |
| **National Lotteries Commission** (charities sector) | Needs registered NPO status; fit for civic-data work uncertain | https://www.nlcsa.org.za/ | Live. |
| **DG Murray Trust** | Weak or possible | https://www.dgmt.co.za/ | Live; fit (unverified). |
| Not a good fit now | **Hewlett** Gender Equity and Governance covers East and West Africa, Mexico and the US, not Southern Africa [34]. **Indigo Trust**: "Submission of proposals is currently by invitation only" [35]. **OCP Lift**: "not currently active" [25]. | | Verified. |

In-kind: OCP and OpenUp technical support; university student projects (UWC, UCT).

## 10. Feasibility against the 5 gates

| Gate | Status | Reasons |
|---|---|---|
| **Data** | **Risk** (pass for parts, fail for automated linkage) | Budget (A3/A5/SA36), actuals (Municipal Money) and awards (CCT tender + RFQ layers) are all open, machine-readable and current to Oct–Dec 2026 for Cape Town. But the tender layer has no directorate, 90% of decisions have no fixed value, there is no budget–contract key, and the eTenders API is failing. Delivery evidence (SDBIP and quarterly reports) was not located. |
| **Method** | **Risk** | Budget execution and RFQ concentration are standard and safe. The budget-to-contract link needs human review and will have low coverage. Water classification of tender descriptions needs measured precision. A domain reviewer is not yet named. |
| **Value** | **Pass** | No current tool joins a metro's budget, actuals and award decisions with link coverage shown. There is clear demand from ward committees, Asivikelane-type coalitions and journalists, and a direct tie to product 05 (water). |
| **Safety** | **Risk** | Natural-person suppliers, POPIA juristic-person scope, defamation through implied wrongdoing, political timing. All can be handled by keeping the MVP at directorate level, with no supplier names and legal review before stage 2. |
| **Upkeep** | **Risk** (manageable) | ArcGIS service names do not match their contents ("April 2026" holds Dec 2026 data), so pin item IDs and alert on schema change. Budget workbooks change once or twice a year, Municipal Money quarterly. The directorate spelling map and link review need ongoing human time. Estimate 6–10 hours a month after build (estimate, unverified). The eTenders API is unreliable; use the OCP registry mirror if needed. |

## 11. Recommended changes to the MVP and open questions

**Recommended changes**
1. **Use City data first, OCDS second.** Change the MVP from "OCDS awards + budget programmes" to "CCT budget workbook + Municipal Money actuals + CCT tender decisions and RFQs". Use eTenders/OCDS only to cross-check (it covers a small share of City tenders).
2. **Choose Water & Sanitation, FY2025/26.** It matches the first slice (water). The year is complete, and the adjustment budget (Mar 2026) and Q4 Section 71 actuals exist. FY2026/27 is still running.
3. **Put "traceable share" at the centre of the output.** The headline is not "where the money went" but "how much of the R14.9 bn we can trace from public data, and why the rest cannot be traced". This turns the known risk into the main finding.
4. **Split the money trail into stages** (budget → adjusted → actual → award decision), and never add ceilings to payments. Add a `decision_event` entity to the core model, because City data is decision-based.
5. **Add SA36 project-by-ward as the "delivery" proxy for the MVP.** Plan the SDBIP/quarterly report extraction (touchpoint A) as stage 2.
6. **No supplier names and no supplier-level patterns in the first public release.** Concentration only as directorate-level HHI / top-5 share. Supplier pages only after legal review, a right-of-reply process and the safety gate.
7. **Write to the City and to OCPO.** Ask the City for an explicit open licence, a directorate and contract number on the tender layer, and a CPX↔tender reference list. Ask OCPO about the API 500 errors, possibly truncated monthly files, and the licence conflict. Treat their answers as data-gate evidence.
8. **Update `docs/research/za-data-sources.md`** with the corrections listed in section 5 (separate task; not done here).

**Open questions**
- Will the City release a link between capital project numbers (CPX) and tender references (TTS)? This one fact decides most of the link coverage.
- Where are the City's SDBIP and quarterly performance reports published, and in what format? (Not found.)
- What licence does the City's Open Data Policy (dated 3 Dec 2020, per the terms page) actually grant?
- Is the eTenders July 2026 file a single page of a larger result? Does the City publish all its tenders to eTenders, or only some?
- When will the Public Procurement Act regulations take effect? Will they add an open-data duty with required fields, which would greatly improve this product?
- Does showing company (juristic person) names from public award lists require any POPIA steps beyond s15? Needs a legal opinion.
- Who will be the named domain reviewer for the method gate (IBP SA, OpenUp, or a university unit)?

## 12. Cape Town scoping: can spending be a Phase 1 topic?

Card: [SEED-01](https://github.com/ContinuityStudio/Public-Intelligence/issues/49). Measured on 30 December 2026.

**Yes, for the planned capital budget only. It does not meet the coverage bar ([`03` §6.1](../../architecture/03-evidence-governance-controls.md#61-coverage-bar)) today.**
Table SA36 of the City's budget workbook names a ward for many capital projects. No source found gives actual spending,
operating spending or contracts by ward.

| Part of the bar | Can it be met? | Why |
|---|---|---|
| Ward-level indicator with history | Yes, in part | SA36 has a ward column. 39% of the 2025/26 capital budget names one ward. Older workbooks give history, with a gap for 2021/22 and 2022/23. |
| Links to Place, Topic and Source | Yes | Ward number, after matching old wards to the 2026 boundaries. |
| Epistemic status on every claim | Yes | The status follows the rule in `03` §6. The text must always say *planned*, not *spent*. |
| Gates, methods page and caveats | Not yet | The City's terms name no licence. A method reviewer must sign. |

### 12.1 What the ward column holds

| Location in SA36, adopted budget 2025/26 | Projects | Budget 2025/26 (R million) | Share |
|---|---:|---:|---:|
| One ward | 771 | 5,064 | 39% |
| City-Wide | 426 | 3,353 | 26% |
| Corp Inf (corporate infrastructure) | 1,217 | 1,550 | 12% |
| Areas (North, South, East, Central), subcouncils and other | 359 | 2,896 | 23% |
| **All** | **2,773** | **12,863** | **100%** |

- The project rows add up to the workbook's own total for the parent municipality, R12,862,638,816.
- 113 wards have at least one project. The ten largest ward projects hold R2,649 million, 52% of all ward money. The
  largest is the Potsdam wastewater works extension in ward 113 (R896 million), which serves a much larger area than its ward.
- Water and Sanitation: 97 of 278 projects name a ward, with R2,771 million of R4,926 million (56%).
- The 2024/25 workbook gives a similar share: 772 of 2,895 projects and R5,078 million of R12,106 million (42%).

**Problems found**

- **Do not use the GPS columns.** 180 of the 771 ward projects have a point south of 34.4°S, which is in the sea. Of
  the 500 points that fall inside a 2026 ward, 402 match the ward named. Use the ward column.
- **The header says "R thousand" but the values are in rand.**
- **The item "Approved Budgets" downloads the 2024/25 workbook**, in a file with "draft and approved" in its name. The 2025/26
  workbook is a separate item [6]. Pin the item ID, and check the year inside the file.
- **Ward numbers follow the boundaries in force when the budget was written.** The 2026 boundaries have 118 wards, two more
  than before. Do not join on the number alone.
- The March 2026 adjusted workbook was not measured here, because the download did not complete.

### 12.2 Sources for this topic

Details and links are in section 5. "City terms" [29] name no licence.

| Source | Grain | Link to place and time | Cadence | Licence | Use in Phase 1 |
|---|---|---|---|---|---|
| City budget workbook, SA36 | Capital project | Ward (39% of money), financial year | Adopted once a year, then adjustments | City terms | **First indicator** |
| City historic budgets | Capital project, where SA36 is included | Same, 2011/12 onward with a gap | Yearly | City terms | History. Check the ward column in each year first. |
| Municipal Money API (National Treasury, MFMA returns) | Municipality and function | No ward. Quarter and year | Quarterly | "Subject to Terms of Use" [11] | City-wide context: budget against actual |
| City tender awards | Award decision | No ward and no directorate. Decision date | About monthly | City terms | Not in Phase 1 |
| City quotation (RFQ) awards | Order | No ward. Order date | About monthly | City terms | Not in Phase 1 |
| eTenders OCDS | Tender | No ward | Unreliable API | Conflicting: PDDL and CC BY 4.0 [13] | Not in Phase 1 |

There is no shared key between a capital project number and a tender. So the topic cannot say who was paid for a ward project.

### 12.3 First indicator proposed

**Capital budget for projects that name the ward, in rand, by ward and financial year.**

- Always show the money that has no ward beside it: 61% in 2025/26.
- List the projects behind the number. The list is more useful than the total.
- Label it *planned*. It does not show what was spent or built.
- No amount per person and no ranking of wards. A bulk project serves many wards, and City-Wide money reaches all of them.
- Compare years in the same price terms, or state that amounts are not adjusted for inflation.

**Before building:** written permission from the City (the same request as for water), a check of the ward column in the older
workbooks, a ward-boundary crosswalk, an XLSX reader in the staging step, and a method reviewer.

Proposed registry entry. It is not loaded:

```yaml
id: cct_budget_2025_26
title: City of Cape Town consolidated approved budget 2025/26 (A-schedule workbook)
publisher: City of Cape Town
connector: file_drop
endpoint: https://cctegis.maps.arcgis.com/sharing/rest/content/items/5a97b46fa725475cb3a3d81b76b8f5e5/data
item_id: 5a97b46fa725475cb3a3d81b76b8f5e5
licence: City of Cape Town open data terms of use (https://www.capetown.gov.za/General/Terms-of-use-open-data)
legal_basis: open data publication by the City
geography: ward (where the project names one)
temporal_grain: financial year
personal_data: none
sensitivity: public
owner_domain: civic_spending
quality_notes: >
  ZIP with one XLSX. Table SA36: values are rand although the header says "R thousand".
  GPS columns are unreliable (180 of 771 ward projects are in the sea). Ward column also
  holds City-Wide, Corp Inf, areas and subcouncils.
```

## 13. Sources

All accessed 8 December 2026.

1. AGSA, *MFMA 2024-25 consolidated general report*: https://www.agsa.co.za/storage/app/media/reporting/mfma-2025/mfma_report_2024_25.pdf (index https://www.agsa.co.za/reports/mfma-reports; copy also at https://groundup.org.za/media/uploads/documents/MFMA-2024-25.pdf)
2. SAnews, "AG tables local government outcome reports for 2024-2025", 24 June 2026: https://www.sanews.gov.za/south-africa/ag-tables-local-government-outcome-reports-2024-2025
3. National Treasury, MFMA compliance report 2024/25 media statement, 13 May 2026: https://www.gov.za/news/media-statements/national-treasury-releases-municipal-finance-management-act-compliance-report
4. IBP, Open Budget Survey 2023, South Africa: https://www.internationalbudget.org/open-budget-survey/country-results/2023/south-africa
5. IBP, South Africa / Asivikelane: https://internationalbudget.org/where-we-work/south-africa/
6. City of Cape Town, Consolidated Budget Approved 2025 to 2026 (item 5a97b46fa725475cb3a3d81b76b8f5e5) and 2025/26 Adjusted Budget March 2026 (item 78c770f9fa1e467abd414e1e49577d08), via https://cctegis.maps.arcgis.com/home/item.html?id=e03847be3bc844d9af97ee4f42337e74
7. National Treasury, commencement of the Public Procurement Act: https://www.gov.za/news/media-statements/treasury-commencement-commencement-public-procurement-act-2024-13-aug-2024
8. National Treasury, Draft General Public Procurement Regulations 2026: https://www.treasury.gov.za/public%20comments/ProcReg/Draft%20General%20Public%20Procurement%20Regulations%202026%20for%20consultation%20ito%20section%2063(3)%20of%20Act.pdf and comment extension https://www.sanews.gov.za/south-africa/public-comment-period-draft-public-procurement-regulations-extended
9. Open Contracting Partnership, submission on South Africa's Draft General Procurement Regulations 2026: https://www.open-contracting.org/2026/07/22/submission-to-the-consultation-on-south-africas-draft-general-procurement-regulations-2026/
10. Local Government: Municipal Finance Management Act 56 of 2003: https://www.gov.za/sites/default/files/gcis_document/201409/a56-03.pdf
11. Municipal Money API docs and cubes: https://municipaldata.treasury.gov.za/docs and https://municipaldata.treasury.gov.za/api/cubes
12. vulekamali datasets: https://vulekamali.gov.za/datasets
13. National Treasury eTenders Transparency Portal, home and publication policy: https://data.etenders.gov.za/ , https://data.etenders.gov.za/Home/LearnMore , https://data.etenders.gov.za/Home/ReleasesFiles ; API spec https://ocds-api.etenders.gov.za/swagger/v1/swagger.json
14. AGSA MFMA 2024-25 interactive site: https://mfma-2025.agsa.co.za/
15. PSAM: https://www.psam.org.za/
16. Corruption Watch: https://www.corruptionwatch.org.za/
17. Open Secrets: https://www.opensecrets.org.za/
18. amaBhungane: https://amabhungane.org/
19. OpenUp: https://openup.org.za/
20. Dullah Omar Institute: https://dullahomarinstitute.org.za/
21. OCP Data Registry, South Africa National Treasury publication: https://data.open-contracting.org/en/publication/143
22. OCP, *Red flags in public procurement* guide: https://www.open-contracting.org/resources/red-flags-in-public-procurement-a-guide-to-using-data-to-detect-and-mitigate-risks/
23. Cardinal documentation and code: https://cardinal.readthedocs.io/ and https://github.com/open-contracting/cardinal-rs
24. OCDS Budget Breakdown extension: https://extensions.open-contracting.org/en/extensions/budget/master/
25. OCP, Open Contracting Lift: https://www.open-contracting.org/lift/
26. Government Transparency Institute: https://www.govtransparency.eu/ (opentender.eu: https://opentender.eu/, not opened, blocked automated access)
27. USAspending.gov and data dictionary: https://www.usaspending.gov/ and https://www.usaspending.gov/data-dictionary
28. Fiscal Data Package / OpenSpending: https://fiscal.datapackage.org/ and https://openspending.org/
29. City of Cape Town, Terms of use (open data): https://www.capetown.gov.za/General/Terms-of-use-open-data
30. POPIA s1 definitions: https://popia.co.za/section-1-definitions/
31. POPIA s7 journalistic exclusion: https://popia.co.za/section-7-exclusion-for-journalistic-literary-or-artistic-purposes/
32. Media Defence: https://www.mediadefence.org/
33. Legal Resources Centre: https://www.lrc.org.za/
34. Hewlett Foundation programmes: https://hewlett.org/programs/
35. Indigo Trust: https://indigotrust.org.uk/
36. City of Cape Town Tender Awards feature service: https://services6.arcgis.com/nyYfO9SxHU2ChQd9/arcgis/rest/services/Tender_Awards_2021_to_2026/FeatureServer/0 (item https://cctegis.maps.arcgis.com/home/item.html?id=e16b55882c6e4322bd219f8487dbe63d)
37. City of Cape Town RFQ awards feature service: https://services6.arcgis.com/nyYfO9SxHU2ChQd9/arcgis/rest/services/Requests_for_Quotations_Awarded_2020_to_April_2026/FeatureServer/0 (item https://cctegis.maps.arcgis.com/home/item.html?id=2422d0a18dd04fa295fb1221c203e799)
38. City of Cape Town Open Data Portal: https://odp-cctegis.opendata.arcgis.com/
39. RAITH Foundation, strategic focus and apply: https://raith.org.za/strategic-focus/ and https://raith.org.za/apply/
40. Ford Foundation Southern Africa: https://www.fordfoundation.org/about/offices/southern-africa/
41. Mott Foundation Civil Society: https://www.mott.org/work/civil-society/
42. Luminate: https://luminategroup.com/
43. Open Society Foundations: https://www.opensocietyfoundations.org/
44. National Lotteries Commission: https://www.nlcsa.org.za/
45. DG Murray Trust: https://www.dgmt.co.za/
46. Information Regulator: https://www.inforegulator.org.za/
47. Central Supplier Database: https://secure.csd.gov.za/
48. PMG SCOPA, AGSA metros briefing slides, 28 April 2026: https://static.pmg.org.za/260428Slides_for_SCOPA_presentation_-_MFMA_2024-25_Metros_28_April_2026.pdf
