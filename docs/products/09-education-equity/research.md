# 09 — Education Equity: Research Report

Research date: 8 December 2026. Jurisdiction: South Africa; first city: City of Cape Town (the four WCED "Metro" education districts).
Product question: *Do school resources match learner needs?* First version on the board: school capacity-pressure map + growth trend.

How to read this report:
- **Verified (date)** means the page or file was opened during this research and the figure was read from it.
- **Search only** means the claim came from a search-result summary and the page itself was not opened. Treat these as leads.
- **(unverified)** means the claim could not be confirmed from a primary source.
- The research session's web-search limit was reached part-way through. Some sections (existing civic-tech work, funders) rely on fewer checks than the data sections. Gaps are marked.

---

## 1. Summary

- **Verdict: go with changes.** The demand side is well covered by open data: where schools are, how many learners they have, and how the school-age population is growing. The supply side is not. **No public, school-level classroom or capacity figure was found for Cape Town.** A per-school "capacity pressure" map therefore cannot be built honestly from open data today.
- **Best data:** (1) the WCED school layer on the Western Cape Government ArcGIS server. It is live and has 1,483 public ordinary schools, with EMIS number, district, circuit, quintile, no-fee flag and coordinates, refreshed weekly (verified 8 Dec 2026). (2) DBE Master List of Schools via DataFirst (CC BY; learners and educators per school; latest edition 2023). (3) WorldPop R2025A 100 m age/sex grids for 2015–2030 (CC BY 4.0).
- **Biggest value:** in Cape Town, admissions pressure comes back every year and the figures are argued over. The WCED says 4 learners were "placement in progress" on 30 March 2026. Equal Education marched in June 2026 over "more than 100" unplaced learners. A neutral, sourced view of where school-age population growth is outrunning enrolment and new building is not available anywhere today.
- **Recommended MVP reframe:** a *demand-growth vs. enrolment* map at the level of the education circuit or a planning area, not per school. Add a clearly labelled *learners-per-educator* resource indicator. Add per-school capacity only after WCED supplies classroom counts, through a PAIA request or a partnership.
- **Infrastructure context is aggregate only.** The DBE EFMS report (August 2025) gives province totals: the Western Cape has 0 pit-latrine schools; 46% of WC schools have labs and 73% have libraries. No per-school infrastructure file is public. Provinces must now publish infrastructure plans and year-end reports under the 2024 regulations, and these are the route to per-school data.
- **Biggest risk:** placement numbers and matric results are politically contested. A capacity map can easily be read as "this school/community is failing" or used for school shopping. Mitigations: no school ranking, show quintile next to every number, aggregate to area level, and get educator/WCED review before release.
- **Child data:** no learner-level data should be ingested. POPIA s34–35 restricts children's personal information. LURITS (learner records) is research-only, CC BY-NC, through DataFirst, and is not needed for the MVP.

---

## 2. The problem in South Africa

**National scale (DBE School Realities 2025, data as at July 2025; verified 8 Dec 2026)**
- 13,596,869 learners, 459,906 educators and 24,766 ordinary schools (public and independent). Public ordinary schools: 12,840,275 learners, 411,203 educators, 22,259 schools.
- Learner–educator ratio (LER) in public ordinary schools: 30.6 counting all educators, and **34.0 counting only state-paid educators**. The **Western Cape has the highest state-paid LER of any province: 35.7** (all educators: 29.9). The WC learner–school ratio of 821 is the second highest after Gauteng (1,135).
- 159 public schools (0.7%) have an LER above 50. 986 schools (4.4%) have more than 1,500 learners.
- Learners grew about 1.2% nationally from 2023 to 2025, while the number of schools fell slightly (24,836 to 24,766).

**Western Cape growth and in-migration**
- WC ordinary-school learners: 1,269,655 (2023) → 1,280,703 (2024) → 1,286,164 (2025) (School Realities, verified).
- WCED reported 1,077,927 learners in 2020, up 16,848 on 2019. 87% of first-time registrations (14,904) came from the Eastern Cape (WCED statement, 4 Feb 2020, verified). Comparing this to 1,212,282 public learners in 2025 suggests growth of roughly 12% over five years. This is our own calculation from two different publications, so definitions may differ; treat it as indicative.
- WCED told the SAHRC in May 2021 that enrolment grew by an average of **19,870 learners a year from 2017 to 2021**, and that "in-migration is a key factor" (verified).
- Stats SA estimates the WC population at 7,627,688 in mid-2025, with about 500,093 in-migrants for 2021–2026, second only to Gauteng (search only; Stats SA blocked automated access).

**The Cape Town placement crisis (2026 school year)**
- 9 Jan 2026: 180,960 Grade R, 1 and 8 applicants (96%) were placed. 7,540 were still "in progress". There were 10,666 late applications after 1 Nov 2025 (WCED, verified).
- 9 Feb 2026: there were 25,065 "extremely late" applications since January (13,905 of them Grade R), and 26,312 learners had been placed since January. Still in progress: Grade R 1,148; Grade 1 326; Grade 8 396 (verified).
- 7 Apr 2026, written reply to the Provincial Legislature: **4 learners** still "placement in progress" at 30 March 2026, 2 of them in Metro North and Metro South (verified).
- 15 Jun 2026: Equal Education led a march of more than 200 people. Its memorandum demanded placement of all unplaced learners before Term 3. Equal Education put the number of unplaced learners in Khayelitsha, Delft, Mfuleni, Kraaifontein and Strand at "more than 100" (EWN, search only). MEC Maynier said Equal Education's lists held only 55 learners and that almost all had been placed (Daily Maverick, verified).
- 2027 intake: 167,000 on-time applications. More than 40,000 learners held more than one offer ("double-parked") last year. The WCED says "almost every school" has more applicants than places (Daily Maverick, 3–4 Jun 2026, verified).
- History: there were 23,953 unplaced learners on 12 Feb 2021, falling to 263 by 5 May 2021. The WCED also referred to "1,800 (unconfirmed and unverified)" in Mfuleni (SAHRC response, verified).
- The **counting unit is disputed**: "applications in progress", "unplaced learners", "double-parked offers" and late applicants are all different things. This is a reason for the product to exist, and also a hazard for it.

**Supply response and constraints**
- The WCED 2026/27 budget is R35.1 bn, with R2.7 bn for school infrastructure. Targets are 10 new schools and 280 classrooms for the start of 2027, and up to 701 additional teacher posts (budget speech, 23 Mar 2026, verified).
- In 2025/26 there were 15 completed Rapid School Build schools and 29 new or replacement schools targeted over three years. R2.549 bn came from the Budget Facility for Infrastructure (budget speech, 7 Apr 2025, verified).
- 71 WC schools are built wholly or partly of "inappropriate materials" (asbestos, metal, wood). 54 are listed for full replacement, at about R5.6 bn (R80 m per school). 67 such schools have been rebuilt since 2014/15. The written reply lists the schools by name (22 May 2026, verified).
- Teacher posts: 2,407 posts were cut for 2025 and 35,934 teaching posts were set for 2026. Teachers report classes of 50 or more (Daily Maverick, Sep 2025, verified; class-size reports are anecdotal).

**Infrastructure (DBE EFMS report as at 8 Aug 2025; verified)**
- 22,381 public ordinary operational school sites. 448 still have pit toilets nationally, and this count includes sites where new toilets were built but the pits were not yet demolished. 32% have a laboratory, 57% a library and 49% a computer centre.
- Western Cape: 1,469 sites, 0 pit-latrine schools, 46% with a laboratory, 73% with a library, 64% with a computer centre.

**Funding (no-fee policy)**
- About 60% of public-school learners nationally are in no-fee (quintile 1–3) schools. The 2025 no-fee per-learner target was R1,754 (NNSSF notice of 24 Jan 2025; search only, gazette not opened).
- WCED layer (verified 8 Dec 2026): 663 of 1,483 public ordinary schools are quintile 1–3, but **983 are flagged no-fee**. The WC has made some quintile 4/5 schools no-fee, consistent with the R296.9 m budgeted for "additional no-fee schools" in 2025/26. Quintile alone is therefore not a reliable poverty proxy in the WC.

---

## 3. Who needs it

| User group | Real use case |
|---|---|
| Parents in growth areas (e.g. Khayelitsha, Delft, Mfuleni, Kraaifontein, Strand, Blue Downs) | See how many schools with places are near home, and the admissions timeline. Not a ranking. |
| Equal Education, EELC, SECTION27, LRC, SAHRC | Evidence for advocacy, litigation and monitoring of the 2024 infrastructure regulations. These rules require provinces to publish plans and year-end reports. |
| WC Provincial Legislature members (Standing Committee on Education) | Testing WCED claims. Questions such as Q9 of 20 Mar 2026 already ask for unplaced learners per district. |
| City of Cape Town spatial planning and human settlements | Matching new housing projects to school capacity (the "pupil yield" problem). |
| WCED district offices and school governing bodies | Seeing where school-age population growth is concentrated, so they can plan beyond the next intake. |
| Journalists (GroundUp, Daily Maverick, Cape Times) | Fact-checking placement claims each January and June. |
| Researchers (RESEP, DataFirst users) | A reproducible join of MLS, WorldPop and WCED layers. |

---

## 4. Existing work

**South Africa**

| Project | What it does well | Gap relative to this product |
|---|---|---|
| DataFirst (UCT) DBE collection | Hosts MLS 2010–2023 (CC BY), LURITS 2017–2024 (CC BY-NC, research only) and NSC 2008–2025 (licensed), with DOIs and documentation | Research archive with no maps, no demand modelling and no population join |
| WCED Find-a-School and GIS layers | Official, current school locations with quintile and no-fee flag | No enrolment, capacity, applications or trend |
| DBE School Realities / EFMS / School Performance Report | Authoritative national and provincial tables; the SPR gives results per school with EMIS and quintile | PDF only; EFMS is aggregate; the SPR invites league-table use |
| RESEP (Stellenbosch) | Teacher-demand and learner projections (e.g. Gustafsson 2022: school-age population +5.6% from 2021 to 2030; LER 27:1 in 2012 rising to 30:1 in 2021) (search only) | National or provincial, not spatial; not a public tool |
| Equal Education / EELC | #FixTheNorms litigation (2013 regulations; Bhisho High Court win, July 2018); placement advocacy; WCHC case 7271/2024 on unplaced late applicants (search only; SAFLII blocked) | Advocacy, not an open, reproducible data product; its own numbers are disputed by WCED |
| WC Provincial Legislature written replies | Often the only school-level disclosures (e.g. the list of 71 inappropriate-material schools; unplaced learners by district) | Scattered PDFs; a good source for AI extraction (touchpoint A) |
| Data Driven Districts (DDD) dashboard, DBE with the Michael & Susan Dell Foundation | (unverified; not checked this session) | Reportedly restricted to officials |

**International**

| Project | What it does well | Lesson |
|---|---|---|
| UK DfE "School capacity" statistics (Explore Education Statistics) | Net capacity is a measured standard; councils forecast 5 years ahead (primary) and 7 years ahead (secondary) by **planning area**; accuracy is checked afterwards (most councils within ±1% one year ahead) | Use planning areas, publish forecast accuracy, and say that "at capacity" does not mean "overcrowded" |
| UK SCAP guide to forecasting (2014) | Cohort survival plus pupil-yield-per-dwelling method | A template for the MVP method (search only) |
| US NCES EDGE | Public school geocodes plus census-based school-age demographics, joined spatially | The same pattern as WorldPop + MLS |
| Giga (UNICEF + ITU) | Maps school locations and connectivity, including AI on satellite images; Project Connect map | A possible partner for connectivity data later; SA not named on the ITU page |

**Gap:** nobody publishes an open, sourced, area-level comparison of *school-age population growth vs. enrolment vs. supply* for Cape Town, and nobody keeps the contested placement statistics in one place with definitions.

**Potential partners:** DataFirst (data custodian, already mirrors DBE), RESEP (methods), Equal Education / EELC (users, and a check on blind spots), WCED Business Intelligence / CEMIS unit (capacity data), City of Cape Town Spatial Planning (housing pipeline).

---

## 5. Data sources

| Source | Publisher | URL | Access type | Format | Coverage and update frequency | Licence | Verified? (date) | Quality notes |
|---|---|---|---|---|---|---|---|---|
| WCED_Facilities MapServer (layers 0–8) | WCED / Western Cape Government | gis.westerncape.gov.za/server2/rest/services/SpatialDataWarehouse/WCED_Facilities/MapServer | Open API (ArcGIS REST, max 2,000 records per query) | JSON / GeoJSON | WC; 1,483 public ordinary schools (807 in the 4 Metro districts); attributes refreshed weekly | **Not stated** (licenseInfo empty) | Yes, 8 Dec 2026 (queried counts) | Fields: EMIS, NAME, SCHOOLTYPE, EDUCATIONDISTRICT, CIRCUIT, QUINTILES, NOFEESCHOOL, lat/long. **No enrolment or capacity.** Layer 7 = district boundaries (from 1 Jan 2016). Ask WCED for licence terms. |
| Master List of Schools 2010–2023 | DBE EMIS via DataFirst | datafirst.uct.ac.za/dataportal/index.php/catalog/985 (2023) | Open file (free registration) | CSV/Stata | National, quarterly; 2023 has Q2 and Q3 only; last modified 11 Mar 2025 | CC BY | Yes, 8 Dec 2026 | Has quintile, no-fee, SNAP learners, educators, GIS. Eastern Cape lat/long swapped. **No 2024–2026 edition on DataFirst.** |
| School Realities 2025 | DBE | education.gov.za/Portals/0/Documents/Publications/2026/School%20Realities%20February%202025.pdf | Open file | PDF (4 pp) | National/provincial, annual; preliminary (LURITS, July 2025) | Not stated | Yes, 8 Dec 2026 | Provincial totals and LER only |
| EFMS report (formerly NEIMS standard reports) | DBE | education.gov.za/Portals/0/Documents/Publications/2025/Education%20Facility%20Management%20System%202025.pdf | Open file | PDF | National/provincial, as at 8 Aug 2025; roughly annual (2023, 2024, 2025; NEIMS back to 2012) | Not stated | Yes, 8 Dec 2026 | **Aggregate only.** Provinces are "currently conducting condition assessment". Per-school EFMS data needs a request. |
| Provincial infrastructure plan and End-of-Year Evaluation Report (2024 regs reg. 4(10)–(13)) | WCED | Must be published on DBE and PED websites | Should be an open file | PDF | Annual (plan within 90 days of FY start; report within 60 days of FY end) | — | Obligation verified in GN 4994 (8 Dec 2026); **WC publication not found** | Includes need, status, prioritisation and project status. A key future source. |
| WCED User Asset Management Plan (U-AMP) | WCED | Older drafts on wcedonline (now redirects) | Open file (old) / request | PDF | Annual; Draft 2026/27 cited in a WCPP reply | — | Cited in WCPP reply, 8 Dec 2026; document not found | Legacy wcedonline.westerncape.gov.za URLs now 301 to westerncape.gov.za/education, so **old links break** |
| WC Provincial Legislature written replies | WCPP | wcpp.gov.za/sites/default/files/QandA/… | Open file | PDF | Ad hoc, several per month | Not stated (public record) | Yes, 8 Dec 2026 (20Mar2026W09, 08May2026W05) | School-level disclosures; AI extraction with quote check |
| WCED admissions statements | WCED via gov.za | gov.za media statements | Open (HTML) | HTML | Jan, Feb, May/June each year | gov.za terms | Yes, 8 Dec 2026 | Definitions shift between statements; record the exact wording |
| LURITS 2017–2021, 2022–23, 2024 | DBE via DataFirst | datafirst.uct.ac.za/dataportal/index.php/catalog/1065 | Restricted (research use only) | Microdata | National learner-level records, annual | CC BY-NC | Yes, 8 Dec 2026 | **Learner-level; do not ingest for MVP.** Could give school-grade enrolment counts if DataFirst approves aggregate outputs. |
| NSC Examinations 2008–2025 | DBE via DataFirst | datafirst.uct.ac.za/dataportal/index.php/catalog/685 | Licensed (non-commercial) | Microdata | School/centre level; 2008, 2009, 2017–2025 | DataFirst licence | Yes, 8 Dec 2026 | District codes changed in 2019 |
| NSC School Performance Report 2012–2024 | DBE | education.gov.za/Resources/Reports.aspx | Open file | PDF (~150 pp) | Every school; 3 years per edition; 2025 edition not listed on the page | Not stated | Yes, 8 Dec 2026 (2024 edition opened) | Has EMIS, centre no., quintile, wrote/achieved/%, progressed learners. **Out of MVP scope.** |
| WorldPop age/sex structures R2025A | WorldPop, Univ. of Southampton | hub.worldpop.org/geodata/listing?id=138 | Open file | GeoTIFF 100 m | 2015–2030 annual; 5-year bands; under-18 layers for 2025 | CC BY 4.0 | Yes, 8 Dec 2026 (file listing and licence) | Modelled, not counted. Bands 5–9, 10–14, 15–19 do not match school grades exactly. Calibrate to Stats SA. |
| Mid-year population estimates and district estimates | Stats SA | statssa.gov.za/publications/P0302/ | Open file | PDF/XLSX | Annual; district/metro by age | Stats SA terms | **No**: automated fetch blocked (403), 8 Dec 2026 | Use for City-level control totals |
| Census 2022 + Small Area Population Estimates | Stats SA / DataFirst | see za-data-sources.md §1 | Open / registered | CSV | Once; ward level | — | Per earlier research (28 Nov 2026) | Base for school-age counts by ward |
| NNSSF (no-fee threshold, quintile allocations) | DBE, Government Gazette | gov.za notices | Open file | PDF | Annual | Public | Search only | 2025 no-fee target R1,754 per learner (unverified against gazette) |
| City of Cape Town schools layer | CCT | CCT Open Data Portal | — | — | — | — | Search only | Only an old (2013) WCED-supplied layer found; use the WCED layer instead |
| Find-a-School | WCED | westerncape.gov.za/service/find-school-near-you | Open web tool | HTML | Current | — | Search only | Not a bulk source |

---

## 6. Methods

**State of the art**
- **Cohort survival / grade progression ratio (GPR).** Next year's Grade *g+1* = this year's Grade *g* × an observed progression ratio. New entry is driven by births or by the 5–6-year-old population. This is the standard method in UK councils (SCAP guidance; North Tyneside, Warwickshire). It needs enrolment by grade per school or area for several years. That data is available from LURITS (restricted) or from WCED on request.
- **Pupil yield from housing.** Pupils per new dwelling are applied to the housing pipeline. UK local yields range from about 0.09 to 0.3 primary pupils per dwelling, which shows they are local and not transferable. For Cape Town this would need the City's housing pipeline and local calibration.
- **Spatial demand-supply (catchment / accessibility).** School-age population from gridded data (WorldPop) is allocated to schools with a distance-decay or two-step floating catchment (2SFCA) model. This yields "seats within reach per child", which the board already lists as `school_access`.
- **Capacity definitions.** UK "net capacity" is a physical measurement. The SA 2024 regulations give planning norms: **a maximum of 40 learners per classroom (30 in Grade R)**, a standard classroom of 48 m², and school size bands (for example, a "large" primary school holds 621–930 learners). Capacity ≈ usable classrooms × 40 is the natural SA definition, **but per-school classroom counts are not public**.
- **Forecast evaluation.** Publish a back-test: forecast year *t* from data up to *t–1* and report the error. The UK DfE publishes forecast accuracy per council in "School Place Scorecards".

**Recommended MVP method (open data only)**
1. Units: the 4 Metro districts and their circuits (from the WCED layer), or H3 resolution 7 aggregated to circuits. **Do not show per-school pressure.**
2. Demand: school-age population (5–9, 10–14, 15–19 bands) per unit for 2020–2030 from WorldPop R2025A. Scale it to Stats SA City of Cape Town totals. Show growth from 2020 to 2026 and the projection to 2030 as a range.
3. Current provision: learners and educators per unit from the MLS (latest year), giving learners per educator and learners per school. Label the data vintage (2023) prominently.
4. Pressure indicator: *projected change in school-age children* compared with *current enrolment*, plus *learners per educator compared with the provincial value (35.7 state-paid)*. Describe it as "where growth is concentrated", not "schools are over capacity".
5. Supply pipeline layer: new schools and classrooms named in WCED statements and budget speeches, extracted with quotes.
6. Context layer: quintile and no-fee mix per unit, shown as context only and never used as a weight.

**Pitfalls**
- WorldPop is modelled, so it will be wrong in informal settlements and fast-growing areas such as Dunoon, Wallacedene and Lwandle. Children also cross catchments: learners in Khayelitsha may attend schools elsewhere. Area-level enrolment is not the same as area-level demand.
- Enrolment is censored by capacity. Full schools turn children away, so enrolment growth understates demand. Admissions applications per school would be a better signal; this is a data request.
- The no-fee flag and quintile disagree in the WC (983 no-fee schools vs 663 in quintiles 1–3).
- Definitional drift in placement statistics: "in progress", "unplaced", "double-parked" and "late".
- Old MLS vintages and the EC coordinate swap (not relevant in the WC, but relevant if the product scales nationally).
- The ArcGIS layer has no licence statement, so confirm reuse terms before republishing it.

**Uncertainty**
- Show the WorldPop projection as a band, for example using the change between the 2020 and 2025 WorldPop estimates, compared against Census 2022 SAPE ward totals for 2022.
- Every number carries a confidence label (high / medium / low) and its data vintage. Suppress any area with fewer than about 5 schools to avoid singling out one school.

---

## 7. Legal, ethical and safety risks

| Risk | Detail | Mitigation |
|---|---|---|
| Children's personal information (POPIA s34–35) | Processing children's personal information is prohibited unless a s35 exception applies, such as research/statistics or Regulator authorisation (Information Regulator guidance, search only). LURITS is learner-level. | Never ingest learner-level data. Use only school- and area-level aggregates. Set the registry `personal_data=false` for all MVP sources. |
| Re-identification | Small schools plus grade-level counts or results can point to individual children | Minimum cell sizes; no grade-by-school results; aggregate to circuit level |
| School ranking / league tables | The SPR invites comparison; the board forbids rankings | No sorted lists, no "worst schools" view; outcomes out of MVP; quintile shown next to any school-level figure |
| Stigmatising communities | A "pressure" map can be read as "this township is failing" | Frame it as a *provision gap* (a government duty), not a community attribute; use neutral colours and no red "hotspots"; follow the board rule against ranking communities |
| Inferring wrongdoing | WCED and Equal Education dispute the numbers | Show both claims with sources and definitions; do not adjudicate; claim level = observation |
| Political sensitivity | The province (DA-led) and advocacy groups use the numbers in public fights, and 2026 is a local-election year | Educator and WCED review before release; a fixed method published in advance; corrections pathway |
| School shopping and admissions gaming | Parents may use the map to target schools, adding to double-parking | Do not show per-school spare places; link to the official WCED admissions process |
| Licence | WCED layer licence not stated; NSC files non-commercial | Written confirmation from WCED; the non-profit status fits non-commercial terms, but check each one |
| Safety of locations | School locations are already public | Low risk; no extra precision needed |

---

## 8. Experts and reviewers to approach

- **Equal Education** and **Equal Education Law Centre**: placement and infrastructure advocacy; reviewers for blind spots.
- **SECTION27** and **Legal Resources Centre**: co-signatories on the 2024 regulations statement; legal framing.
- **RESEP, Stellenbosch University**: education economics and learner/teacher projections.
- **DataFirst, University of Cape Town**: custodian of the DBE data; licensing questions on LURITS/NSC aggregates.
- **WCED**: Business Intelligence / CEMIS (data), Infrastructure Planning (U-AMP), the district offices for the four Metro districts.
- **DBE EMIS Directorate**: MLS releases after 2023; per-school EFMS data.
- **Educator bodies** (for the required educator review): SADTU Western Cape (mentioned in the Daily Maverick reporting), NAPTOSA and SAOU (unverified; not checked this session).
- **School governing body associations** (e.g. FEDSAS, whose documents appeared in searches) for the governing-body view.
- **South African Human Rights Commission (Western Cape office)**: has handled admissions complaints since at least 2021.
- **City of Cape Town Spatial Planning / Human Settlements**: housing pipeline for pupil yield.

---

## 9. Funding angles

| Funder | Angle | Link | Status |
|---|---|---|---|
| DG Murray Trust (DGMT) | Goals: "all children on track by Grade 4"; "addressing systemic inequality"; has an "Apply for funding" route | https://dgmt.co.za/ | Verified 8 Dec 2026 |
| Zenex Foundation | Evidence-led grant-making for Grade R–6 language and maths; "Calls for proposals" page | https://www.zenexfoundation.org.za/ | Verified 8 Dec 2026; capacity planning is a weaker fit |
| Giga (UNICEF/ITU) | Not a grant funder, but a data partnership on school mapping | https://www.itu.int/en/ITU-D/Initiatives/Giga/ | Verified 8 Dec 2026 |
| Michael & Susan Dell Foundation (SA education data) | Data-for-education focus | — | (unverified) |
| Open Society Foundation for South Africa; Claude Leon Foundation; National Lotteries Commission | General civic or education grants | — | (unverified; not checked this session) |

---

## 10. Feasibility against the 5 gates

| Gate | Status | Reason |
|---|---|---|
| **Data** | **Risk** | Locations, quintile and no-fee status are open and current (WCED layer). Enrolment and educators are open but 2023 is the latest (MLS). Population is open (WorldPop). **Per-school capacity, classrooms and applications are not public.** The WCED layer has no licence statement. |
| **Method** | **Risk** | Cohort-survival forecasting needs enrolment by grade over time (LURITS or WCED). An area-level demand-growth method is feasible now but is a proxy. It needs domain review by RESEP or educators, as the board requires. |
| **Value** | **Pass** | There is a recurring, contested public issue (2021, 2024 and 2026 placement disputes). No neutral sourced view exists. There are clear users: advocacy groups, legislators, journalists and the City. |
| **Safety** | **Risk** | It can pass with the mitigations in §7: area-level only, no outcomes, no per-school spare places, educator/WCED review. Without them it fails, because of ranking and stigma risk. |
| **Sustainability** | **Risk** | The WCED layer is an ArcGIS endpoint (stable, refreshed weekly, but could move, as wcedonline did). The MLS lags 2+ years. Placement figures come from ad-hoc statements and WCPP replies, which need monthly AI extraction plus review. Estimate: about 6–10 hours a month after build (estimate). |

---

## 11. Recommended changes to the MVP and open questions

**Changes**
1. **Rename the MVP output** from "school capacity-pressure map" to **"school-age growth vs. school provision (Cape Town Metro districts)"**. Show it at circuit/area level, not per school.
2. **Drop per-school capacity from v1** until WCED provides classroom counts or capacity. Record capacity definitions as `capacity_definition` per source: the 2024 regulations' 40/30 learners per classroom planning norm, WCED "places", and the UK-style net capacity.
3. **Add a "placement claims" tracker**: every official WCED statement, WCPP reply and Equal Education claim, with date, grade, definition and number, shown side by side as observations. This is a low-risk, high-value first output.
4. **Add a supply pipeline layer** (new schools and classrooms announced or completed), extracted with quotes from budget speeches and statements.
5. **Keep NSC outcomes out of v1.** If added later, show them only as area-level distributions within the same quintile, with educator review.
6. **Submit a PAIA request / data partnership request to WCED** for: per-school classroom counts and capacity, Grade R/1/8 applications and offers per school for 2022–2027, and the published U-AMP / norms-and-standards infrastructure plan.
7. **Request the latest MLS (2024–2026)** from DBE EMIS, or confirm a release date with DataFirst.
8. Update `za-data-sources.md` §7 (by a separate change): add the WCED ArcGIS layer, the WCPP replies, LURITS licence terms and the fact that NEIMS is now EFMS (aggregate only).

**Open questions**
- Do the four WCED Metro districts exactly match the City of Cape Town municipal boundary? (unverified)
- What licence applies to the WCED_Facilities layer?
- Will DataFirst allow publishing circuit-level grade enrolment aggregates derived from LURITS (CC BY-NC, research use)?
- Has the WCED published its 2025/26 and 2026/27 infrastructure plans and End-of-Year Evaluation Reports, as regulation 4(10)–(12) of the 2024 regulations requires? Not found in this research.
- What is the status of Equal Education's WCHC case 7271/2024 on unplaced late applicants? (Judgment text not accessible; unverified)
- Is there a 2025 NSC School Performance Report? It is not listed on the DBE reports page as of 8 Dec 2026.

---

## 12. Sources

1. DataFirst — Master List of Schools 2023: https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/985 (verified 8 Dec 2026)
2. DataFirst — DBE collection, page 1: https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/DBE (verified 8 Dec 2026)
3. DataFirst — DBE collection, page 2: https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/DBE?page=2 (verified 8 Dec 2026)
4. DataFirst — LURITS 2024: https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/1065 (verified 8 Dec 2026)
5. DataFirst — LURITS 2017–2021: https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/1062 (listed in collection)
6. DataFirst — NSC Examinations 2008–2025: https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/685 (verified 8 Dec 2026)
7. DBE — School Realities 2025: https://www.education.gov.za/Portals/0/Documents/Publications/2026/School%20Realities%20February%202025.pdf (verified 8 Dec 2026)
8. DBE — EFMS report, 8 Aug 2025: https://www.education.gov.za/Portals/0/Documents/Publications/2025/Education%20Facility%20Management%20System%202025.pdf (verified 8 Dec 2026)
9. DBE — NEIMS Standard Report, Aug 2019: https://www.education.gov.za/Portals/0/Documents/Reports/NEIMS%20standard%20reports%202019.pdf (verified 8 Dec 2026)
10. DBE — Reports page: https://www.education.gov.za/Resources/Reports.aspx (verified 8 Dec 2026)
11. DBE — 2024 NSC School Performance Report: https://www.education.gov.za/LinkClick.aspx?fileticket=oToCgPoIako%3d&tabid=92&portalid=0&mid=4359 (verified 8 Dec 2026)
12. Government Gazette 50876, GN 4994 (27 Jun 2024), Regulations Relating to Minimum Uniform Norms and Standards for Public School Infrastructure: https://www.gov.za/sites/default/files/gcis_document/202406/50876gon4994.pdf (verified 8 Dec 2026)
13. Equal Education et al. — joint statement on the 2024 regulations: https://equaleducation.org.za/joint-statement-civil-society-calls-on-new-minister-of-basic-education-to-fix-the-school-infrastructure-regulations-to-ensure-childrens-safety-in-public-schools/ (verified 8 Dec 2026)
14. Equal Education — #FixTheNorms court case: https://equaleducation.org.za/court-case/fixthenorms-school-infrastructure-court-case/ (verified 8 Dec 2026)
15. DBE statement on the Bhisho High Court ruling: https://www.gov.za/news/media-statements/basic-education-notes-bhisho-high-court-ruling-norms-and-standards-provision (search only)
16. GroundUp — Court orders end to mud schools: https://www.groundup.org.za/article/court-orders-end-mud-and-asbestos-schools/ (search only)
17. WCED — State of readiness for 2026 (9 Jan 2026): https://www.gov.za/news/media-statements/western-cape-education-state-readiness-2026-school-year-09-jan-2026 (verified 8 Dec 2026)
18. WCED — Wrapping up last of admission placement (9 Feb 2026): https://www.gov.za/news/media-statements/western-cape-education-wrapping%C2%A0%C2%A0last-%C2%A0admission-placement-western-cape-09 (verified 8 Dec 2026)
19. WCED — On-time admissions outcomes (26 May 2026): https://www.gov.za/news/media-statements/western-cape-education-time-admissions-outcomes-26-may-2026 (verified 8 Dec 2026)
20. Daily Maverick — Parents face admissions anxiety (3/4 Jun 2026): https://www.dailymaverick.co.za/article/2026-06-03-western-cape-parents-face-admissions-anxiety-as-department-blames-double-parked-offers/ (verified 8 Dec 2026)
21. Daily Maverick — Children lost five months of learning (16 Jun 2026): https://www.dailymaverick.co.za/article/2026-06-16-children-lost-five-months-of-learning-western-cape-parents-demand-urgent-learner-placement/ (verified 8 Dec 2026)
22. EWN — Equal Education marches over unplaced learners (15 Jun 2026): https://www.ewn.co.za/2026/06/15/equal-education-marches-over-unplaced-learners-in-the-western-cape (search only)
23. WCPP — Written reply Q9, 20 Mar 2026 (answered 7 Apr 2026): https://www.wcpp.gov.za/sites/default/files/QandA/20March2026W09.pdf (verified 8 Dec 2026)
24. WCPP — Written reply Q5, 8 May 2026 (answered 22 May 2026): https://www.wcpp.gov.za/sites/default/files/QandA/08May2026W05.pdf (verified 8 Dec 2026)
25. MEC Maynier — Budget Vote 2026/27 (23 Mar 2026): https://www.gov.za/news/speeches/mec-david-maynier-western-cape-education-prov-budget-vote-202627-23-mar-2026 (verified 8 Dec 2026)
26. MEC Maynier — Budget Vote 2025/26 (7 Apr 2025): https://www.gov.za/news/speeches/mec-david-maynier-western-cape-education-prov-budget-vote-202526-07-apr-2025 (verified 8 Dec 2026)
27. WCED — 2020 learner enrolment numbers (4 Feb 2020): https://www.gov.za/news/media-statements/western-cape-education-2020-learner-enrollment-numbers-04-feb-2020 (verified 8 Dec 2026)
28. WCED report to SAHRC on unplaced learners (May 2021): https://sahrc.org.za/home/21/files/SAHRC%20ADMISSIONS%20RESPONSE%209%20MAY%202021.pdf (verified 8 Dec 2026)
29. Daily Maverick — Teachers worry as classrooms overflow (Sep 2025): https://www.dailymaverick.co.za/article/2025-09-04-western-cape-teachers-worry-over-threats-to-quality-as-classrooms-overflow/ (verified 8 Dec 2026)
30. Western Cape Government — WCED_Facilities MapServer: https://gis.westerncape.gov.za/server2/rest/services/SpatialDataWarehouse/WCED_Facilities/MapServer (queried 8 Dec 2026)
31. WCED Find-a-School: https://westerncape.gov.za/service/find-school-near-you (search only)
32. WorldPop — Age and sex structures R2025A listing: https://hub.worldpop.org/geodata/listing?id=138 (verified 8 Dec 2026)
33. WorldPop — ZAF 2025 under-18 files: https://worldpop-public-data.soton.ac.uk/GIS/AgeSex_structures/Global_2015_2030/R2025A/2025/ZAF_ttp/v1/100m/constrained_U18/ (verified 8 Dec 2026)
34. WorldPop — ZAF 2026 age/sex files: https://worldpop-public-data.soton.ac.uk/GIS/AgeSex_structures/Global_2015_2030/R2025A/2026/ZAF_ttp/v1/100m/ (verified 8 Dec 2026)
35. Stats SA — Mid-year estimates 2025 presentation: https://www.statssa.gov.za/publications/P0302/Presentation%20_Mid%20year%20estimates%202025.pdf (search only)
36. Stats SA — District estimates 2025 series, WC: https://www.statssa.gov.za/publications/P0302/REPORT%20District%20estimates%202025%20series%20data_WC%20(28%20January2026)%20WC.pdf (fetch blocked, 403)
37. RESEP — Teacher Demographic Dividend Note 2: https://resep.sun.ac.za/wp-content/uploads/2022/12/Note-2-Teacher-production-and-class-size-TDD-1-Dec-2022_v3.pdf (search only)
38. RESEP — Research output: https://resep.sun.ac.za/research-output (search only)
39. UK DfE — School capacity methodology: https://explore-education-statistics.service.gov.uk/methodology/school-capacity-methodology (verified 8 Dec 2026)
40. UK DfE — SCAP guide to forecasting (2014): https://dera.ioe.ac.uk/id/eprint/20346/1/SCAP_guide_to_forcasting.pdf (search only)
41. NCES EDGE: https://nces.ed.gov/programs/edge/ (verified 8 Dec 2026)
42. ITU — Giga initiative: https://www.itu.int/en/ITU-D/Initiatives/Giga/ (verified 8 Dec 2026)
43. Information Regulator — Processing personal information of children: https://inforegulator.org.za/knowledge-base/category/popia/chapter-3-conditions-for-lawful-processing/part-c-processing-of-personal-information-of-children/ (search only)
44. Information Regulator Guidance Note on children (Acts Online): https://www.acts.co.za/popia-gn-children-2021/ (search only)
45. Government Gazette 47756, GN 2874 (NNSSF): https://www.gov.za/sites/default/files/gcis_document/202212/47756gon2874.pdf (search only)
46. SAFLII — WCHC 2024/189 (Equal Education, unplaced late applicants): https://www.saflii.org/za/cases/ZAWCHC/2024/189.pdf (fetch blocked, 403; search only)
47. GroundUp — Thousands of unplaced high school learners in the Western Cape: https://groundup.org.za/article/thousands-unplaced-high-school-learners-in-western-cape/ (search only)
48. Parliament NCOP — WC ministerial briefing, Mar 2025: https://www.parliament.gov.za/storage/app/media/Pages/2025/05-03-2025_NCOP_Ministerial_Briefing/2/Western_Cape.pdf (search only)
49. DG Murray Trust: https://dgmt.co.za/ (verified 8 Dec 2026)
50. Zenex Foundation: https://www.zenexfoundation.org.za/ (verified 8 Dec 2026)
51. Earlier project research: docs/research/za-data-sources.md (28 Nov 2026)
