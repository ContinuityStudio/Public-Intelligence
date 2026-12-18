# 08 Economic opportunity: research report

Question: **"Can people reach the jobs they need?"**
First board version: jobs reachable in 60 minutes by public transport, per hexagon, City of Cape Town.
Research date: 8 December 2026. All "verified" dates below are 8 Dec 2026 unless stated.
Numbers in square brackets, such as [3], point to section 12.

Note on method: the Stats SA website (statssa.gov.za) blocked automated access during this research (HTTP 403 / bot wall). Where a Stats SA figure comes only from a search-result excerpt of a Stats SA page, or from a secondary report of it, it is marked "(unverified)". The web-search budget ran out near the end of research. The GTFS status of Golden Arrow and Metrorail, and the current status of WhereIsMyTransport, could therefore not be re-checked. They are marked as such.

---

## 1. Summary

- **Verdict: go with changes.** The jobs side is much stronger than the plan assumes. The transport side is much weaker.
- **Best jobs data:** the **Spatial Tax Panel (STP)** from SEAD-SA (National Treasury, HSRC, SARS, UNU-WIDER). It holds near-universe counts of formal jobs by place of work, from tax years 2013/14 to 2024/25 (v6.0). For metros it is published on Uber H3 resolution-7 hexagons (edge about 1.2 km) [7][8][9]. It should replace the plan's "business registry + geocode" pipeline. There is no usable open CIPC bulk data anyway.
- **Biggest gap: no open, complete public transport timetable (GTFS) for Cape Town.** The Mobility Database has no Cape Town feed. Its only South African entries are Stellenbosch and Algoa Bus (checked 8 Dec 2026) [19]. The Digital Transport for Africa GitLab has no Cape Town project [21]. The City's open data portal publishes MyCiTi routes and stops, 1,466 minibus taxi route lines and 1,089 surveyed taxi fares, but no timetables [22][23][24].
- **Biggest value:** a public, checkable, hexagon-level map of how many formal jobs people can reach, and at what fare. The data now exists inside government and research. No public tool shows it for Cape Town in plain language with sources and uncertainty. Gauteng already has this kind of study [9], and Cape Town studies are in theses and working papers [12][13].
- **Biggest risk:** the map could make places where many people work informally look like "places with no jobs". The same goes for places that minibus taxis serve but no timetable covers. That would be both misleading and stigmatising. About a third of employed South Africans work informally (unverified) [4], and taxis carry about 80% of workers who use public transport (unverified) [15].
- **Unemployment overlay:** Census 2022 labour-market results were never released [9]. QLFS goes down only to metro level. The overlay therefore needs the City's 2024 Household Survey (8,318 households, 163 suburbs) [25], or Census 2011 with a clear vintage label.
- **Recommended MVP change:** publish formal jobs (STP) plus a road-network or distance-based gravity accessibility layer first. Add public transport accessibility only once GTFS for MyCiTi, Golden Arrow and Metrorail is obtained from the operators or the City. Show minibus taxi access as a separate, clearly labelled modelled scenario.
- **Fare burden is a strong second indicator.** The City's open taxi-fare survey plus Household Survey transport spending make "cost to reach jobs" measurable [24][25]. Nationally, 66.6% of the poorest-quintile households spent more than 20% of per-capita income on public transport in 2013 [17].

## 2. The problem in South Africa

**Unemployment is extreme.**
- QLFS Q3 2026 (released 10 Nov 2026): official unemployment 33.7%, 8.6 million unemployed and 16.8 million employed. Youth (15–34) unemployment is 47.3%. The broad measure LU3 (unemployment plus the potential labour force) is 44.0% [1].
- Western Cape: official rate 19.4% in Q3 2026, with about 2.88 million employed [2].
- City of Cape Town: broad unemployment 24.3% in Q2 2026, the lowest of the eight metros, per the City [3]. The City's open data CSV, built from QLFS, shows about 1.78 million employed in Cape Town in Q4 2024, with broad unemployment of 25.6% [26].

**Jobs are concentrated in cities, and within cities in a few places.**
- The eight metros hold more than half of national employment and GDP. According to the National Planning Commission, more than 90% of jobs created in 2015–2019 were in the metros [10].
- The Cities Economic Outlook 2026 says Cape Town performed better than most metros over the last decade, partly because of its larger share of public-service jobs [8].

**Apartheid geography still separates people from jobs.**
- The Cities Economic Outlook 2026 (chapter 7, Gauteng) used STP jobs and a gravity measure. It found accessibility in Sandton of over 120,000 jobs against about 3,500 in Soweto. It also found that new housing projects "frequently fall short of resolving mismatch" [8].
- The same chapter cites metro one-way commutes of 50 minutes or more. It says commutes consume "nearly a third of household income on average and more than half for many low-income households", against a 10% policy target [8]. That figure comes from cited secondary studies; the primary sources were not checked.
- Cape Town-specific evidence:
  - Van der Merwe (Stellenbosch PhD, 2024) used tax data and TomTom speeds. She found that job access is uneven across space and income groups, and that congestion cuts access more for low-income areas. Longer commutes shorten employment spells for lower-income workers [12].
  - UCT theses find the mismatch falls mainly on south-east (Cape Flats) public-transport-dependent workers [13].
  - One UCT dissertation argues that mismatch cannot be shown to *cause* unemployment [14]. This matters for how we word claims.

**Commuting is slow and expensive.**
- NHTS 2020 (fieldwork 27 Jan – 20 Mar 2020) [16]:
  - Taxis carried 80.2% of workers who used public transport, up from 67.6% in 2013.
  - Average morning travel time to work: train 107 minutes, bus 84 minutes, taxi 63 minutes. Car drivers took 44 minutes.
  - These figures are from Stats SA pages that could only be read via search excerpts (unverified) [15].
- NHTS 2013 (released 1 Dec 2015): 66.6% of lowest-quintile households spent more than 20% of monthly per-capita income on public transport, against 2.9% in the highest quintile [17].
- In the City's 2023–2025 survey of taxi fares between ranks, the average fare is R21.08 per trip. Fares range from R4 to R200 (computed from the open layer, 1,089 origin–destination pairs) [24].
- Transport cost and work: Shah and Sturzenegger (2022), cited in DPRU WP 202403, found that a 10% rise in average transport cost was associated with a 2% fall in wage employment and a 3.2% rise in own-account work [11].

**Informal work is large and mostly invisible in job-location data.**
- Stats SA reported 5.7 million people in informal employment out of 17.1 million employed in Q4 2025 (unverified: Stats SA page not opened; figure from search excerpt) [4].
- Definitions changed recently: Q3 2026 informal-sector employment fell by 98,000 [1]. The SARB notes that a QLFS revision added about 920,000 agricultural workers to informal-sector counts [5] (unverified, from search excerpt). Comparisons across this break are unsafe.
- DPRU (2024) puts South Africa's informality at 18% of adults. That is low for its income level, and is part of why unemployment is so high [11].
- In Cape Town:
  - The City provides about 5,500 informal trading bays, according to officials quoted in the DPRU paper. The open layer has 6,227 bay polygons [11][27].
  - Officials estimate about 8,000 traders operate outside designated bays, mostly in townships.
  - Some traders travel 2–4 hours to reach trading locations [11].
- The STP excludes informal workers, firms without employees, and employees earning below R2,000 a year [7][8].

## 3. Who needs it

| User group | Real use case |
|---|---|
| **Residents and work-seekers** | See which areas their home can reach within an hour, and at what taxi or bus fare. Use the result to back a request for a route, a fare subsidy or a housing location. (Not a job-matching tool.) |
| **Community organisations and housing advocates** (e.g. Development Action Group, Isandla Institute [36][37]) | Evidence for well-located affordable housing submissions. Response to Spatial Development Framework and Integrated Development Plan comments. Comparison of proposed housing sites by job access. |
| **Journalists** | Check claims such as "this new housing project is close to jobs". Report on fare increases using the City's own fare data. |
| **Ward councillors and subcouncils** | Ward-level fact sheets: formal jobs nearby, access by mode, fare burden. Each comes with sources and confidence. |
| **City of Cape Town (Urban Mobility, Spatial Planning, Economic Development)** | Independent view of how the integrated public transport network serves low-access areas. Monitoring of Spatial Transformation Areas and Urban Development Zones (both published as open layers [22]). |
| **Western Cape Mobility Department** [38] | Minibus taxi planning and the provincial role in public transport. |
| **Researchers** (UCT, Stellenbosch, UWC, HSRC, Wits) | A reproducible open pipeline and baseline to cite, extend and challenge. |
| **Youth-employment intermediaries** (e.g. Harambee / SA Youth [39]) | Understand where young work-seekers face the highest cost and time barriers to reach opportunities. Design transport stipends. |
| **Product 11 and Product 18** (internal) | `job_access_index` and labour demand by occupation and region. |

## 4. Existing work

**South Africa**

| Project | What it does well | Gap for our question |
|---|---|---|
| **SEAD-SA Spatial Tax Panel and portal** (spatialtaxdata.org.za; NT, HSRC, SARS, UNU-WIDER) [6][7][8][31] | Near-universe formal jobs by workplace, by H3 hexagon for metros, annual, by sector and wage band | Shows where jobs *are*, not who can *reach* them. No transport layer. Formal only. |
| **Cities Economic Outlook 2026** (NT/SEAD-SA) [8] | Gravity-based job accessibility by ward for the Gauteng metros (Ndlovu, ch. 7) | Gauteng only. Straight-line distance, not travel time. Report, not an interactive tool. |
| **SA-TIED / UNU-WIDER Working Paper 225** (van der Merwe & de Jong, 2023) and **van der Merwe PhD (2024)** [12][43] | Cape Town job accessibility from tax data and TomTom car speeds, by income group and industry | Car-based. Paper, not a public tool. Results not open as a dataset (unverified: SA-TIED site blocked automated access). |
| **UCT Centre for Transport Studies theses** (minibus taxi GPS, accessibility) [13][18] | Taxi route GPS traces (more than 800 active routes in 2017) and GIS accessibility | Theses. Data not openly released (unverified). |
| **City of Cape Town Open Data Portal** [22] | Taxi routes, taxi fares, MyCiTi routes and stops, trading bays, Household Survey 2024, industrial surveys | No GTFS timetables. No accessibility product. |
| **WhereIsMyTransport** [20] | Mapped 657 Cape Town taxi routes and 1,482 stops (2017 report) | Commercial. Current status and licence not checked (unverified). |
| **Sustainable Livelihoods Foundation township censuses** [29] | Small-area censuses of micro-enterprises (incl. Delft, Philippi) | Business census results not released (personal data). Dated (2010–2015). |
| **OpenUp** [40] | Civic-tech partner experience (e.g. Municipal Money) | Not on this topic. |

**International**

| Project | What it does well | Lesson |
|---|---|---|
| **IPEA Access to Opportunities Project (Brazil)** [33] | Open, high-resolution (hexagon) job and service accessibility by mode for Brazil's largest cities. Open code: `r5r`, `accessibility` R packages [30][32] | Closest model. Hexagons, cumulative measures, open code, by income group. |
| **Conveyal R5 / r5py** [34][35] | Fast multimodal routing for accessibility; handles departure-time variation | Recommended engine. |
| **Access Across America (University of Minnesota Accessibility Observatory)** [42] | Long-running jobs-reachable rankings using LEHD workplace data | Uses time-weighted cumulative opportunities. Ranking of cities is *not* appropriate for us. (Page returned 403; description from prior knowledge, unverified.) |
| **Digital Transport for Africa (WRI, AFD and partners)** [21][41] | Open GTFS for African paratransit (Nairobi, Addis Ababa, Stellenbosch and others) | Model for creating a Cape Town taxi GTFS. Possible funder via its Innovation Challenge. |

**The gap.** Nobody publishes an open, regularly updated, plain-language Cape Town map that combines formal jobs (STP), all public transport modes including taxis, fares and unemployment context. Nobody shows uncertainty and the informal-work blind spot on the map itself.

**Potential partners:** SEAD-SA (HSRC + NT Cities Support Programme) [7][31]; City of Cape Town Urban Mobility and Open Data team [22]; UCT Centre for Transport Studies (unverified site); DataFirst [44]; DT4A [41]; OpenUp [40].

## 5. Data sources

| Source | Publisher | URL | Access type | Format | Coverage and update frequency | Licence | Verified? (date) | Quality notes |
|---|---|---|---|---|---|---|---|---|
| **Spatial Tax Panel (STP)** | SEAD-SA: National Treasury, HSRC, SARS, UNU-WIDER | https://spatialtaxdata.org.za/ | Open portal; an API at `api.spatialtaxdata.org.za/user-api/` suggests user accounts (unverified) | Portal downloads (format unverified) | All municipalities; H3 res-7 hexagons for 8 metros; tax years 2013/14–2024/25 (v6.0); annual, about 12-month lag | Described as "open access"; exact licence **not found** (unverified) | Yes, via NT Cities Economic Outlook 2026 and GTAC 2024 slides (8 Dec 2026). Portal is JavaScript-only; terms not read. | Formal PAYE jobs only (>R2,000/yr). Place of work from postal code, spread probabilistically over hexagons. Head-office effect adjusted since v5.1. Hexes with fewer than 10 jobs are suppressed. Excludes informal workers, sole proprietors and firms with no employees. FCDO funding ran July 2023 – March 2026, so continuity is a risk. |
| **QLFS** (P0211) | Stats SA; microdata via DataFirst | https://www.statssa.gov.za/?cat=31 | Open tables / registered microdata | PDF, XLSX, microdata | National, province, metro; quarterly | Stats SA copyright, reuse with attribution (unverified) | Headline Q3 2026 via SAnews (8 Dec 2026); Stats SA site blocked | Metro is the smallest unit; no ward or suburb. Informal definitions revised. |
| **Cape Town QLFS series** | City of Cape Town (from QLFS) | https://www.arcgis.com/sharing/rest/content/items/47137a3f8449437c9331ac94cfa5a391/data | Open file | CSV | 2014Q1–2024Q4; irregular | CCT open data terms | Yes (8 Dec 2026) | Derived; lags QLFS by about a year. |
| **QES** (P0277) | Stats SA | https://www.statssa.gov.za/publications/P0277/P0277March2026.pdf | Open file | PDF/XLSX | National formal non-agricultural; quarterly | As above | Search result only (unverified) | Enterprise survey; no small-area detail. Context only. |
| **NHTS 2020** | Stats SA / Dept of Transport; DataFirst | https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/886 | Public access microdata | Microdata (Stata/SPSS/CSV) | National; lowest level district; fieldwork Jan–Mar 2020; rounds 2003, 2013, 2020 | DataFirst public access terms | DataFirst page yes (8 Dec 2026); report PDF blocked | Has a public transport expenditure and a net household income variable (per search excerpt, unverified). Pre-COVID. City of Cape Town is a metro district, so city-level figures are possible. |
| **CCT 2024 Household Survey** | City of Cape Town, Policy and Strategy | https://services6.arcgis.com/nyYfO9SxHU2ChQd9/arcgis/rest/services/2024_Household_Survey/FeatureServer | Open API | ArcGIS REST / CSV | 8,318 households, 163 suburbs; 2024; first round | CCT open data terms | Yes (8 Dec 2026) | Fields include `suburb`, `hhincome` (bands), `exp_transport` (rand), `income_wages`, `homebusiness`, `hhwgt`. Household-level records: check small suburb counts before publishing. |
| **Minibus taxi routes** | City of Cape Town | https://esapqa.capetown.gov.za/agsext/rest/services/Theme_Based/ODP_SPLIT_6/FeatureServer/11 | Open API | Polylines | 1,466 routes; fields origin and destination only; "served live" | CCT open data terms | Yes (8 Dec 2026) | No frequencies, stops or times. Needs modelling to become GTFS. |
| **Minibus taxi fares 2023–2025** | City of Cape Town | https://services6.arcgis.com/nyYfO9SxHU2ChQd9/arcgis/rest/services/Minibus_taxi_fares_surveyed_between_2023_2025_Rev2_06112026/FeatureServer | Open API | Points with OD coordinates | 1,089 rank-to-rank pairs; surveyed 2023–2025; metadata updated Nov 2026 | CCT open data terms | Yes (8 Dec 2026) | Average R21.08, range R4–R200. Rank-to-rank only. |
| **MyCiTi routes and stops** | City of Cape Town | https://www.arcgis.com/home/item.html?id=911738d1ff344f5aa3c3a18edccd4273 | Open API | Lines / points | Current network, no timetable | CCT open data terms | Yes (8 Dec 2026) | A Western Cape GIS layer cites "GTFS data (2018)" as its source [46], so a feed existed but no current public download was found. |
| **MyCiTi / Golden Arrow / Metrorail GTFS** | City (TCT), Golden Arrow Bus Services, PRASA | none found | Request | GTFS | — | — | Not found in Mobility Database or DT4A (8 Dec 2026); operator sites not re-checked (unverified) | **Critical gap.** Ask the City and operators. |
| **Railway lines and stations** | City of Cape Town | https://www.arcgis.com/home/item.html?id=e35733985e48458cbc8836dc640b4ee9 | Open API | Lines / points | Network only | CCT open data terms | Yes (8 Dec 2026) | No service levels. |
| **Mobility Database catalogue** | MobilityData | https://files.mobilitydatabase.org/feeds_v2.csv | Open file | CSV | Global; daily | Catalogue open | Yes (8 Dec 2026) | ZA entries: Stellenbosch paratransit (mdb-1965, DT4A) and Algoa Bus (mdb-3133). |
| **DT4A GTFS repository** | Digital Transport for Africa | https://gitlab.com/digitaltransport/data/africa | Open | GTFS | About 24 African cities | Per feed | Yes (8 Dec 2026) | No Cape Town project. Stellenbosch shows the method works locally. |
| **Informal trading bays** | City of Cape Town (Economic Development) | https://esapqa.capetown.gov.za/agsext/rest/services/Theme_Based/ODP_SPLIT_2/FeatureServer/12 | Open API | Polygons | 6,227 bays; rental status; live | CCT open data terms | Yes (8 Dec 2026) | Only permitted bays. Most township home-based trade is missing. Plus bay occupancy XLSX 2013–2021. |
| **Cape Town Industrial Survey 2016** | City of Cape Town | https://services6.arcgis.com/nyYfO9SxHU2ChQd9/arcgis/rest/services/Cape_Town_Industrial_Survey_2016/FeatureServer | Open API | Points (erf) | 10,160 records; 2016 (also 2014 CSV) | CCT open data terms | Yes (8 Dec 2026) | No employee counts. Contains `Business_name` and `Contact_Details`, so drop those at ingestion (POPIA). Useful for validation only. |
| **OpenStreetMap** | OSM contributors; Geofabrik extract | https://download.geofabrik.de/africa/south-africa.html | Open file | PBF | National; daily | ODbL 1.0 | Yes (8 Dec 2026) | Road network for routing; land use and shops as context. Informal businesses under-mapped. |
| **WorldPop 100 m population** | WorldPop (Southampton) | https://hub.worldpop.org/doi/10.5258/SOTON/WP00246 | Open file | GeoTIFF | National; annual products | CC BY 4.0 (per earlier research) | Page reachable (8 Dec 2026) | Origin weights for "people who can reach X jobs". Calibrate to Stats SA small-area estimates. |
| **Census 2022 / 2011** | Stats SA | via DataFirst | Open / registered | Tables | Ward (2011) | Stats SA | Per CEO 2026 footnote: Census 2022 labour-market data not released [8] | Census 2011 employment by ward is old; label vintage. |
| **Township Micro-enterprise Survey 2010–2013** | Sustainable Livelihoods Foundation via DataFirst | https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/596 | Registered | Microdata | Selected townships incl. Cape Town sites | DataFirst terms | Yes (8 Dec 2026) | Business census itself not released. Old. Calibration only. |
| **Adzuna job adverts API** | Adzuna | https://developer.adzuna.com/ | Registered (free key) | JSON | National; live | API terms | Reachable (8 Dec 2026) | Vacancies, not jobs; skewed to formal, white-collar and online. Product 18, not MVP. |
| **CIPC company register** | CIPC | https://www.cipc.co.za/ | Restricted | — | — | — | Per earlier research | No open bulk data. Registered address is not the workplace. **Drop from MVP.** |
| **Quantec EasyData (STP mirror, commercial)** | Quantec | https://www.quantec.co.za/ | Paid | — | — | Commercial | Reachable (8 Dec 2026) | Mentioned by SEAD-SA as a dissemination channel [31]. Not needed if the portal licence is fine. |

## 6. Methods

**State of the art**
- **Cumulative opportunities.** Count the jobs reachable within T minutes. Simple and explainable, but sensitive to the chosen threshold (a 59 vs 61 minute "cliff"). Used by IPEA and Access Across America [33][42].
- **Gravity / negative-exponential decay.** Weight jobs by travel time. Smoother, but the decay parameter needs local calibration. The Cities Economic Outlook used β = 0.81 on straight-line km, following Sebetlela (2022) [8].
- **Competition-adjusted measures** (Shen-type, two-step floating catchment). Divide reachable jobs by the working-age people who compete for them. Better for "mismatch" claims, but harder to explain.
- **Time-of-day variation.** Compute accessibility for every minute in a departure window, e.g. 06:00–08:00, and report the median and percentiles. R5 / r5r / r5py do this natively [30][34][35].
- **Cost-constrained accessibility.** Count the jobs reachable within a time limit *and* a fare budget. r5r supports fare structures [30].
- Reference review: Geurs and van Wee (2004) [45].

**Recommended MVP method**
1. **Destinations:** STP formal FTE jobs per H3 res-7 hexagon, latest tax year. Hexes with fewer than 10 jobs are suppressed; set them to 0, as the CEO authors advise, and flag them [8].
2. **Origins:** H3 res-8 hexagons (about 0.7 km²) with population from WorldPop. Show results only where population exceeds a minimum.
3. **Routing:** r5py (Python, matches the repo stack) with the OSM network and every GTFS feed obtained. Departure window 06:00–08:00 on a typical weekday; walking speed 4.5 km/h (adjustable).
4. **Measures, in publication order:**
   - (a) jobs reachable within 30 / 45 / 60 / 90 minutes, step function, median over the window;
   - (b) the same with a gravity decay, as a robustness check;
   - (c) jobs reachable within 60 minutes and a R50 return-fare budget, once fares are modelled.
   Present the 60-minute figure as one point on a curve, not as a verdict.
5. **Phasing to match data reality:**
   - Phase A (now): STP jobs map plus a road-network and walking accessibility layer, plus a gravity layer on network distance, comparable to the Gauteng chapter.
   - Phase B: add the GTFS for MyCiTi, Golden Arrow and Metrorail once obtained.
   - Phase C: add a modelled minibus taxi scenario.
6. **Context overlays (not combined into one index):** broad unemployment from QLFS (metro); suburb indicators from the 2024 Household Survey (income band, share with wage income, transport spending), with survey error; Census 2011 ward employment, labelled as 2011.

**Minibus taxis**
- Taxis are the main public transport for workers [15]. Leaving them out understates access in exactly the areas the product is about.
- Build a **synthetic, frequency-based GTFS** from the City's 1,466 taxi route lines [23], with rank locations from the fare layer [24]. Assume headways and speeds by time of day from a literature range, and treat stops as "hail anywhere along the route" by sampling stops every 300–500 m.
- Publish the "with taxi (modelled)" and "scheduled services only" results side by side. Never blend them silently.
- Use the DT4A Stellenbosch feed as a format and method reference [19][21]. Seek UCT taxi GPS data, or a DT4A-style mapping partnership, to calibrate.
- Fares: use the surveyed rank-to-rank fares; mark interpolated fares as estimates.

**Informal jobs**
- Do **not** create a per-hexagon "informal jobs" estimate in the MVP. There is no defensible small-area source.
- Instead:
  - (1) show, on every map and number, that the count is **formal jobs only**, with the national informal share as context [4];
  - (2) show the informal-trading-bay layer and OSM shops as "known informal and small business locations (incomplete)";
  - (3) in the methods, cite the argument that informal jobs roughly follow population and formal demand (Turok and Visagie 2025, cited in [8]), and run a sensitivity scenario that adds a population-proportional allocation. Label it as an assumption, not data.
- Talk to WIEGO and the SLF before any further step [47].

**Pitfalls**
- **Timetables are not service.** Metrorail reliability in Cape Town has been poor in recent years (unverified for 2026; not checked). Use a "scheduled" vs "reliability-adjusted" flag if evidence is available.
- **STP spatial noise:** postal codes are smeared over hexagons. Do not interpret single res-7 hexes; aggregate to suburb or ward for narrative claims.
- **Head-office and multi-site firms:** partly adjusted since v5.1 [8].
- **Mixed vintages:** jobs 2024/25, population 2025, routes 2026, survey 2024, census 2011. Label each.
- **Modifiable areal unit problem:** results change with hexagon size. Publish the resolution and test res 7 vs res 8.
- **Jobs ≠ suitable jobs.** Skills and wage matching matter. STP wage bands allow a "low-wage jobs reachable" variant, which is closer to the needs of most work-seekers.
- **Causation:** evidence that mismatch *causes* unemployment is contested [14]. Keep claims at the "observation" and "association" levels.

**Uncertainty**
- Report ranges, not points:
  - across the departure window (10th–90th percentile);
  - across decay or threshold choices;
  - across taxi assumptions (low and high headway);
  - with STP suppression shown as a "less than 10 jobs" class.
- Household Survey suburb estimates need weighted confidence intervals. Suppress suburbs with small samples.

## 7. Legal, ethical and safety risks

| Risk | Detail | Mitigation |
|---|---|---|
| **POPIA** | The core data are aggregates (STP, QLFS) and contain no personal information. The Industrial Survey has business names and contact details, which are personal information for sole proprietors. The Household Survey has household-level records with suburb. | Drop name and contact columns at ingestion (registry `columns_used`). Publish Household Survey results only as weighted suburb aggregates above a minimum sample. Never try to reverse STP suppression (similar in spirit to Statistics Act s17). |
| **Licences** | STP licence not confirmed. CCT open data terms provide data "as is", name no licence and allow terms to change without notice [28]. OSM is ODbL (share-alike on derived databases). | Get written STP reuse terms from SEAD-SA before release. Ask the City to confirm reuse and redistribution (and ideally adopt an explicit licence). Keep OSM-derived tables separable and ODbL-licensed. |
| **Political sensitivity** | Transport (taxi industry, PRASA, MyCiTi expansion) and housing location are contested. Taxi route data may touch route-ownership disputes and associated violence. | Do not publish route-level taxi "performance". Treat the taxi layer as a modelled access scenario. Avoid naming associations. Take no position on contracts. |
| **Stigma and ranking communities** | "Low job access" maps can be read as "nothing here" or "bad area". | No league tables (per governance). Label as formal jobs reachable. Show informal activity context. Narrative blocklist on single-cause wording, as in the existing plan. |
| **Inferring individual status** | An area-level measure cannot say why a person is unemployed. | Keep the board boundary. Add a UI note on every hexagon popup. |
| **Misuse by property or other commercial actors** | Access maps may be used to price land. | Acceptable public-interest data, but note it in the risk register. |
| **Safety** | Showing taxi ranks and routes is already public. Personal safety on routes is outside the product's scope. | No crowd-sourced real-time reporting in the MVP. |

## 8. Experts and reviewers to approach

- **SEAD-SA / HSRC (Inclusive Economic Development) and National Treasury Cities Support Programme:** STP method, licence and suppression [7][31]. HSRC home: [48].
- **UNU-WIDER SA-TIED programme:** tax-data accessibility research on Cape Town [43].
- **Stellenbosch University, Department of Economics:** author of the Cape Town accessibility PhD [12].
- **University of the Free State, Department of Economics and Finance:** author of the Gauteng spatial mismatch chapter [8].
- **Wits Southern Centre for Inequality Studies:** STP co-lead author of CEO 2026 [8] (website not reachable during research).
- **UCT Centre for Transport Studies:** minibus taxi data and accessibility theses [13][18] (website not reachable during research).
- **UCT DPRU and SALDRU:** informal economy and labour market [11][49].
- **DataFirst (UCT):** microdata access and harmonised geographies [44].
- **Gauteng City-Region Observatory:** QoL-based mismatch work, for comparison [50].
- **South African Cities Network:** cross-metro framing [51].
- **WIEGO:** informal work and how to represent it [47].
- **Sustainable Livelihoods Foundation:** township enterprise census method (website not reachable during research) [29].
- **Digital Transport for Africa (WRI):** paratransit GTFS method [41].
- **City of Cape Town Urban Mobility Directorate and Western Cape Mobility Department:** GTFS feeds, data custodianship [22][38].

## 9. Funding angles

| Funder / programme | Fit | Link |
|---|---|---|
| **Digital Transport for Africa Innovation Challenge** | Paratransit open data and mapping. The page lists 4 × US$30,000 awards; current round not confirmed (unverified). | https://www.wri.org/initiatives/digital-transport-africa [41] |
| **Volvo Research and Educational Foundations (VREF)**: Mobility and Access in African Cities (MAC); Informal and Shared Mobility (ISM) | Research and education on access in African cities and informal mobility | https://vref.se/ [52] |
| **UK FCDO** (funded SEAD-SA, July 2023 – March 2026) | Continuation or extension of spatial economic data use; partner with SEAD-SA rather than apply directly | [31] |
| **DG Murray Trust** | South African foundation focused on enabling people to fulfil their potential, with a youth focus (specific programme fit unverified) | https://dgmt.co.za/ [53] |
| **Ford Foundation / Open Society Foundations** | Inequality, civic data and accountability (SA programme fit unverified) | https://www.fordfoundation.org/ [54], https://www.opensocietyfoundations.org/ [55] |
| **Mastercard Foundation** | Youth employment in Africa (fit to a data tool unverified) | https://www.mastercardfdn.org/ [56] |
| **Raith Foundation** | South African social justice funder (fit unverified) | https://www.raith.org.za/ [57] |

## 10. Feasibility against the 5 gates

| Gate | Status | Reason |
|---|---|---|
| **Data** | **Risk** | Jobs: STP is strong, annual and hexagon-level (pass once its licence is confirmed). Transport: no open GTFS for any Cape Town operator; taxis only as route lines plus fares. Unemployment: no small-area 2022 data, but the 2024 Household Survey helps. Passes for Phase A; Phase B needs the feeds. |
| **Method** | **Risk** | The methods are mature and open-source (R5, r5r, r5py). Risk sits in the synthetic taxi GTFS assumptions and the gravity decay calibration. Needs review by a transport academic and SEAD-SA. |
| **Value** | **Pass** | No public Cape Town tool exists. Clear users (housing advocates, journalists, councillors). Matches documented policy concern [8][12]. |
| **Safety** | **Pass with mitigations** | Aggregate data. Main harm is stigma or misreading; mitigated by labelling, no ranking and the narrative blocklist. Industrial Survey PII must be dropped. |
| **Sustainability** | **Risk** | STP is annual but its donor funding period ended March 2026 [31]; future releases are not guaranteed (unverified). A synthetic taxi GTFS needs upkeep. CCT layers are "served live" and can change schema. Estimate: about 8–12 hours/month after build, plus about 3 days a year for the STP refresh (estimate). |

## 11. Recommended changes to the MVP and open questions

**Changes to the plan (docs/plans/products/08-economic-opportunity.md)**
1. **Replace "business registry + geocode → est. jobs per H3"** with **STP jobs per H3 res-7** as the primary source. Keep the OSM and Industrial Survey only for validation. Drop CIPC from the MVP.
2. **Split the MVP into phases:**
   - A: STP jobs map plus walking and road-network gravity accessibility. Shippable now.
   - B: public transport (scheduled) once the GTFS is obtained.
   - C: minibus taxi modelled scenario plus fare-constrained access.
3. **Replace "unemployment by ward"** (no current source) with the QLFS metro context plus 2024 Household Survey suburb indicators, and Census 2011 ward data labelled by vintage.
4. **Add "fare burden" as an early indicator.** It uses open City fare data and Household Survey `exp_transport` against income band.
5. **Rename the headline** from "jobs reachable" to "**formal jobs reachable**", and put the informal-work note on the map itself.
6. **Use H3 res 7 for jobs** (to match STP) and **res 8 for origins**. State the resolutions in the methods.
7. **Add a "low-wage formal jobs reachable" variant** using STP wage bands.
8. **Move job adverts** (Adzuna, ISCO coding) to Product 18. They are not needed for the 08 MVP.

**Open questions**
- What exactly are the STP licence and attribution terms, and is a bulk or API download allowed? (Ask SEAD-SA.)
- Will the City share GTFS for MyCiTi (a 2018 feed existed [46]) and any Golden Arrow or Metrorail feeds it holds for its trip planner? Under what terms?
- Does UCT, the City or WhereIsMyTransport hold taxi frequency or GPS data that could calibrate headways? Can it be shared in aggregate?
- Is Metrorail service in Cape Town now reliable enough for a timetable to be meaningful? (Not checked.)
- What minimum Household Survey sample per suburb is safe to publish? Does the City publish design effects?
- Should the competition-adjusted measure be in v1, or wait for review?
- Will SEAD-SA continue annual releases after the FCDO funding period ended in March 2026?

## 12. Sources

1. SAnews, "Unemployment marginally increases in third quarter" (QLFS Q3 2026), https://www.sanews.gov.za/south-africa/unemployment-marginally-increases-third-quarter
2. Western Cape Government, "Western Cape records yet another decrease in unemployment rate" (10 Nov 2026), https://www.westerncape.gov.za/department-premier/article/western-cape-records-yet-another-decrease-unemployment-rate
3. City of Cape Town, "Cape Town drives 50% of all new jobs growth across metros over last five years" (18 Aug 2026), https://web1.capetown.gov.za/web1/newsandnotices/Home/Release/Cape-Town-drives-50-of-all-new-jobs-growth-across-metros-over-last-five-years
4. Stats SA, "How informality shapes South Africa's employment landscape" (page blocked; search excerpt only), https://www.statssa.gov.za/?p=19240
5. SARB Quarterly Bulletin, labour (search excerpt only), https://www.resbank.co.za/en/home/publications/publication-detail-pages/quarterly-bulletins/Stories/labour
6. National Treasury, SEAD-SA page (archive), https://archive.treasury.gov.za/research/NT-SDF/SEAD-SA/Default.aspx
7. A. Nell, "Spatial Tax Panel Overview", GTAC, 5 Sep 2024, https://www.gtac.gov.za/wp-content/uploads/2024/09/Spatial-Tax-Panel-by-Andrew-Nell-from-SEAD-SA.pdf
8. National Treasury / SEAD-SA, Cities Economic Outlook 2026, https://archive.treasury.gov.za/comm_media/press/2026/2026033101%20Cities%20Economic%20Outlook%20Report%202026.pdf
9. Spatial Tax Portal, https://spatialtaxdata.org.za/
10. Director-General D. Mogajane, launch of City Spatialised Economic Data Reports (14 May 2021), https://www.gov.za/news/speeches/director-general-dondo-mogajane-launch-city-spatialised-economic-data-reports-14-may
11. Asmal, Bhorat, Lochmann, Martin, Shah, "Supply-Side Economics of a Good Type", DPRU WP 202403 (June 2024), https://commerce.uct.ac.za/sites/default/files/media/documents/commerce_uct_ac_za/1093/dpru-wp202403_0.pdf
12. J.M. van der Merwe, "The impact of transport accessibility and spatial equity on employment outcomes", PhD, Stellenbosch University (2024), https://scholar.sun.ac.za/handle/10019.1/130181
13. UCT OpenUCT theses on Cape Town spatial mismatch: https://open.uct.ac.za/bitstreams/4d07a9cc-c575-4171-8dea-59b60b51954b/download ; https://open.uct.ac.za/server/api/core/bitstreams/6a58e42b-1705-4273-bee0-ee05abf67015/content ; https://open.uct.ac.za/server/api/core/bitstreams/ada3a634-c2f4-4e9f-8d3d-5cccb57b855e/content ; https://open.uct.ac.za/bitstreams/51da8fca-b63d-4b2f-a039-4104a7db42a0/download (abstracts via search excerpts)
14. UCT dissertation arguing mismatch not shown to cause unemployment (search excerpt), https://open.uct.ac.za/bitstreams/0512f5db-cc9a-496c-a3f1-d5a9906785d5/download
15. Stats SA, NHTS 2020 release (page blocked; figures from search excerpts), https://www.statssa.gov.za/?p=14063 ; report https://www.statssa.gov.za/publications/P0320/P03202020.pdf ; SAnews summary (4 Mar 2021), https://www.sanews.gov.za/index.php/node/50909
16. DataFirst, National Household Travel Survey 2020 catalogue, https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/886
17. gov.za, "Statistics South Africa releases report on Measuring household expenditure on public transport" (1 Dec 2015), https://www.gov.za/news/media-statements/statistics-south-africa-releases-report-measuring-household-expenditure
18. UCT thesis on minibus taxi GPS data collection in Cape Town (2018), https://open.uct.ac.za/handle/11427/29885
19. MobilityData, Mobility Database feeds catalogue, https://files.mobilitydatabase.org/feeds_v2.csv
20. Quartz, "The chaos of South Africa's taxi system is being tackled with open data" (2017), https://qz.com/africa/907692/the-chaos-of-south-africas-taxi-system-is-being-tackled-with-open-data
21. Digital Transport for Africa GitLab (Africa data), https://gitlab.com/digitaltransport/data/africa
22. City of Cape Town Open Data Portal, https://odp-cctegis.opendata.arcgis.com/
23. CCT Taxi Routes layer, https://esapqa.capetown.gov.za/agsext/rest/services/Theme_Based/ODP_SPLIT_6/FeatureServer/11
24. CCT Minibus Taxi Fares Surveyed 2023–2025, https://services6.arcgis.com/nyYfO9SxHU2ChQd9/arcgis/rest/services/Minibus_taxi_fares_surveyed_between_2023_2025_Rev2_06112026/FeatureServer
25. CCT 2024 Household Survey, https://services6.arcgis.com/nyYfO9SxHU2ChQd9/arcgis/rest/services/2024_Household_Survey/FeatureServer
26. CCT "Cape Town Employ vs Broad Unemployment" CSV, https://www.arcgis.com/sharing/rest/content/items/47137a3f8449437c9331ac94cfa5a391/data
27. CCT Informal Trading Bay (Rental Status), https://esapqa.capetown.gov.za/agsext/rest/services/Theme_Based/ODP_SPLIT_2/FeatureServer/12
28. City of Cape Town, Open data terms of use, https://www.capetown.gov.za/General/Terms-of-use-open-data
29. DataFirst, Township Micro-enterprise Survey 2010–2013 (Sustainable Livelihoods Foundation), https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/596
30. IPEA, r5r (GitHub), https://github.com/ipeaGIT/r5r
31. J. Visagie, "Spatial Tax Portal" presentation (14 Sep 2023), https://www.ukesa.info/files/KeNZsE89cHIUqagwFrTtQlGokvWDSL1d/Presentation-on-the-Spatial-Economic-Activity-Data-South-Africa-SEAD-SA-platform.pdf ; HSRC launch release, https://hsrc.ac.za/press-releases/ceo/launch-of-spatial-economic-activity-data-south-africa-sead-sa/
32. IPEA, accessibility R package (GitHub), https://github.com/ipeaGIT/accessibility
33. IPEA Access to Opportunities Project, https://www.ipea.gov.br/acessooportunidades/en/
34. Conveyal R5 (GitHub), https://github.com/conveyal/r5
35. r5py (GitHub), https://github.com/r5py/r5py
36. Development Action Group, https://www.dag.org.za/
37. Isandla Institute, https://www.isandla.org.za/
38. Western Cape Government, Mobility Department, https://www.westerncape.gov.za/mobility
39. Harambee Youth Employment Accelerator, https://www.harambee.co.za/
40. OpenUp, https://www.openup.org.za/
41. WRI, Digital Transport for Africa, https://www.wri.org/initiatives/digital-transport-africa
42. University of Minnesota Accessibility Observatory, Access Across America (403 during research), https://access.umn.edu/research/america/
43. SA-TIED / UNU-WIDER, "Job accessibility and spatial equity" and WP 225 (403 during research; description from search excerpt), https://sa-tied.wider.unu.edu/article/job-accessibility-and-spatial-equity ; https://sa-tied.wider.unu.edu/sites/default/files/WP%20225.pdf
44. DataFirst, https://www.datafirst.uct.ac.za/
45. Geurs and van Wee (2004), "Accessibility evaluation of land-use and transport strategies", Journal of Transport Geography, https://doi.org/10.1016/j.jtrangeo.2003.10.005
46. Western Cape Government GIS, MyCiTi Bus Routes layer (source: GTFS 2018), https://gis.westerncape.gov.za/server2/rest/services/SpatialDataWarehouse/Transportation/MapServer/9
47. WIEGO, https://www.wiego.org/
48. HSRC, https://www.hsrc.ac.za/
49. SALDRU, https://www.saldru.uct.ac.za/
50. Gauteng City-Region Observatory, https://www.gcro.ac.za/
51. South African Cities Network, https://www.sacities.net/
52. Volvo Research and Educational Foundations, https://vref.se/
53. DG Murray Trust, https://dgmt.co.za/
54. Ford Foundation, https://www.fordfoundation.org/
55. Open Society Foundations, https://www.opensocietyfoundations.org/
56. Mastercard Foundation, https://www.mastercardfdn.org/
57. Raith Foundation, https://www.raith.org.za/
58. Geofabrik South Africa extract, https://download.geofabrik.de/africa/south-africa.html
59. WorldPop South Africa 100 m, https://hub.worldpop.org/doi/10.5258/SOTON/WP00246
60. Adzuna developer API, https://developer.adzuna.com/
61. CIPC, https://www.cipc.co.za/
62. Quantec, https://www.quantec.co.za/
63. CCT Cape Town Industrial Survey 2016, https://services6.arcgis.com/nyYfO9SxHU2ChQd9/arcgis/rest/services/Cape_Town_Industrial_Survey_2016/FeatureServer
64. CCT MyCiTi Bus Routes item, https://www.arcgis.com/home/item.html?id=911738d1ff344f5aa3c3a18edccd4273
65. CCT Railway Stations item, https://www.arcgis.com/home/item.html?id=e35733985e48458cbc8836dc640b4ee9
66. Stats SA QES Q1 2026 (P0277, search result only), https://www.statssa.gov.za/publications/P0277/P0277March2026.pdf
67. Stats SA Work and labour force category, https://www.statssa.gov.za/?cat=31
68. ODbL 1.0, https://www.opendatacommons.org/licenses/odbl/
69. Information Regulator (POPIA), https://inforegulator.org.za/popia/
