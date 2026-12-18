# 07 Healthcare access: research report

Question: **"Can people actually reach a clinic?"**
First version on the board: share of people more than 60 minutes from primary care, by ward, City of Cape Town.

Research date: 8 December 2026. All "verified" dates below are 8 Dec 2026 unless stated otherwise.
Reads: `docs/products/07-healthcare-access/plan.md`, `docs/research/za-data-sources.md`, `docs/architecture/03-evidence-governance-controls.md`.

How to read this report:
- **Verified** means I opened the page or queried the live service on 8 Dec 2026 and saw the claim myself.
- **(unverified)** means the claim came from a search-result summary, a secondary source, or a page that blocked automated access. Check it before you rely on it.
- Partway through, the session's web-search allowance ran out. After that I checked only by opening known URLs and querying APIs directly. Some leads therefore stay unverified. They are marked.

---

## 1. Summary

- **Verdict: go with changes.** The facility data is better than expected and the walking analysis can be done now. The public transport part cannot honestly produce one "60 minutes" number yet. No open GTFS feed exists for any Cape Town operator, and minibus taxis carry about 73% of public transport commuter trips. The 73% is my calculation from City figures in Section 2.
- **Best data: the Western Cape Department of Health facility layers** on the provincial GIS server. They are generated from the department's Sinjani database and refreshed daily. On 8 Dec 2026 they held 139 active primary care facilities in the City of Cape Town district. Every record had opening days, opening times, the national Master Facility List ID (`MHFL_UID`) and a DHIS2 ID. That is a ready-made join key to national systems.
- **New finding on taxis:** the City of Cape Town open data portal now publishes a **Taxi Routes** layer (1,466 origin–destination route lines). It also publishes a **Minibus Taxi Fares Surveyed 2023–2025** layer (1,089 rank-to-rank pairs, with rank coordinates). Neither has timetables or frequencies, but together they are enough to build a labelled "taxi scenario". Before, we had nothing.
- **Biggest value:** no public, ward-level, method-open measure of clinic access exists for Cape Town that accounts for travel mode and opening hours. The District Health Barometer stops at the district level, and Cape Town is one district. Global maps are too coarse and do not know about opening hours.
- **Second value:** after-hours access. In the provincial data only 11 of the 139 Cape Town primary care facilities are listed as open 24 hours. Most of the rest close at 16:00–17:00 on weekdays. "Can I reach a clinic that is open at 18:00?" is a sharper and more useful question than a single daytime number.
- **Biggest risk:** publishing a public transport travel time that leaves out taxis. That would overstate exclusion in exactly the poorer areas where taxis are the main mode. It could be read as "this community is cut off", which breaks the no-ranking and no-harm principles. The mitigation is to lead with walking time and show public transport as a range across scenarios.
- **Licence risk:** neither source has a named open licence. The provincial layer says only "Department of Health, CGIS". The City's 2018 health facilities layer says "all rights reserved" in its own metadata, which contradicts the portal's general terms. Get written permission before release.
- **Data conflict to show, not hide:** the national "24-hour clinics" list (Jul 2026) names only one Western Cape facility, Hanover Park CHC. The provincial layer lists 11 Cape Town facilities as open 24 hours.

---

## 2. The problem in South Africa

**Distance is still unequal.** Using NIDS wave 1 (2008), McLaren, Ardington and Leibbrandt (2014) found:
- 90% of South Africans lived within 7 km of the nearest public clinic, and about two-thirds within 2 km.
- 14% of Black African adults lived more than 5 km away, against 4% of White adults.
- About 20% of households in the poorest income quintile were more than 5 km from a facility, against 5% in the richest.
- Black African adults were less likely to report a recent consultation. [37] Verified.

**Travel time, not distance, drives use.** In Hlabisa sub-district, KwaZulu-Natal, Tanser, Gijsbertsen and Herbst (2006) modelled walking and public transport time for about 23,000 homesteads:
- Median travel time to the nearest clinic was 81 minutes.
- About 65% of homesteads were an hour or more away.
- Clinic use fell significantly as travel time rose. [38] Verified.

This is rural. Cape Town distances are shorter, but the walk-plus-taxi pattern is the same.

**Most people depend on public clinics.**
- Medical aid covered 15.5% of people nationally in 2024 and 25.4% in the Western Cape, the highest province. [41] Verified.
- Public clinics or hospitals were the first point of contact for 73.1% of household members in 2024. [42] (unverified: Stats SA blocked automated access, figure seen in a search summary)
- The Ideal Clinic programme is reported to run in 3,473 primary health care facilities nationally. [13] (unverified)

**People walk and use taxis.**
- NHTS 2020: about 17.4 million South Africans walked to their destinations, the most common mode. 10.7 million used taxis. [43] Verified.
- NHTS 2020 microdata includes a household variable for time to the nearest medical services (DataFirst catalogue 886). [44] (unverified, seen in search results)

**Cape Town specifics.**
- City Comprehensive Integrated Transport Plan update (19 Sep 2024), share of commuter trips: minibus taxis 22.4% (about 906,694 daily passenger trips), contracted bus (MyCiTi and Golden Arrow) 6.9%, rail 1.3%, walking and cycling nearly 10%, private car 57.5%. [28] Verified.
- On those figures, minibus taxis carry about **73% of public transport commuter trips** (22.4 ÷ 30.6). This is my calculation, not a City figure.
- Census 2022 population of the City: 4,772,846. [45] (unverified, City dashboard seen in search results)
- The City's live ward layer now holds the **2026 ward set: 118 wards**. [17] Verified by query.
- Primary care in Cape Town is split between two authorities (City Health and Western Cape Government Health). Of the 139 active primary care facilities on the provincial layer, 92 are run by City Health and 47 by WCG Health. [2] Verified by query.

**Opening hours.**
- Of the 139 facilities, 11 are listed as open 24 hours, all community health centres or one community day centre. The most common hours are 07:30–16:30, weekdays only. [2] Verified by query.
- A 2024 South African Medical Journal study of Western Cape children reported that after-hours access is limited when clinics close and hospitals are far away. It recommended service-area modelling. [46] (unverified, page blocked)

**International framing.**
- Weiss et al. (2020) estimated that about 9 in 10 people worldwide can reach a hospital or clinic within an hour with motorised transport, but only about 6 in 10 on foot. The paper version reports 91.1% and 56.7%. The Google Research page reports 93.3% and 58.4%. [39] The 93.3%/58.4% pair is verified on that page; the 91.1%/56.7% pair is (unverified). Cite one version and name it.
- The Lancet Commission on Global Surgery set a target of 80% of people within 2 hours of a facility able to do caesarean section, laparotomy and open fracture treatment, by 2030. [40] (unverified, page blocked; widely cited) This is about hospitals, not clinics. It is a reference point only.
- **"5 km to a clinic":** widely quoted as a South African or WHO norm. I found no official South African policy text that adopts it as a formal norm. [70] (unverified as a formal norm) Use it as a commonly used benchmark, not as "the law".

---

## 3. Who needs it

| User group | Real use case |
|---|---|
| Residents and community health committees / health facility boards | "Is there a clinic open after work near us? How long does it take on foot?" Evidence for asking for extended hours or a satellite clinic. (The Western Cape has a statutory framework for health facility boards and committees; unverified.) |
| Ward councillors and subcouncils (118 wards) | Ward-level evidence for Integrated Development Plan inputs and budget submissions. Must be presented without league tables (see Section 7). |
| City Health and Western Cape Department of Health planners | The province already publishes "DOH Health Nodes (Cape Town)" boundaries for community-oriented primary care planning. [1] An independent, open access layer can check where clinic catchments and real travel times disagree. |
| Transport planners (City Urban Mobility, provincial Mobility Department) | Shows what taxis add to clinic access. Supports the case for taxi data in GTFS and for MyCiTi route planning. |
| Journalists and civil society (for example, community-monitoring groups working on clinics) | Check claims like "people walk two hours to the clinic" with a cited, reproducible number. |
| Researchers (public health, transport) | An open, versioned travel-time matrix and facility spine for Cape Town to reuse. |

---

## 4. Existing work

| Project | What it does well | Gap for our question | Partner potential |
|---|---|---|---|
| **Western Cape DoH facility layers (Sinjani)** [1][2] | Authoritative, daily, has opening hours and national IDs | Locations only. No access measure, no population. | Data owner. Ask for written reuse permission and a data contact. |
| **District Health Barometer 2024/25** (Health Systems Trust, launched 23 Apr 2026) [11][12] | About 30 indicators for all 52 districts, from WebDHIS, BAS, PERSAL and Stats SA. Interactive dashboard with downloads. | District level only (Cape Town is one unit). Ranks districts 1–52, which we must not copy at ward level. No travel-time measure. | Method review. Context on use per head. |
| **Global maps of travel time to healthcare** (Weiss et al. 2020) [39] | Global, consistent walking and motorised surfaces | About 1 km resolution, no public transport schedules, no opening hours, OSM-based facility list | Benchmark to compare against |
| **AccessMod 5.8** (WHO tool; University of Geneva GeoHealth group) [53] | Standard tool for travel time, coverage with capacity, referral, and siting. GPL v3. | Raster friction model. No GTFS timetable routing. | Method reference; possible reviewers |
| **healthsites.io / OSM** [54], **afrimapr** [55], **WHO SSA public facility database** [56] | Open facility lists and merging workflows | Facility lists only. OSM licence is ODbL (share-alike). | Facility resolution reference |
| **McLaren et al. 2014; Tanser et al. 2006** [37][38] | Show the link between distance or time and use in South Africa | Old (2008 data; 2006 rural). Not Cape Town wards. | Academic reviewers |
| **WhereIsMyTransport (2017)** | Mapped 657 Cape Town taxi routes and 1,482 stops [29][30] | Current availability and licence unknown (unverified) | Possible data partner (commercial) |
| **GoMetro** (MIT Atlas of Popular Transport) [31] | Field-mapped Cape Town taxis. The City's list had about 800 routes; field checks found about 520 real ones. Used for COVID-19 and electrification modelling. | No public download or licence stated. Uses its own data spec, not GTFS. [35] (unverified) | Key data partner for taxi frequencies |
| **UCT thesis, Du Preez (2018)** [32] | GPS and stop data on 278 taxi routes (Apr–Aug 2017) | No data availability statement | UCT Centre for Transport Studies link |
| **Blue Dot taxi pilot** (Western Cape Mobility, May 2021–Nov 2022, about 800 taxis) [33][34] | De-identified GPS may be used for planning, per driver terms (unverified) | Pilot ended; data not public | Ask the provincial Mobility Department about aggregated speed and frequency |
| **Young Urbanists (rail timetables on Google Maps, Feb 2025)** [27] | Got PRASA Cape Town timetables onto Google Maps | Community post, not official; no public GTFS found | Possible ally for an open rail GTFS |

**The gap:** nobody publishes an open, ward-level, reproducible measure of time to an *open* primary care facility in Cape Town, by mode, with the taxi gap shown honestly.

---

## 5. Data sources

| Source | Publisher | URL | Access type | Format | Coverage and update frequency | Licence | Verified? (date) | Quality notes |
|---|---|---|---|---|---|---|---|---|
| DOH Facilities: Clinics and Community Centres (layer 0), Hospitals (1), others (2–4), All Health Facilities Search (10) | Western Cape Dept of Health and Wellness via provincial CGIS | https://gis.westerncape.gov.za/server2/rest/services/SpatialDataWarehouse/DOH_Facilities/MapServer/layers | Open API (ArcGIS REST, no login) | JSON, GeoJSON, PBF; max 2,000 records per request | Whole province: 419 active clinic-type records; Cape Town district: 139 (plus 13 hospitals). Updated daily from Sinjani "by a scheduled Python script". | **None stated.** Copyright text says "Department of Health, CGIS". General WCG website terms allow non-commercial reuse with attribution but do not mention datasets. [7] | Yes (8 Dec 2026, live queries) | Fields include `OPEN_DAYS`, `OPEN_TIME`, `MHFL_UID`, `DHIS_UID`, `NAT_CODE`, `CLASSIFICATION`, `AUTHORITY`, `SUB_DISTRICT`, `DATE_MODIFIED`. All 139 Cape Town records had hours and MFL ID. `DATE_MODIFIED` ranges from 2013-02-14 to 2025-12-03, so some records are old. Active records with coordinates only. |
| DOH Health Nodes (Cape Town), layer 5 | WC Dept of Health | same server, layer 5 | Open API | Polygons | Primary care catchment nodes for COPC planning; no date shown | As above | Yes (8 Dec 2026) | Useful to compare our travel-time catchments with official ones |
| WCG facility directory pages | WC Government | https://www.westerncape.gov.za/health-wellness/facility | Open web pages | HTML | Province; addresses and hours | WCG terms [7] | Yes (8 Dec 2026) | No bulk download seen. Use only to spot-check. |
| Health Care Facilities (Clinics, Hospitals) | City of Cape Town (Environmental Health) | https://citymaps.capetown.gov.za/agsext/rest/services/Theme_Based/ODP_SPLIT_2/MapServer/13/iteminfo?f=pjson | Open API | ArcGIS | Dated 2018. "May not necessarily contain all" facilities. Includes private facilities. | **Conflict:** layer metadata says all rights reserved and needs permission; portal says "Terms of Use" [6] | Yes (8 Dec 2026) | Do not use as the facility spine. Use only to find private facilities, with permission. |
| Clinics and CHCs opened 24 hours | National Dept of Health | https://www.health.gov.za/wp-content/uploads/2026/07/CLINICS-AND-PHCs-OPENED-24-HOURS.pdf | Open file | PDF (15 pages, created 31 Jul 2026) | National: 422 facilities. Western Cape: one entry (Hanover Park CHC). | Not stated | Yes (8 Dec 2026, text extracted) | Conflicts with the provincial layer (11 Cape Town facilities listed as 24h). Show both. |
| Master Facility List (MFL) | NDoH (CSIR-hosted) | https://mfl.csir.co.za | Registered or request | Web | National | Not known | **No.** Returned HTTP 502 on 8 Dec 2026. User guide describes registration and login. [9] | Not needed for the MVP: the provincial layer already carries `MHFL_UID`. |
| DHIS2 (WebDHIS) facility headcounts | NDoH / provinces | n/a | Restricted | n/a | Monthly, per facility | Restricted | Not verified | Needed only for capacity (2SFCA). Defer. Request aggregated data through the province. |
| District Health Barometer 2024/25 | Health Systems Trust | https://dhb.hst.org.za/ ; launch deck [11] | Open web + downloads (stated) | Dashboard, PDF | 52 districts, annual. Denominators refreshed in 2024/25, so do not compare across editions. | Not checked | Launch deck verified (8 Dec 2026). Dashboard page returned no readable content. | District level only; context indicator |
| Taxi Routes | City of Cape Town | https://citymaps.capetown.gov.za/agsext/rest/services/Theme_Based/ODP_SPLIT_6/FeatureServer/11 | Open API | Polylines | 1,466 features; fields `ORGN`, `DSTN` only. Served live; metadata updated 27 Jul 2026. | City "Terms of Use" [6] | Yes (8 Dec 2026, query) | **No stops, times or frequencies.** Route shape only. GoMetro found many City-listed routes were duplicates or outdated. [31] |
| Minibus Taxi Fares Surveyed 2023–2025 | City of Cape Town | https://services6.arcgis.com/nyYfO9SxHU2ChQd9/arcgis/rest/services/Minibus_taxi_fares_surveyed_between_2023_2025_Rev2_06112026/FeatureServer | Open API | Points/table | 1,089 rank-to-rank pairs with origin and destination rank coordinates and average fare. Metadata modified 9 Nov 2026. | City open data terms [6] | Yes (8 Dec 2026, query) | Gives **rank locations** and OD pairs, plus a cost dimension (fare). No frequency. |
| MyCiTi bus stops and routes | City of Cape Town | https://www.arcgis.com/sharing/rest/content/items/19684ea3f08b4c95ab4fe7099ed75e81?f=json | Open API | Points, lines | Live | City terms | Yes (8 Dec 2026, metadata) | Geometry only. Timetables are PDFs per route. [19] |
| MyCiTi GTFS | City of Cape Town (Transport) | none found | Request | GTFS | n/a | n/a | **No public feed found.** Not in Mobility Database. MyCiTi downloads page has PDFs only. | A 2016-era stakeholder guide promised an open GTFS feed. [20] (unverified) MyCiTi is on Google Maps, so a GTFS file exists internally. **Ask the City for it.** |
| Golden Arrow timetables | Golden Arrow Bus Services | https://www.gabs.co.za/ | Website / email request | PDF/web | About 1,300 routes (unverified) | Not stated | Site reachable (8 Dec 2026). No GTFS found. | Biggest scheduled bus gap |
| Metrorail Western Cape timetables | PRASA | https://www.prasa.com/train-schedules/ | Open web | PDF/web | New timetables effective 8 Jun 2026 [23] | Not stated | Page reachable and media release verified (8 Dec 2026) | Rail is only 1.3% of commuter trips [28]. Some stations closed. |
| Mobility Database catalogue | MobilityData | https://files.mobilitydatabase.org/feeds_v2.csv | Open file | CSV | Global, over 6,000 feeds [22] | Open | Yes (8 Dec 2026) | **Only 2 South African feeds:** Stellenbosch (inactive) and Algoa Bus (Nelson Mandela Bay). None for Cape Town. |
| OpenStreetMap (Geofabrik South Africa extract) | OSM contributors | see `za-data-sources.md` | Open file | PBF | Daily | ODbL | From earlier research (28 Nov 2026) | Walking network. Check footpath completeness in informal settlements. |
| WorldPop R2025A constrained population, 100 m, 2015–2030 | WorldPop, University of Southampton | https://hub.worldpop.org/doi/10.5258/SOTON/WP00839 | Open file | GeoTIFF | Annual estimates 2015–2030 (alpha release, "may change") | CC BY 4.0 (WorldPop standard; verified on a sister record) | Yes (8 Dec 2026, REST API) | Calibrate to Stats SA ward estimates. Alpha product: pin the version. |
| Wards | City of Cape Town | https://citymaps.capetown.gov.za/agsext/rest/services/Theme_Based/ODP_SPLIT_5/FeatureServer/6 | Open API | Polygons | **Live layer now holds only the 2026 ward set (118 wards).** Metadata text still mentions older years. | City terms | Yes (8 Dec 2026, query) | Population estimates may be on the 2021 wards. Store both vintages and cross-walk. |
| Stats SA Small Area / ward population estimates | Stats SA | https://www.statssa.gov.za/wp-content/uploads/2025/11/Ward-statistical-product-technical-note.pdf | Open file | CSV/PDF | Ward level, 2022 | Stats SA terms | From earlier research; Stats SA blocked automated access on 8 Dec 2026 | Check which ward vintage is used |
| NHTS 2020 microdata (time to nearest medical services) | Stats SA via DataFirst | https://www.datafirst.uct.ac.za/Dataportal/index.php/catalog/886 | Registered | Microdata | National, 2020 | DataFirst terms | (unverified) | Use to **validate** modelled times against reported times, at metro level |
| GHS 2024/2025 | Stats SA | https://www.gov.za/news/media-statements/statssa-releases-general-household-survey-2024-27-may-2025 | Open file / microdata | PDF, microdata | Annual, province/metro | Stats SA terms | Media statement verified (8 Dec 2026) | Context only |

---

## 6. Methods

### State of the art

1. **Nearest-facility travel time.** Time from each population cell to the nearest suitable facility by a given mode. Report the share of population beyond thresholds. Tools:
   - r5py / r5r (R5 engine): OSM plus GTFS. Takes a departure time window and reports the median, or another percentile, across the window. [50][51]
   - OpenTripPlanner 2.10 (LGPL) has travel time analysis. [52]
   - AccessMod 5.8 uses raster friction surfaces. [53]
2. **Floating catchment methods (2SFCA, E2SFCA and variants).** These add capacity: supply (staff, headcount) relative to the population that can reach it, with distance decay. E2SFCA (Luo and Qi 2009) adds weights by travel-time band. Results depend heavily on catchment size and decay choice. [48] (review seen in search, unverified)
3. **Raster cost-distance (Weiss 2020; AccessMod).** Good for rural and national scale. Weak for timetabled urban transit. [39][53]
4. **Calibration against reported behaviour.** Tanser et al. validated modelled catchments against which clinic people said they used: 91% matched. [38] This is the gold standard for credibility.

### Recommended MVP method

- **Origins:** WorldPop R2025A 100 m cells, aggregated to H3 resolution 9 (about 0.1 km²) or kept at 100 m. Raked to Stats SA ward population totals.
- **Destinations:** Western Cape DoH layer 0, Cape Town district, filtered to fixed primary care: Clinic, Community Day Centre, Community Health Centre, Satellite Clinic. Report Health Posts and Mobile Services separately because they keep limited hours. Join on `MHFL_UID`.
- **Lead indicator (walking):** walking time on the OSM network at 4.5 km/h, plus a slower 3.5 km/h sensitivity run for older people and people carrying children (both assumptions to document). Report the share of ward population more than **30** and more than **60** minutes' walk from the nearest primary care facility. Walking is the mode we can model well, and the NHTS shows it is the most common.
- **Opening hours:** two time windows. "Weekday daytime" is departure 08:00–09:00, all facilities. "After hours" is weekday departure 17:30, plus Saturday 10:00, only facilities open then according to `OPEN_DAYS` and `OPEN_TIME`. This uses data we already have. It is likely the most useful new insight.
- **Public transport, shown as a range across three scenarios:**
  - **A. Walk only.** This is the lower bound of access.
  - **B. Walk + scheduled public transport.** Only if MyCiTi, Golden Arrow and PRASA GTFS are obtained. Label which operators are included.
  - **C. Walk + scheduled public transport + synthetic taxi network.** Build a GTFS-like feed from the City Taxi Routes lines and rank locations from the fare survey. Use frequency-based trips (GTFS `frequencies.txt`) with stated assumed headways (for example 5, 10 and 20 minutes), road speeds, and boarding along the route. Run it as a sensitivity band, not a fact.
  - Publish "**between X% and Y%** of people in this ward are more than 60 minutes from an open clinic". Do not publish a single number.
- **Departure window:** 60-minute window, median and 80th percentile (R5 supports percentiles). [50]
- **Validation:**
  - Compare the metro-level share of reported "time to nearest medical services" in NHTS 2020 with modelled times. [44] (unverified variable)
  - Spot-check about 20 trips with field volunteers or partner data (GoMetro).
  - Compare our catchments with DOH Health Nodes. [1]
- **Defer 2SFCA** until there are aggregated headcounts or staffing per facility (DHIS2, restricted). Without capacity, 2SFCA adds false precision.

### Handling missing minibus taxi data

- Never show a public transport figure without saying which operators are included and that taxis carry about 73% of public transport commuter trips in Cape Town. [28]
- Scenario C uses only open City layers: route lines [14] and rank points [15]. Every assumption goes into `params jsonb`. Each claim records which scenario it comes from.
- Approach GoMetro and WhereIsMyTransport for frequency data under a research licence. Ask the provincial Mobility Department about aggregated Blue Dot speeds and frequencies. Ask the UCT Centre for Transport Studies about the 2017 survey data. [31][29][33][32]
- If even Scenario C is not credible, publish walking only. Label public transport as "not yet measurable" and say why. That is still an honest, useful product.

### Pitfalls

- **Edge effects:** model the whole metro plus a buffer, not one district. r5py's own docs warn about this. [50]
- **Facilities just outside the boundary** (for example in Stellenbosch or Drakenstein) serve edge wards. Include the province's neighbouring facilities.
- **Ward vintage:** the City layer now serves only the 2026 wards (118). [17] Population estimates may be on 2021 wards. Cross-walk at cell level.
- **Stale records:** some `DATE_MODIFIED` values are from 2013. Check opening hours against the facility directory pages for a sample.
- **Reachable ≠ served:** walking 25 minutes to a clinic that turns people away by 10:00 is not access. State that queues and quality are out of scope.
- **Safety while walking** (for example at night or through unsafe areas) is real but not measured. Say so in limitations.
- **Population in informal settlements** may be under-counted by gridded products. Document this as source bias.

### Uncertainty

Publish each ward result as a range across:
- walking speed (2 values)
- public transport scenario (A, B, C)
- percentile (median, 80th)
- population source (WorldPop vs Stats SA-raked)

Label confidence as low for public transport and medium for walking until validated.

---

## 7. Legal, ethical and safety risks

| Risk | Detail | Mitigation |
|---|---|---|
| Health data sensitivity (POPIA s26–s32) | Health information is special personal information. POPIA s26 prohibits processing unless s27 or s32 applies. [58] New health-information regulations under s32(6) were gazetted in early 2026 (reported 6 Mar 2026). They are aimed at insurers, medical schemes and education institutions. [59] | The MVP uses **no personal or patient data**: only facility locations, hours and gridded population. Any later DHIS2 headcounts must be facility-level aggregates above the `k` threshold. Follow the ASSAf POPIA Code for research. [60] |
| Licences | No named open licence on the provincial layer. City 2018 health layer says "all rights reserved". City portal terms give data "as is" with no named licence. [6][7] OSM is ODbL (share-alike). WorldPop is CC BY 4.0. | Get written reuse permission from WC Health (CGIS) and the City before the release gate. Keep the ODbL-derived network separate or share it under ODbL. Licence allowlist check in CI. |
| Sensitive facilities | Facility types such as forensic pathology, Thuthuzela-type sexual-assault care centres, reproductive health or termination-of-pregnancy sites, and shelters can put users at risk if highlighted. Layer 3 "Specialised Units" includes reproductive health centres. [1] | MVP covers only general primary care. Exclude layers 2–4. Do not publish service-level tags. `location_precision` setting for any sensitive class. Publish `sensitive_sites_clinics` to product 12 only as a suppression list. |
| Ranking communities | The DHB ranks districts 1–52. [11] Copying that at ward level would break our principle. | No league tables, no "worst wards". Show threshold maps and ward pages sorted by ward number. |
| Wrong inference / harm | Public transport results without taxis overstate isolation in poor areas. This could stigmatise areas or mislead investment. | Scenario ranges, a coverage label on every public transport figure, human review of all narrative text, blocklist for "quality of care", "health outcomes", "neglected" and similar unless separate evidence exists. |
| Inferring wrongdoing | Short opening hours or 24h-list conflicts could be framed as failure. | Present as "sources disagree" with both values. Offer the department a right of reply and correction route before publication. |
| Safety of field validation | Volunteers timing trips | Daytime only, in pairs, no photographs of patients, no data on individuals. |

---

## 8. Experts and reviewers to approach

Organisations and units only. No personal contact details.

- **Western Cape Department of Health and Wellness**: facility data owners (CGIS / Sinjani), health information or data-centre unit (unit name unverified), Metro District Health Services.
- **City of Cape Town**: City Health; Urban Mobility (Transport) for GTFS and taxi layers; GIS Spatial Data Management (licence).
- **UCT Centre for Transport Studies**: paratransit and accessibility research focus, verified. [61] Method reviewer for the taxi scenario.
- **UCT School of Public Health; Stellenbosch University Division of Health Systems and Public Health; UWC School of Public Health**: primary care access method and narrative review (unverified unit names).
- **Health Systems Trust**: District Health Barometer team; indicator definitions and context. [11]
- **University of Geneva GeoHealth group / AccessMod team**: accessibility method review. [53]
- **WorldPop (University of Southampton)**: population surface choices. [57]
- **MobilityData**: GTFS validation; adding Cape Town feeds to the Mobility Database. [22]
- **GoMetro** and **WhereIsMyTransport**: taxi network data (commercial; licence needed). [31][29]
- **Young Urbanists**: rail timetable digitising (unverified). [27]
- **CSIR (Smart Places / facility planning)**: South African facility provision guidelines (unverified; site did not respond).

---

## 9. Funding angles

| Funder | Programme / route | Fit | Link |
|---|---|---|---|
| Wellcome | Discovery Research schemes: open any time; administering organisations in African low- and middle-income countries are eligible | Research-led. Needs a university partner (for example UCT CfTS + School of Public Health) as lead. | https://wellcome.org/research-funding/schemes [64] |
| Gates Foundation, Grand Challenges | Calls listed on the grant opportunities page; none checked open on 8 Dec 2026 | Health systems data, LMIC partners. Gates already funds WorldPop (INV-045237). | https://gcgh.grandchallenges.org/ [65] |
| DG Murray Trust | "Apply for funding" route; positions itself as a strategic investor in public innovation | South African; civil society and public-innovation theme. Health access is not explicit. | https://dgmt.co.za/ [62] |
| Patrick J. McGovern Foundation | AI and data for public good; strengthening nonprofits through data | Data infrastructure for a nonprofit; no Africa or health mention on the home page | https://www.mcgovern.org/ [63] |
| data.org | Innovation challenges; Capacity Accelerator Network | Data-for-impact capacity; check open calls | https://data.org/ [67] |
| Open Society Foundations | Mostly by invitation; Africa region | Transparency and accountability angle | https://www.opensocietyfoundations.org/grants [66] |

---

## 10. Feasibility against the 5 gates

| Gate | Status | Reason |
|---|---|---|
| **Data** | **Risk** | Pass for facilities (daily official layer with hours and IDs), population and walking network. Fail for scheduled public transport: there is no open GTFS for MyCiTi, Golden Arrow or PRASA, so these feeds must be requested. Partial for taxis (route lines and ranks only). The licence for the facility layer is unconfirmed. |
| **Method** | **Risk → pass with changes** | Walking plus opening-hours analysis is standard and reproducible (r5py / OTP). Public transport needs scenario ranges and validation, and a domain reviewer must sign off the taxi assumptions. |
| **Value** | **Pass** | No open ward-level, hours-aware, mode-aware access measure exists for Cape Town. The DHB is district-only. Clear users: residents, councillors, planners, journalists. |
| **Safety** | **Pass with conditions** | No personal data. Conditions: exclude sensitive facility classes, no ward ranking, public transport always labelled with taxi coverage, human review of narrative. |
| **Sustainability** | **Risk** | Facility layer refreshes daily (low effort). GTFS will be manual, or a synthetic taxi feed will need upkeep. 2026 ward change shows boundaries move. Estimate 6–10 hours a month once built (my estimate). Pin the facility layer by service URL and alert on schema change. |

---

## 11. Recommended changes to the MVP and open questions

### Changes

1. **Swap the headline.** Lead with "share of people more than 30 and 60 minutes' **walk** from a primary care facility, by ward". Show public transport as a **range** (Scenarios A–C), never as a single "60 minutes" figure.
2. **Add opening hours.** Report daytime and after-hours (weekday 17:30, Saturday) access. The data is already in the provincial layer.
3. **Use the provincial Sinjani layer as the facility spine**, not the City's 2018 layer or OSM. Keep `MHFL_UID` and `DHIS_UID` as keys. Use OSM only to flag possible missing or closed facilities.
4. **Whole metro, not one district.** It is cheaper than it sounds (139 destinations) and avoids edge effects. Include neighbouring facilities just outside the metro.
5. **Show the source conflict** on 24-hour facilities (national 1 vs provincial 11) as a `source_conflict` item.
6. **Defer 2SFCA and capacity** until aggregated headcount or staffing data is agreed with the province.
7. **Ward vintage:** use the 2026 wards (118) for display. Cross-walk population from the vintage Stats SA used, and state both.
8. **Data requests before build:** written reuse permission (WC Health CGIS; City GIS); GTFS for MyCiTi (City), Golden Arrow and PRASA; taxi frequencies (GoMetro / provincial Mobility / UCT CfTS).

### Open questions

- Will WC Health confirm an open licence (ideally CC BY) for the DOH Facilities layers?
- Will the City release MyCiTi GTFS publicly, given it already supplies Google Maps?
- Does Golden Arrow have a GTFS file (for Google Maps or internal use) it will share?
- Can GoMetro or WhereIsMyTransport share route frequencies under a non-commercial research licence, and with what attribution?
- Do the provincial `OPEN_TIME` values reflect current practice? Some records were last changed in 2013. Which clinics run extended hours not in the data?
- Which population surface best captures informal settlements in Cape Town: WorldPop R2025A, Stats SA ward estimates, or City estimates?
- Should private GPs and pharmacies be a separate "private access" layer later? They matter for the about 25% with medical aid [41], but are out of scope for the public-clinic question.
- Is the NHTS 2020 "time to nearest medical services" variable usable at metro level for validation?

---

## 12. Sources

All checked 8 Dec 2026 unless marked. "(unverified)" means seen only in search results, or the page blocked access.

1. Western Cape DOH_Facilities MapServer layers: https://gis.westerncape.gov.za/server2/rest/services/SpatialDataWarehouse/DOH_Facilities/MapServer/layers
2. Western Cape DOH_Facilities layer 0 (Clinics and Community Centres) and live queries: https://gis.westerncape.gov.za/server2/rest/services/SpatialDataWarehouse/DOH_Facilities/MapServer/0
3. Western Cape health facility directory: https://www.westerncape.gov.za/health-wellness/facility
4. City of Cape Town Health Care Facilities item info: https://citymaps.capetown.gov.za/agsext/rest/services/Theme_Based/ODP_SPLIT_2/MapServer/13/iteminfo?f=pjson
5. City of Cape Town Health MapServer layers: https://citymaps.capetown.gov.za/agsext/rest/services/Theme_Based/Health/MapServer/layers
6. City of Cape Town open data terms of use: https://www.capetown.gov.za/General/Terms-of-use-open-data
7. Western Cape Government terms of use: https://www.westerncape.gov.za/terms-of-use
8. NDoH, Clinics and CHCs opened 24 hours (Jul 2026): https://www.health.gov.za/wp-content/uploads/2026/07/CLINICS-AND-PHCs-OPENED-24-HOURS.pdf
9. MFL user guide (from earlier research, not reopened): https://knowledgehub.health.gov.za/system/files/elibdownloads/2023-04/MFL%2520User%2520guide%2520v%25201.2.4_20122021.pdf
10. MFL portal (HTTP 502 on 8 Dec 2026): https://mfl.csir.co.za
11. District Health Barometer 2024/25 launch presentation: https://knowledgehub.health.gov.za/system/files/2026-04/DHB_2024-25_Launch%20Presentation.pdf
12. DHB interactive dashboard (no readable content returned): https://dhb.hst.org.za/
13. PMG question NW3028 on Ideal Clinic (unverified): https://pmg.org.za/committee-question/38773/
14. City of Cape Town Taxi Routes layer: https://citymaps.capetown.gov.za/agsext/rest/services/Theme_Based/ODP_SPLIT_6/FeatureServer/11
15. City of Cape Town minibus taxi fares surveyed 2023–2025: https://services6.arcgis.com/nyYfO9SxHU2ChQd9/arcgis/rest/services/Minibus_taxi_fares_surveyed_between_2023_2025_Rev2_06112026/FeatureServer
16. City of Cape Town MyCiTi bus stops item: https://www.arcgis.com/sharing/rest/content/items/19684ea3f08b4c95ab4fe7099ed75e81?f=json
17. City of Cape Town Wards layer: https://citymaps.capetown.gov.za/agsext/rest/services/Theme_Based/ODP_SPLIT_5/FeatureServer/6
18. City of Cape Town open data hub (search API used): https://odp-cctegis.opendata.arcgis.com/
19. MyCiTi timetable downloads: https://www.myciti.org.za/en/timetables/timetable-downloads
20. MyCiTi stakeholder guide (unverified): https://www.myciti.org.za/docs/categories/3894/Stakeholder%20guide.pdf
21. Mobility Database feed catalogue CSV: https://files.mobilitydatabase.org/feeds_v2.csv
22. Mobility Database about: https://mobilitydatabase.org/about
23. WCG media release on PRASA timetables (11 Jun 2026): https://www.westerncape.gov.za/article/minister-sileku-welcomes-updated-prasa-western-cape-train-timetables
24. PRASA train schedules: https://www.prasa.com/train-schedules/
25. WCG bus information page (unverified): https://westerncape.gov.za/tpw/information-bus-services
26. Golden Arrow Bus Services: https://www.gabs.co.za/
27. Reddit mirror, rail timetables on Google Maps (unverified, community post): https://lr.us.psf.lt/r/capetown/comments/1it3f4p/train_schedules_now_on_google_maps
28. City of Cape Town, updated integrated transport plan for comment (19 Sep 2024): https://www.capetown.gov.za/Media-and-news/City%20issues%20updated%20integrated%20transport%20plan%20for%20public%20comment
29. ITWeb, Cape Town public transport network mapped (unverified): https://www.itweb.co.za/article/cts-entire-public-transport-network-fully-mapped/JOlx4zMkgdmM56km
30. Capetowner, taxi mapping (unverified): https://www.capetowner.co.za/?p=20925
31. MIT Atlas of Popular Transport, Cape Town: https://atlasofpopulartransport.mit.edu/cape-town
32. Du Preez (2018), UCT thesis on minibus-taxi data: https://open.uct.ac.za/handle/11427/29885
33. WCG, Blue Dot pilot ending (unverified): https://westerncape.gov.za/tpw/node/271
34. University of Pretoria, Blue Dot systems paper (unverified): https://repository.up.ac.za/handle/2263/92508
35. EngrXiv preprint on informal transit data specifications (unverified): https://engrxiv.org/preprint/download/2251/4430/3365
36. CSIR minibus taxi data paper (from earlier research): https://researchspace.csir.co.za/bitstreams/daf8155c-1e70-40ff-9c4a-fe405a8c2ce1/download
37. McLaren, Ardington, Leibbrandt (2014), Distance decay and persistent health care disparities in South Africa: https://pmc.ncbi.nlm.nih.gov/articles/PMC4236491/
38. Tanser, Gijsbertsen, Herbst (2006), Modelling PHC accessibility in rural South Africa: https://ideas.repec.org/a/eee/socmed/v63y2006i3p691-705.html
39. Weiss et al. (2020), Global maps of travel time to healthcare facilities: https://research.google/pubs/global-maps-of-travel-time-to-healthcare-facilities/
40. Lancet Commission surgical indicators (page blocked; unverified): https://pmc.ncbi.nlm.nih.gov/articles/PMC6720142/
41. gov.za, Stats SA releases GHS 2024: https://www.gov.za/news/media-statements/statssa-releases-general-household-survey-2024-27-may-2025
42. Stats SA GHS 2024 presentation (blocked; unverified): https://www.statssa.gov.za/publications/P0318/GHS%202024%20Presentation%20v2.pdf
43. SAnews, NHTS 2020 walking most common mode: https://www.sanews.gov.za/index.php/node/50909
44. DataFirst NHTS 2020 catalogue (unverified): https://www.datafirst.uct.ac.za/Dataportal/index.php/catalog/886
45. City of Cape Town Census 2022 dashboard (unverified): https://www.capetown.gov.za/Documents/2022_census_dashboard.aspx
46. SAMJ 2024, after-hours child access, Western Cape (blocked; unverified): https://doaj.org/article/5d6be817e8aa425fb90d54cb6836bfea
47. HIV testing access in a Cape Metro community (unverified): https://pmc.ncbi.nlm.nih.gov/articles/PMC5753777
48. McGrail, 2SFCA improvements review (unverified): https://pmc.ncbi.nlm.nih.gov/articles/PMC3520708/
49. (reserved, not used)
50. r5py travel-time matrices documentation: https://r5py.readthedocs.io/v1.0.0/user-guide/user-manual/travel-time-matrices.html
51. r5r vignette (unverified): https://cran.r-project.org/web/packages/r5r/vignettes/r5r.html
52. OpenTripPlanner documentation: https://docs.opentripplanner.org/en/latest/
53. AccessMod: https://www.accessmod.org/
54. healthsites.io: https://healthsites.io/
55. afrimapr, merging health facility lists (from earlier research): https://afrimapr.github.io/afrimapr.website/blog/2020/merging-health-facility-lists-part1
56. WHO spatial database of public health facilities in sub-Saharan Africa (unverified): https://www.who.int/publications/m/item/who-cds-gmp-2019-01
57. WorldPop R2025A constrained population (DOI 10.5258/SOTON/WP00839): https://hub.worldpop.org/doi/10.5258/SOTON/WP00839
58. Information Regulator, POPIA Part B special personal information: https://inforegulator.org.za/knowledge-base/category/popia/chapter-3-conditions-for-lawful-processing/part-b-processing-of-special-personal-information/
59. Acts Online, POPIA health information regulations gazetted (6 Mar 2026): https://acts.co.za/news/blog/2026/03/popia-health-information-regulations-2025
60. ASSAf POPIA (from earlier research): https://www.assaf.org.za/popia/
61. UCT Centre for Transport Studies: https://ebe.uct.ac.za/cfts/
62. DG Murray Trust: https://dgmt.co.za/
63. Patrick J. McGovern Foundation: https://www.mcgovern.org/
64. Wellcome funding schemes: https://wellcome.org/research-funding/schemes
65. Gates Foundation Grand Challenges: https://gcgh.grandchallenges.org/
66. Open Society Foundations grants: https://www.opensocietyfoundations.org/grants
67. data.org: https://data.org/
68. HST District Health Barometer 2023/24 page (HTTP 403; unverified): https://www.hst.org.za/publications/Pages/District-Health-Barometer-202324.aspx
69. Stats SA ward statistical product technical note (from earlier research): https://www.statssa.gov.za/wp-content/uploads/2025/11/Ward-statistical-product-technical-note.pdf
70. WCG, Primary health care package norms and standards (unverified): https://westerncape.gov.za/general-publication/primary-health-care-package-sa-set-norms-and-standards
