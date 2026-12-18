# 06 Housing: Research Report

Product question: **Where is housing getting unaffordable? Who is pushed out?**
Board MVP: price-to-income map by ward, with error bars.
Research date: 8 December 2026. Jurisdiction: South Africa. First city: City of Cape Town.
Status key used below: **verified (date)** means the source was opened or queried directly on that date. **Search only** means the claim comes from search-engine summaries of the page, not from opening the page. **(unverified)** means it could not be confirmed.

Note on method: the web search budget for this session ran out partway through. Later checks were done by opening known URLs and by querying the City of Cape Town's public ArcGIS services directly. Some sites blocked automated access (Stats SA, parts of capetown.gov.za, DeedsWeb certificate error, Urban Displacement Project, Eviction Lab). Claims from those sites are marked.

---

## 1. Summary

- **Verdict: go with changes.** The board MVP as written ("transfers + census income → price-to-income by ward") cannot be built from open data. Deeds transfers are paid. Census 2022 household income was never released, and Census 2022 ward profiles do not exist. A useful, honest first version *can* be built from open City of Cape Town data, at **suburb** level instead of ward level.
- **Best data found (all open, City of Cape Town ArcGIS, verified 8 Dec 2026):**
  1. *Valuations Suburbs for 2022 and 2025*: median GV2022 and GV2025 values for freehold homes in 659 suburbs (648,348 properties). Earlier pairs go back to 2012.
  2. *2024 Cape Town Household Survey*: 8,318 households in about 207 suburbs, with weights, monthly household income band, tenure, and monthly rent or bond spend. This is the only open small-area income source found.
  3. *Building Plan Approvals 2014 to 2026*: 247,845 plan records with ward number, suburb, units, value, dates and an RDP/low-cost housing flag.
- **Biggest value:** no public tool in South Africa puts home values, rent burden, new building and housing need side by side for every suburb, with sources and uncertainty shown. Journalists, tenant groups, councillors and researchers now get this only from paid reports or one-off studies.
- **Biggest data gap:** no open transaction prices or rents below province level. PayProp and TPN publish provincial rent figures only. Property24 terms forbid robots and copying.
- **Biggest risk:** misuse and harm. A map of "rising values" can be read as "this community is being pushed out" or used to stigmatise poor areas. Rising prices do not prove displacement. The tool must not rank suburbs, and any displacement claim must be written and reviewed by an analyst.
- **POPIA:** the open City layers checked contain no owner names. The per-property valuation roll and Deeds data do. Keep both out of the pipeline, or aggregate them at ingestion.
- **Next step:** build a suburb-level "value-to-income" and "rent burden" prototype from the three City datasets. Then ask the City (Valuations and Research Analytics) for aggregated sales by suburb and for person-level migration tables from the 2024 survey.

---

## 2. The problem in South Africa

**Housing need (national)**
- The Human Settlements Minister has said the National Housing Needs Register held more than 3.4 million households. She gave the "sector accepted" backlog as 2.1 to 2.4 million housing units, using Census 2022 as the baseline (IOL, March 2026; search only) [44].
- Analysts dispute the Census 2022 informal housing count. One noted that about 2.5 million households were on the Needs Register while the census counted about 1.4 million households in informal structures (search only) [44].

**Cape Town**
- Cape Town had **1,452,845 households** in Census 2022, up from 1,068,572 in 2011. About **87.5%** lived in formal dwellings. **22.0%** of Black African-headed households lived in informal dwellings (City of Cape Town Census 2022 profile; search only, PDF did not load) [19].
- Tenure (same profile, search only): about 35% of households own outright, about 16% are still paying a bond, about 23% rent privately and about 18% live rent-free [19]. Check the exact figures in the PDF.
- **Waiting list:** Mayor Geordin Hill-Lewis said the City's housing demand list stood at **490,314** and grows by **more than 3,000 a month**. The City delivers about **3,000 subsidised homes a year** with about R1 billion of state funding (EWN, 7 Oct 2026; verified 8 Dec 2026) [20]. Other reports give a Western Cape figure of about 650,000 and say municipal databases hold incorrect records (search only) [57]. More than 413,000 Western Cape applicants have waited over 10 years (search only) [57].
- **Rents:** PayProp's Q2 2026 index put the Western Cape average rent at **R12,561 a month**, up **R1,107 (9.7%)** in a year. It is the most expensive province (EWN, 18 Sep 2026; verified 8 Dec 2026) [21]. PayProp's Q1 2026 release says the Western Cape was the first province above R12,000, with 7.4% growth (verified) [22]. TPN reports national rental escalation of 4.76% in Q3 2025, above CPI of 3.4% (search only) [23].
- **Home values:** In the City's open suburb data, the median freehold value rose by a median of **17%** between GV2022 (July 2022 valuation date) and GV2025 (1 July 2025). The middle 80% of suburbs rose by between 6% and 36% (our calculation from [2], 8 Dec 2026). The rise is uneven. For example, Constantia's median went from R7.5m to R9.5m (+27%) and Langa's from R490,000 to R580,000 (+18%), while Woodstock (+1%) and Observatory (+1%) barely moved. These are **valuations of freehold homes only**, not sale prices. Flats (sectional title) are not included, and most inner-city homes are flats.
- **Social housing:** About 46,044 social housing units were completed nationally from 1997 to 2023, and about 5,000 in the Western Cape (Social Housing Portal, via Daily Maverick, 2024; search and article) [40].
- **Policy context:** The City has no final inclusionary housing policy. An opposition councillor says it has been pushed to 2027 (search only; partisan source) [45]. In July 2026 the Constitutional Court ruled in the Tafelberg case on the duty to provide well-located affordable housing (reported by EWN; search only) [48]. Local government elections took place in 2026, so housing is politically live.

**Displacement evidence is thin.** Research on Woodstock, Salt River and Bo-Kaap is mostly qualitative: theses, interviews and journalism [50][51]. One report says nobody knows exactly how many people have been displaced from Woodstock and Salt River (search only) [50]. No open, systematic count of evictions or forced moves exists for Cape Town.

---

## 3. Who needs it

| User group | Real use case |
|---|---|
| Tenant and land-justice groups (e.g. Ndifuna Ukwazi, Reclaim the City, DAG) | Evidence for submissions on land release, inclusionary housing and the Tafelberg follow-up. Show where rent burden is high and new supply is low. |
| Journalists (GroundUp, Daily Maverick, EWN, Cape Argus) | Check claims such as "Cape Town rents up R1,100" against local data. Get suburb context with sources for stories on semigration, short-term rentals and evictions. |
| Ward councillors and subcouncils | See value change, building activity and rent burden for their area, with the uncertainty shown. Useful when engaging on the Integrated Human Settlements Sector Plan. |
| Residents and ratepayers | Understand how their suburb's valuation changed between rolls (this drives rates), and how it compares with incomes in the area. |
| Researchers (UCT ACC, Stellenbosch, UWC, HSRC) | A clean, documented suburb-year panel of values, building approvals and survey indicators, ready for study. |
| City and provincial planners | An outside check on where affordability pressure and supply diverge, using their own published data. |
| Social housing institutions and small landlords | Spot areas with high renter burden and active building approvals (opportunity and risk). |

---

## 4. Existing work

**South Africa**

| Project | What it does well | Gap |
|---|---|---|
| CAHF **Citymark** dashboards [24] | Deeds-based stock and transactions by market segment for all 8 metros, including subsidised stock and first-time buyers. Built on Lightstone data. CC BY 4.0 site footer. | Last updated July 2022 (data to Dec 2021). Metro level, not suburb. No incomes, no rents. |
| CAHF / World Bank Cape Town market report (2018) [26]; CAHF National Property Market Report 2024 [25] | Strong segmentation of the market by value band. Cape Town holds 20.7% of national residential value (2024 report). | Static PDFs; aging. |
| **Social Housing Portal** (HSRC, UFS, SHRA, NASHO, DAG, Ndifuna Ukwazi) [40] | Open register of social housing projects and units. | Supply only; no affordability or price data. |
| City of Cape Town Open Data Portal [14] | Publishes the key raw layers (see section 5). | No combined view, no uncertainty, little explanation. |
| PayProp Rental Index [22], TPN Residential Rental Monitor [23] | Quarterly rent and arrears trends from real leases. | Province level in public reports; commercial data. |
| Lightstone, Property24 trends, Pam Golding reports | Detailed price data. | Paid or terms forbid reuse. |
| Academic and activist research [50][51] | Rich accounts of displacement in Woodstock, Salt River, Bo-Kaap. | Qualitative; no repeatable indicators. |
| Wazimap (OpenUp) [49] | Census profiles by area. | Census 2022 small-area income not available. |

**International**

| Project | What it does well | Lesson |
|---|---|---|
| ONS Housing affordability in England and Wales [53] | Official ratio of median and lower-quartile house price to residence-based earnings, down to small areas using modelled income. | The model to follow: median and lower-quartile ratios, revised annually, with clear caveats (transactions only, not mix-adjusted). |
| Urban Displacement Project, UC Berkeley [52] | Neighbourhood typologies of gentrification and displacement risk. Flags unreliable areas (coefficient of variation above 30%). | Method choice changes results a lot. A Boston comparison found four methods flagged 25 to 119 of 180 tracts, and only 7 tracts were flagged by all four [52]. Show method sensitivity; avoid hard labels. |
| Eviction Lab, Princeton (unverified, site blocked) | National eviction filing data. | No South African equivalent of open eviction court data exists. |
| Inside Airbnb [38] | Short-term rental listings for Cape Town (latest 23 Sep 2026), CC BY 4.0. | Useful context for tourism pressure in Bo-Kaap and the Atlantic Seaboard. |

**The gap Public Intelligence can fill:** one open, sourced, suburb-level view that links (a) valuation change, (b) household income and rent burden, (c) new building activity and (d) public housing supply, with sample sizes and error bars shown and no ranking.

**Potential partners:** CAHF (data and method), City of Cape Town Research Analytics and Valuations Department (data owners), Social Housing Portal partners (HSRC, DAG, Ndifuna Ukwazi), DataFirst (survey data), OpenUp (civic tech).

---

## 5. Data sources

Access types: open API / open file / registered / restricted / paid.

| Source | Publisher | URL | Access type | Format | Coverage and update frequency | Licence | Verified? (date) | Quality notes |
|---|---|---|---|---|---|---|---|---|
| Valuations Suburbs for 2022 and 2025 | City of Cape Town (CCT) | [2] | Open API | ArcGIS FeatureServer (table) | 659 suburbs, 648,348 freehold residential properties; per new General Valuation (GV2022, GV2025); item updated 24 Jul 2026 | CCT open data terms [13] | Yes, queried 8 Dec 2026 | Fields: suburb, number of homes, median land and building area, median GV2022 and GV2025 value. **Freehold only.** 33 suburbs have fewer than 30 homes. Valuation ≠ sale price. |
| Valuations Suburbs 2018/2022 and 2012/2015 | CCT | [3][4] | Open API | FeatureServer | Same format; lets you build a 2012–2025 series | CCT terms | Yes, catalogue checked 8 Dec 2026 | Suburb boundaries change between vintages; check joins. |
| Number of Properties by Suburb and Value Band | CCT | [5] | Open (app) | ArcGIS app | Value-band counts by suburb | CCT terms | Catalogue entry seen 8 Dec 2026 | Useful for "share of homes under R X". Fields not checked. |
| 2024 Cape Town Household Survey | CCT Policy and Strategy (Research Analytics) | [6] | Open API + open file (CSV 10.6 MB) | FeatureServer, CSV, metadata PDF | 8,318 households; fieldwork 17 Feb to 30 Sep 2024; next round expected 2027 | CCT terms | Yes, downloaded and profiled 8 Dec 2026 | Monthly household income in 11 bands; 17% "don't know". Tenure, rent/bond spend (`exp_acc`), dwelling type, weights. Sample designed for ±15% margin per suburb at 95% confidence; median 41 households per suburb (min 6). Person-level migration questions ("reason moved", including "forced relocation" and "lower cost of living") exist in the questionnaire but are **not** in the public file. |
| Building Plan Approvals 2014 to 2026 | CCT Building Development Management | [1] | Open API | FeatureServer (table) | 247,845 records, FY 2014-15 to 2025-26; item updated 1 Sep 2026 | CCT terms | Yes, queried 8 Dec 2026 | Has ward, suburb, erf number, units, floor area, value, submission and approval dates, RDP/low-cost flag. Messy categories (e.g. "No", "N0", "nNo"; 19,043 blank flags). Layer name says "2014_to_2025" but item title says "2026": pin by item ID. Approved ≠ built. |
| Population Estimates (suburb / small area) | CCT Research Analytics | [7] | Open API | FeatureServer | Modelled annual population and households; based on Census 2022 plus dwelling stock | CCT terms | Yes, 8 Dec 2026 | Planning estimate, not a count. |
| Land Parcels | CCT | [8] | Open API | FeatureServer (polygons) | 853,089 parcels with SG code, address, suburb, ward, zoning, property number | CCT terms | Yes, 8 Dec 2026 | No owner names. Use to map building approvals by erf. |
| Wards (2000 to 2026 vintages) | CCT | [9] | Open API | FeatureServer | All ward sets incl. 2026 | CCT terms | Catalogue entry seen 8 Dec 2026 | Needed for a ward view; ward-suburb crosswalk is lossy. |
| Zoning; Urban Development Zones | CCT | [10] | Open API | FeatureServer | Current zoning; UDZ tax-incentive area (CBD, Woodstock, Salt River, Observatory) | CCT terms | Catalogue entry seen 8 Dec 2026 | UDZ is relevant context for inner-city change. |
| City rental stock; Affordable Housing Projects (Sep 2023) | CCT | [11] | Open (app, XLSX) | App, XLSX | Council rental units; project locations | CCT terms | Catalogue entry seen 8 Dec 2026 | Affordable projects list is from 2023; may be stale. |
| Municipal arrears by suburb | CCT | [12] | Open API | FeatureServer | Monthly, 2025 to Sep 2026, by service and age of debt | CCT terms | Yes, 8 Dec 2026 | Possible stress indicator; needs care (not a household measure). |
| GV2025 Provision Roll (per property) | CCT Valuations | [16][17] | Open web search, one property at a time | Web app | About 970,000 properties; valuation date 1 Jul 2025, in force from 1 Jul 2026 [15] | Not stated | Page exists, 8 Dec 2026; owner-name content not checked | Includes a "view sales" function per property (search only) [18]. **Do not scrape.** Ask the City for aggregated sales by suburb instead. |
| Deeds transfers (DeedsWeb) | Office of the Chief Registrar of Deeds | [27][28][29] | Paid (subscription, per search) | Web, PDF | National; continuous | Statutory fees | gov.za pages verified 8 Dec 2026; DeedsWeb site had a certificate error | Contains owner names, ID numbers, marital status, prices, bonds [28]. Fee amounts not confirmed. No official bulk export found. |
| WinDeed transfer data | LexisNexis WinDeed (reseller) | [30] | Paid | Report | Transfers since 2002, by suburb/township and date range | Commercial | Verified 8 Dec 2026 | **R18.71 per transfer line excl. VAT.** Includes owner and buyer names → POPIA. Lightstone and AfriGIS also resell (unverified). |
| CAHF Citymark | Centre for Affordable Housing Finance in Africa | [24] | Open (dashboard) | Interactive dashboard | 8 metros, 2012–2021; updated July 2022 | Site footer CC BY 4.0 | Verified 8 Dec 2026 | Built on Lightstone deeds data. Good for metro context and segment checks; no suburb data. |
| PayProp Rental Index | PayProp | [22] | Open file (report) | PDF / blog | Quarterly; province level | Copyright (assumed) | Verified 8 Dec 2026 | Leases managed on PayProp only (agent-managed, formal market). Cite only; ask for suburb-level partnership. |
| TPN Residential Rental Monitor | TPN Credit Bureau (MRI Software) | [23] | Registered / open report | PDF | Quarterly; province level | Copyright | Search only | Tenant payment and escalation data; agent-managed leases. |
| Census 2022 | Stats SA; DataFirst | [33][36] | Open file + registered | CSV, SuperWEB2 | Once | Stats SA terms | Search only | **Household income not released** (reporting and coverage bias) [33][34][35]. Ward community profiles not released; ward estimates cover only age, sex and population group [32]. Tenure and dwelling type available at higher levels. |
| Income and Expenditure Survey 2022/23 | Stats SA | — | Registered (microdata) | Microdata | National/provincial | Stats SA terms | (unverified) | Stats SA points users here for income instead of the census [33]. Not small-area. |
| Selected building statistics, P5041.1 | Stats SA | [31] | Open file | PDF (+ Excel time series, unverified) | Monthly; by large municipality (unverified for 2026 editions) | Stats SA terms | PDF URLs confirmed by search; site blocked automated download | Plans passed and buildings completed, reported by municipalities. Good cross-check for the City's own approvals data. |
| SARS Tax Statistics | SARS and National Treasury | [37] | Open file | PDF/Excel | Annual; average taxable income by municipality | Not checked | Search only | Municipal level only; excludes non-taxpayers. Not useful below metro level. |
| Social Housing Portal | HSRC, UFS, SHRA and civil society | [40] | Open (web) | Interactive | Social housing projects, 1997 onward | Not checked | URL confirmed via article; portal not opened | Supply side context. |
| Inside Airbnb, Cape Town | Inside Airbnb | [38] | Open file | CSV | Quarterly snapshots; latest 23 Sep 2026 | CC BY 4.0 | Verified 8 Dec 2026 | Scraped listings (their method), not bookings. Use as context only. |
| Western Cape informal settlements layer | Western Cape Government | [43] | Restricted (token required) | ArcGIS | Unknown | Unknown | Tried 8 Dec 2026: "Token Required" | Request access, or use the City's informal settlement data (not found as open data). |
| HDA research and LaPsis | Housing Development Agency | [42] | Unclear | PDF reports | Older informal settlement status reports (2012–2013) | Not stated | HDA home page verified; LaPsis page returned 404 | No current open data portal found. |
| Property24 / Private Property listings | Commercial portals | [39] | Restricted | Web | Daily | Terms forbid robots and copying | Property24 terms verified 8 Dec 2026 | **Do not scrape.** Clause bans "any robot, spider, other automatic device or manual process to monitor or copy any part of the website". |

---

## 6. Methods

**State of the art**
- **Price-to-income ratio.** Median (and lower-quartile) house price divided by median (and lower-quartile) annual household income or earnings in the same area and period. ONS publishes both median and lower-quartile ratios and warns that prices cover only homes that sold and are not mix-adjusted [53].
- **Rent burden.** Share of renting households paying more than 30% of income on rent. This is a common international threshold (not verified in a source here).
- **Residual income.** What a household has left after housing costs, compared with a minimum basket (for example the PMBEJD household affordability basket used in product 10). Better for low incomes than a ratio.
- **Price indices.** Repeat-sales and hedonic indices need transaction data. Without Deeds data, use the change in median valuation between rolls and state that it is not a price index.
- **Displacement and gentrification.** Typology methods (Urban Displacement Project, Freeman, Landis) combine vulnerability (renters, low income), demographic change and market change [52]. Direct measurement needs migration or eviction data, which is rare. Results depend strongly on method [52].

**Recommended MVP method (suburb level, open data only)**
1. **Unit:** City "official suburb". All three core datasets use it. Offer a ward view only as an aggregation, with a clear note that it is approximate.
2. **Value side:** median freehold valuation per suburb for GV2018, GV2022 and GV2025 [2][3]. Show the change between rolls. Label clearly: "municipal valuation, freehold homes only, not sale prices".
3. **Income side:** weighted median monthly household income per suburb from the 2024 Household Survey [6], estimated from the income bands (interpolate within bands; Pareto or log-linear for the top band). Record the method.
4. **Value-to-income ratio:** median GV2025 value ÷ (12 × median monthly household income). Publish for suburbs with enough survey cases only (see below).
5. **Rent burden:** among renting households in the survey, the weighted share whose rent (`exp_acc`) is above 30% of income. An exploratory test on the public file gave about 43% citywide (1,281 usable renting households, band midpoints, design not fully accounted for). This is **not** a finding; it only shows the method works.
6. **Supply side:** residential units approved per 1,000 households per suburb per year, from building plan approvals [1] and the City population estimates [7]. Separate private, public and RDP/low-cost.
7. **Context layers (no scoring):** Urban Development Zone, social housing projects, council rental stock.
8. **No composite "displacement risk" score in v1.** Show indicators side by side. Displacement explanations are analyst-written and reviewed, per board rules.

**How to show uncertainty**
- Survey estimates: use the survey weights and design-based (or bootstrap) 90% or 95% intervals per suburb. Publish `n` (households interviewed) next to every number.
- Ratio intervals: propagate the income interval into the ratio (the valuation median has no sampling error, but it has valuation error; say so in words).
- Suppress or grey out suburbs with fewer than about 30 survey households or where the interval is wider than a set limit. Group small suburbs into larger areas where needed.
- Show the time gap: values are at 1 July 2025; incomes are from Feb–Sep 2024. Label this "period mismatch" on the map.
- Use bands or dots with interval bars, not a single bright colour ramp that implies precision.

**Pitfalls**
- Valuations lag and smooth the market. Objections (about 13,300 for GV2025 [15]) and supplementary rolls change values later.
- Freehold-only data misses flats, which dominate inner-city areas like Woodstock and Sea Point. Low change there may be an artefact.
- Survey income has 17% "don't know"; treat as missing, test sensitivity.
- Survey suburbs (about 207) and valuation suburbs (659) do not match one to one. Build and publish a crosswalk.
- Building plan approvals include additions, patios and non-residential work; filter carefully. Approval is not completion.
- Ward boundaries changed for 2026; never mix ward vintages.
- Do not infer that a suburb "is being gentrified" from value change alone.

---

## 7. Legal, ethical and safety risks

**POPIA**
- The Deeds registry and DeedsWeb hold owner names, ID numbers and marital status [28]. WinDeed transfer reports include owner and buyer names [30]. If bought later, ingest only into a restricted zone and aggregate to suburb-period before anything reaches the marts (as the earlier research already set out).
- The per-property valuation roll is open for public inspection under the Municipal Property Rates Act (s49/s50) [54]. Whether the online roll shows owner names was **not verified**. Either way, public availability is not a blanket POPIA exemption (POPIA s15 compatibility test). Do not harvest the roll.
- The open City layers used in the MVP contain no names. The City states the building plan data was processed under POPIA so no personal information is disclosed [1]. The household survey file has household IDs and suburb only, but combining many variables in very small suburbs (minimum 6 households) could allow re-identification. Publish only aggregates with minimum cell sizes.
- Align with the ASSAF POPIA Code of Conduct for Research [55].

**Licences and terms**
- City of Cape Town open data: terms page is a disclaimer, data provided "without any remuneration" under the Open Data Policy; no named licence, no attribution clause found [13]. Ask the City to confirm reuse and attribution in writing before release.
- Property24: terms ban robots, spiders and copying without written permission [39]. Do not scrape any listing portal.
- PayProp/TPN: cite published figures; any deeper use needs a data agreement.
- CAHF: CC BY 4.0 site footer [24]; confirm it applies to Citymark data.
- Inside Airbnb: CC BY 4.0 [38].

**Political sensitivity**
- Housing, land release and inclusionary housing are contested between the City, the province, opposition parties and activists [45][48]. 2026 was an election year. Expect any map to be quoted selectively.
- Waiting-list numbers differ by source (490,314 vs. 600,000+ vs. 650,000) [20][57]. Show each with its definition; do not pick one.

**Harm**
- Labelling suburbs as "gentrifying" or "unaffordable" can stigmatise residents, feed speculation ("next hot suburb"), or be used to justify evictions or price rises.
- Showing informal settlements or backyard areas in detail can expose vulnerable people to land-invasion units or eviction. Keep such layers at suburb level.

**Mitigations**
- No rankings, league tables or "top 10" lists (board rule). No composite risk score in v1.
- Claim levels: value change and rent burden are `observation`; any link between new building and affordability is `association`; displacement is `explanation`, analyst-only, reviewed.
- Every number shows source, date, `n`, interval, and the period gap.
- Public correction pathway; pre-release review by a tenant organisation and a housing economist.
- Suppression rules for small suburbs.

---

## 8. Experts and reviewers to approach

Organisations and units only (no personal contact details):

- **Centre for Affordable Housing Finance in Africa (CAHF)**, FinMark Trust: market segmentation, Citymark, deeds methods [24].
- **City of Cape Town, Policy and Strategy Department (Research Analytics)**: owners of the Household Survey and population estimates [6][7].
- **City of Cape Town Valuations Department**: valuation methods, aggregated sales [17].
- **African Centre for Cities (ACC), University of Cape Town**: urban research [49].
- **DataFirst, University of Cape Town**: survey microdata and Census 2022 geography [33].
- **Human Sciences Research Council (HSRC)**: Social Housing Portal partner; housing research [40].
- **Development Action Group (DAG)**: affordable and backyard rental housing in Cape Town [49].
- **Ndifuna Ukwazi**: land justice, evictions, tenure; Social Housing Portal partner [49].
- **Isandla Institute**: informal settlements and urban land [49].
- **Socio-Economic Rights Institute (SERI)**: evictions and right to housing; legal review of harm risks [49].
- **South African Cities Network (SACN)**: city indicators and the State of Cities reports [49].
- **Social Housing Regulatory Authority (SHRA)**: social housing data (via the portal) [40].
- University departments working on Woodstock/Salt River/Bo-Kaap research: UCT, Stellenbosch, UWC, University of Johannesburg (authors of studies in [50][51]).

---

## 9. Funding angles

| Funder / programme | Angle | Link | Status |
|---|---|---|---|
| National Lotteries Commission (Charities sector) | NPO funding; requires NPO registration | [56] | Verified 8 Dec 2026 |
| RAITH Foundation | South African social justice funder (core, emergency, discretionary, institutional grants) | [56] | Site under revamp; housing focus not confirmed |
| DG Murray Trust | "Civil society and public innovation"; describes itself as a strategic investor, not a grant-maker | [56] | Verified; fit uncertain |
| Luminate (Omidyar Group) | Africa programme on technology and social justice; focus on Nigeria and Kenya | [56] | Verified; South Africa not confirmed |
| CAHF / FinMark Trust | Co-production or data partnership rather than grant | [24] | Partner angle (unverified as funder) |
| National Treasury Cities Support Programme | Supported Citymark in the past (via UKESA listing) | — | Page did not load; (unverified) |
| Ford Foundation (Southern Africa), Open Society Foundations | Historic funders of SA civil society and urban rights work | — | Pages returned 404; (unverified) |

---

## 10. Feasibility against the 5 gates

| Gate | Status | Reason |
|---|---|---|
| **Data** | **Risk** (fail as written; pass with changes) | Ward-level price-to-income from transfers + census is not possible: Deeds is paid, Census 2022 income was withdrawn and ward profiles were never released. Open City data supports a suburb-level version (valuations 2012–2025, household survey 2024, building approvals 2014–2026). No open rents below province level. |
| **Method** | **Risk** | Methods are standard (ONS-style ratios, rent burden, survey intervals). Main issues: valuations are not prices, freehold only, survey `n` is small per suburb (median 41), suburb crosswalks, period mismatch. Needs a named domain reviewer (CAHF or a housing economist). |
| **Value** | **Pass** | No open tool combines these sources with uncertainty. Strong demand from tenant groups, journalists and councillors, sharpened by the Tafelberg ruling and the 2026 elections. |
| **Safety** | **Risk** | Stigma, speculation, political misuse, and eviction risk if fine-grained. Manageable with no ranking, suburb-level minimum, suppression rules, claim levels and community review. Paid Deeds data would add POPIA risk. |
| **Upkeep** | **Pass with risk** | New valuation rolls every 3–4 years (GV2018, GV2022, GV2025); household survey every 2–3 years (next 2027); building approvals updated about annually. Low monthly effort. But City layer names and IDs change (the "2014_to_2025" layer now holds 2026 data); pin item IDs and alert on schema change. |

---

## 11. Recommended changes to the MVP and open questions

**Recommended changes**
1. **Change the unit from ward to suburb.** Offer wards as an approximate roll-up only.
2. **Replace "price" with "municipal valuation"** (GV2022 → GV2025, freehold) and say so in the title. Keep "price" for a later version with licensed Deeds data.
3. **Replace census income with the 2024 Cape Town Household Survey**, with design-based intervals and `n` shown.
4. **Add rent burden** for renters (from the same survey). It answers "who is pushed" better than a price ratio.
5. **Add building approvals** (residential units per 1,000 households; private vs. public vs. low-cost) as a supply indicator.
6. **No composite displacement score in v1.** Add analyst-written explanations for a few areas (e.g. Woodstock, Salt River, Bo-Kaap) only after review with community organisations.
7. **Drop listings from scope** until a data agreement exists (PayProp, TPN, or a portal). Do not scrape.
8. **Budget option for v2:** a suburb-aggregated Deeds extract (WinDeed list price R18.71 per transfer line excl. VAT [30]), with names stripped at ingestion. Or seek a data partnership via CAHF/Lightstone.

**Open questions**
- Will the City provide aggregated sale prices by suburb and year (it holds sales for valuation)? Who in Valuations can approve this?
- Will Research Analytics release suburb tables of the person-level migration questions (`suburb_previous`, `suburb_reason`, including "forced relocation" and "lower cost of living")? This would be the first direct displacement indicator.
- Does the online GV2025 roll display owner names? (Not checked.)
- Does the City's Open Data Policy allow reuse with attribution, including commercial reuse by others of our derived data?
- Is the Census 2022 tenure and dwelling data available at sub-place level via SuperWEB2, and can DataFirst's harmonised geographies link it to City suburbs?
- Can PayProp or TPN share suburb or metro-level rent medians under a non-profit agreement?
- Is a sectional-title valuation summary by suburb available (to cover flats)?
- What minimum `n` and interval width should trigger suppression? Agree with the domain reviewer.

---

## 12. Sources

All URLs accessed or found on 8 December 2026.

1. Building Plan Approvals 2014 to 2026 (CCT ArcGIS item): https://www.arcgis.com/home/item.html?id=a9a32e2ecc074b318ee0ad136fb7e2af ; service: https://services6.arcgis.com/nyYfO9SxHU2ChQd9/ArcGIS/rest/services/Building_Plan_Approvals_2014_to_2025/FeatureServer
2. Valuations Suburbs for 2022 and 2025: https://www.arcgis.com/home/item.html?id=a4c2a0c4bff74874b1c0e6105c50b516 ; service: https://services6.arcgis.com/nyYfO9SxHU2ChQd9/ArcGIS/rest/services/Valuations_Suburbs_for_2022_and_2025/FeatureServer
3. Valuations Suburbs 2018 and 2022: https://www.arcgis.com/home/item.html?id=3f104d2367ec4c9f9db0af2b3131d000
4. Valuation Suburbs 2012 and 2015: https://www.arcgis.com/home/item.html?id=194092121ac34fd88cbbf56264f50d08
5. Number of Properties by Suburb and Value Band: https://www.arcgis.com/home/item.html?id=ab2e565542fd4a669a1ae1869f41cfdf
6. 2024 Household Survey (feature service): https://www.arcgis.com/home/item.html?id=75ebd83593e24f1390cceb07ab234bb6 ; full CSV: https://www.arcgis.com/home/item.html?id=7c1482a0b8504db7868cdc5eb0e2b7ec ; metadata and questionnaire PDF: https://www.arcgis.com/home/item.html?id=66eda514f18f4652974d3a04cfb33c33
7. Population Estimates (suburb level): https://www.arcgis.com/home/item.html?id=61bd1a6c374d44a093862784b79f6c23
8. Land Parcels: https://www.arcgis.com/home/item.html?id=7c59bb7a1b724d11a70d3db591233df1
9. Wards (2000–2026): https://www.arcgis.com/home/item.html?id=358f42b351c2451f89e2b38dd6f2668f
10. Zoning: https://www.arcgis.com/home/item.html?id=f9fa900cf08d4036a5a8f033a14ff8a0 ; Urban Development Zones: https://www.arcgis.com/home/item.html?id=66f915e0c1c3485782d03d3d18f0786d
11. City rental stock: https://www.arcgis.com/home/item.html?id=3a8560e7ecd3476faca981194d8da3f5 ; Affordable Housing Projects Sep 2023: https://www.arcgis.com/home/item.html?id=2f2e35603c1246f4af1b61491a534390
12. Municipal Arrears by Suburb: https://www.arcgis.com/home/item.html?id=fa66ed0fe8464e2696bc1284b6a788c9
13. CCT open data terms of use: https://www.capetown.gov.za/General/Terms-of-use-open-data
14. CCT Open Data Portal: https://www.capetown.gov.za/City-Connect/All-City-online-services/open-data-portal ; hub: https://odp-cctegis.opendata.arcgis.com/
15. CCT Valuation Department, "Update of current property valuation processes" (17 Jul 2026), published as GV2025 Factsheet: https://www.capetown.gov.za/_documents/resource.capetown.gov.za/documentcentre/Documents/Graphics and educational material/GV2025_Factsheet.pdf
16. GV2025 Provision Roll search: https://web1.capetown.gov.za/web1/gv2025/
17. CCT general and supplementary valuations: https://www.capetown.gov.za/Family%20and%20home/residential-property-and-houses/property-valuations/general-and-supplementary-valuations
18. CCT Property Sales Search Guide GV2025 (search only): https://www.capetown.gov.za/_documents/resource.capetown.gov.za/documentcentre/Documents/Procedures, guidelines and regulations/PropertySalesSearchGuideGV2025.pdf
19. CCT 2022 Census Cape Town profile (search only): https://resource.capetown.gov.za/documentcentre/Documents/City%20research%20reports%20and%20review/2022_Census_Cape_Town_profile.pdf
20. EWN, "Cape Town's housing crisis spirals, as demand grows by more than 3,000 a month" (7 Oct 2026): https://www.ewn.co.za/2026/10/07/cape-towns-housing-crisis-spirals-as-demand-grows-by-more-than-3-000-a-month
21. EWN, "Cape Town rents jump by more than R1,100 in a year" (18 Sep 2026): https://www.ewn.co.za/2026/09/18/cape-town-rents-jump-by-more-than-r1-100-in-a-year
22. PayProp, "Rental growth rebounds in Q1 2026, but not everywhere": https://www.payprop.com/blog/rental-growth-rebounds-in-q1-2026-but-not-everywhere
23. TPN Residential Rental Monitor Q3 2025 (MRI Software, search only): https://www.mrisoftware.com/za/resources/residential-rental-monitor-q3-2025/
24. CAHF Citymark: https://housingfinanceafrica.org/projects/citymark/
25. CAHF National Property Market Report 2024 (search only): https://obs.org.za/cms/wp-content/uploads/2024/09/National-Property-Market-Report-2024-Final-b.pdf
26. CAHF for World Bank, Cape Town's Residential Property Market (search only): https://documents1.worldbank.org/curated/ru/949651559538607449/pdf/Cape-Town-s-Residential-Property-Market-Size-Activity-Performance-Size-Activity-Performance.pdf
27. DeedsWeb FAQ (certificate error on fetch): https://deedsweb.deeds.gov.za/deedsweb/faqs.jsp
28. gov.za, Subscribe to DeedsWeb: https://www.gov.za/services/services-residents/place-live/subscribe-deedsweb
29. gov.za, Get Deeds Registry information: https://www.gov.za/services/place-live/get-deeds-registry-information
30. WinDeed transfer data: https://www.windeed.co.za/?p=482
31. Stats SA P5041.1, August 2026 (search only; blocked): https://www.statssa.gov.za/publications/P50411/P50411August2026.pdf
32. Stats SA Ward statistical product technical note (search only): https://www.statssa.gov.za/wp-content/uploads/2025/11/Ward-statistical-product-technical-note.pdf
33. DataFirst, Census 2022 catalogue (search only): https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/1131 ; DataFirst home (verified): https://www.datafirst.uct.ac.za/
34. eNCA, "Stats SA withdraws some 2022 census data" (search only): https://www.enca.com/news-top-stories/stats-sa-withdraws-some-2022-census-data
35. Daily Maverick, "We can't throw the entire Census 2022 in the bin" (22 Aug 2024, search only): https://www.dailymaverick.co.za/article/2024-08-22-we-cant-throw-the-entire-census-2022-in-the-bin-says-stats-sa-official/
36. Stats SA, Update on phase 2 of release of Census 2022 data (search only): https://statssa.gov.za/?p=17568
37. SARS Tax Statistics 2025 (search only): https://www.sars.gov.za/2025-tax-statistics-pdf/
38. Inside Airbnb, Get the data: https://insideairbnb.com/get-the-data/
39. Property24 terms and conditions: https://www.property24.com/terms-and-conditions
40. Social Housing Portal: http://www.socialhousingportal.org.za/ ; Daily Maverick (2 Jul 2024): https://www.dailymaverick.co.za/article/2024-07-02-a-new-data-tool-aims-to-revolutionise-the-publics-access-to-social-housing-information
41. Daily Maverick, "What is social housing and how does it work in the City of Cape Town" (2 Oct 2024, search only): https://www.dailymaverick.co.za/article/2024-10-02-what-is-social-housing-and-how-does-it-work-in-the-city-of-cape-town
42. Housing Development Agency: https://thehda.co.za/ ; research archive (search only): https://thehda.co.za/multimedia/research
43. Western Cape Government, CoCT Informal Settlements service (token required): https://gis.westerncape.gov.za/server2/rest/services/SpatialDataWarehouse/CoCT_InformalSettlements/MapServer
44. Cape Argus/IOL, "The true scale of South Africa's housing backlog revealed" (21 Mar 2026, search only): https://iol.co.za/capeargus/news/2026-03-21-the-true-scale-of-south-africas-housing-backlog-revealed/
45. AllAfrica/GroundUp, "What Cape Town can still do to address its housing crisis" (Feb 2026, search only): https://allafrica.com/stories/202602250112.html ; GOOD party statement (search only): https://forgood.org.za/two-year-delay-on-cape-towns-affordable-and-inclusionary-housing-policy-deepens-the-crisis/
46. Business Day, "Elections 2026: affordable housing" (14 Oct 2026, search only): https://www.businessday.co.za/news/2026-10-14-elections-2026-affordable-housing-has-the-city-of-cape-town-done-enough/
47. CCT, revised Municipal Planning By-law (search only): https://www.capetown.gov.za/Media-and-news/Cape Town's revised Municipal Planning By-law to enable more affordable housing
48. EWN, "Cape Town affordable housing progress questioned nearly decade after Tafelberg court case" (9 Oct 2026, search only): https://www.ewn.co.za/2026/10/09/cape-town-affordable-housing-progress-questioned-nearly-decade-after-tafelberg-court-case
49. Organisations (home pages verified 8 Dec 2026): Ndifuna Ukwazi https://nu.org.za/ ; Development Action Group https://www.dag.org.za/ ; Isandla Institute https://www.isandla.org.za/ ; SERI https://www.seri-sa.org/ ; African Centre for Cities https://www.africancentreforcities.net/ ; SA Cities Network https://www.sacities.net/ ; OpenUp https://openup.org.za/
50. Woodstock and Salt River research (search only): White Rose eprint, "Woodstock was a 'lekka' place": https://eprints.whiterose.ac.uk/id/eprint/228964/ ; UCT, "The experiential effects of gentrification": https://open.uct.ac.za/items/442531e9-7fa5-4f30-bdb5-23cbf3b777ee ; Springer (2025), Salt River art-washing: https://link.springer.com/article/10.1007/s10901-025-10194-1 ; Stellenbosch thesis: https://scholar.sun.ac.za/handle/10019.1/98850 ; Bizcommunity: https://www.bizcommunity.com/Article/196/712/151226.html ; Daily Maverick (17 Sep 2018): https://www.dailymaverick.co.za/article/2018-09-17-gentrification-victims-the-dreyer-familys-struggle-to-keep-a-roof-over-their-head-under-a-city-bridge ; MIT DUSP: https://dusp.mit.edu/projects/anti-gentrification-planning-post-industrial-woodstock-cape-town-sa
51. Bo-Kaap research (search only): UJ, "Tourism gentrification in Cape Town's Bo-Kaap": https://pure.uj.ac.za/en/publications/tourism-gentrification-in-cape-towns-bo-kaap-socio-economic-trans/ ; Bulletin of Geography (2025): https://bazhum.muzhp.pl/media/texts/bulletin-of-geography-socio-economic-series/2025-numer-69/bgss69_9_129-143-2025_LGfoCNA.pdf ; Revista Română de Geografie Politică (2025): https://rrgp.uoradea.ro/art/2025-2/rrgp.272104-393.pdf ; Kotze (2013), Urbani Izziv: https://doaj.org/article/17d252361f464081ac6b02915cf32195 ; Al Jazeera (18 Mar 2026): https://www.aljazeera.com/features/2026/3/18/in-cape-towns-historic-bo-kaap-homes-under-siege-from-rich-foreign-buyers
52. Urban Displacement Project methodology (search only): https://www.urbandisplacement.org/wp-content/uploads/2021/08/udp_replication_project_methodology_10.16.2020-converted.pdf ; MIT comparison of four methods: https://dspace.mit.edu/entities/publication/5d40df90-1fa4-45ed-88ec-d01381c5d6fd
53. ONS, Housing affordability in England and Wales 2024 (search only): https://www.ons.gov.uk/peoplepopulationandcommunity/housing/bulletins/housingaffordabilityinenglandandwales/2024 ; QMI: https://www.ons.gov.uk/peoplepopulationandcommunity/housing/methodologies/housingaffordabilityinenglandandwalesqmi
54. Municipal Property Rates Act 6 of 2004 (search only): https://www.gov.za/sites/default/files/gcis_document/201409/a6-04.pdf ; s50 inspection: https://shop.acts.co.za/local-government-municipal-property-rates-act-2004/50__inspection_of__and_objecti.php
55. ASSAF POPIA Code of Conduct for Research: https://www.assaf.org.za/popia/ ; Information Regulator, exemptions: https://inforegulator.org.za/knowledge-base/category/popia/chapter-4-exemption-from-conditions-for-processing-of-personal-information/
56. Funders (verified 8 Dec 2026): National Lotteries Commission https://www.nlcsa.org.za/ ; RAITH Foundation https://www.raith.org.za/ ; DG Murray Trust https://dgmt.co.za/ ; Luminate https://luminategroup.com/
57. EWN, "Flawed databases stall Western Cape housing delivery as waiting list hits 650,000" (search only): https://www.ewn.co.za/flawed-databases-stall-western-cape-housing-delivery-as-waiting-list-hits-650-000/ ; EWN, "More than 400k subsidised applicants waiting more than 10 years" (17 Sep 2026, search only): https://www.ewn.co.za/2026/09/17/more-than-400k-subsidised-applicants-waiting-more-than-10-years-for-homes-in-wc
