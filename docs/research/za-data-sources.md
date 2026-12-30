# South Africa — Data Source Research

Research date: 28 Nov 2026. Jurisdiction: South Africa. Proposed first metro: City of Cape Town (see §0).

Status key:
- **Open API** — machine access, no approval.
- **Open file** — public download (CSV/XLSX/SHP/PDF), no API.
- **Registered** — free account or token required.
- **Restricted** — application, PAIA request, licence or paid access.
- **Unverified** — access route not confirmed by an official page during research. Verify before building a connector.

## 0. First metro recommendation: City of Cape Town

Reasons found in research:
- Only metro with a well-used ArcGIS Hub open data portal and a public ArcGIS REST `Open_Data_Service` FeatureServer.
- Service requests (C3 notifications) available as open data — direct input to Infrastructure (05).
- MyCiTi was the first South African system published as GTFS.
- City publishes budgets and tender data on the portal.

Johannesburg's GIS data is mostly request-based from data custodians. Tshwane and eThekwini have portals but eThekwini datasets are reported as often outdated.

## 1. Cross-cutting reference data

| Source | Publisher | Access | Format | Cadence | Use | Notes |
|---|---|---|---|---|---|---|
| Ward and municipal boundaries | Municipal Demarcation Board (MDB) data portal | Open file | SHP | Per demarcation cycle (2016, 2021 wards; next before 2026 LGE) | Geography dimension | 4,468 wards in 2021 set. Exact download URL not confirmed; check MDB portal. Store every vintage. |
| Census 2022 | Stats SA | Open file + SuperWEB2 (`superweb.statssa.gov.za/webapi`) | CSV, tables | Once | Population, households, services, income bands | Community Profiles at ward/main place/sub-place **not released** per DataFirst. Ward-level **Small Area Population Estimates 2022** (IPF/raking) released. Small cells suppressed under Statistics Act s17. |
| Census 2022 harmonised geographies | DataFirst (UCT) | Registered | CSV/SHP | Once | Crosswalk Census geography ↔ wards | Use for `geo_crosswalk`. |
| Population grid 100m | WorldPop (Southampton) | Open file | GeoTIFF | Annual products | Population per H3 cell, travel-time origins | 2020 constrained + UN-adjusted (`zaf_ppp_2020_UNadj_constrained.tif`); R2025A release adds age/sex 2015–2030. CC BY 4.0. Calibrate to Stats SA ward estimates. |
| OpenStreetMap | Geofabrik extract `africa/south-africa` | Open file | PBF | Daily | Roads, shops, clinics, industrial land use | ODbL — share-alike on derived databases. `robots.txt` does not allow automatic PBF downloads (30 Dec 2026): a person downloads the file, or we ask Geofabrik first. |
| Quality of Life Survey (Gauteng) | GCRO via DataFirst | Mixed: Round 3 and 6 CC BY; Round 5 registered; Round 7 (2023-24) restricted | Microdata | ~2-yearly | Gauteng-only reported experience | Useful later if Gauteng metro added. |

## 2. Civic spending (04)

| Source | Publisher | Access | Format | Cadence | Notes |
|---|---|---|---|---|---|
| Municipal Money API | National Treasury + OpenUp (`municipaldata.treasury.gov.za`) | Open API | JSON/CSV, OLAP cubes | Quarterly (Local Government Database snapshots) | FY 2008/09 – 2025/26; 8 metros, 44 districts, 205+ locals. Some datasets have `v2` replacements from 2019/20 (mSCOA change) — do not mix v1 and v2. Source code MIT on GitHub (OpenUpSA/municipal-data). |
| vulekamali | National Treasury + Imali Yethu | Open API (CKAN at `data.vulekamali.gov.za/api/3`) + OpenSpending fiscal API | CSV, XLSX, PDF | Per budget cycle | National and provincial budgets, in-year spending, infrastructure projects, adjusted estimates. |
| eTenders OCDS | National Treasury OCPO (`ocds-api.etenders.gov.za`, Swagger at `/swagger/index.html`) | Open API | OCDS JSON release packages | Twice daily per portal | Not a complete record of all procurement (publisher's own note). Keep `ocid` as key. |
| City of Cape Town tenders and budgets | CCT Open Data Portal | Open file | CSV | Annual / ongoing | Municipal procurement often not in eTenders. |
| AGSA MFMA and PFMA reports | Auditor-General SA (`agsa.co.za`) | Open file | PDF (+ annexures) | Annual (2024-25 MFMA tabled 24 Jun 2026) | Audit outcome per municipality in annexures. No confirmed structured download → AI extraction (touchpoint A). |
| National Treasury "State of local government finance" | National Treasury | Open file | PDF | Annual | Financial ratios per municipality. |
| CIPC company register | CIPC | Restricted | — | — | No free bulk data or public API confirmed. Beneficial ownership register **not public** (law enforcement only). Shareholder registers reachable only via Companies Act s26 requests per company. Plan supplier resolution without CIPC bulk. |

## 3. Infrastructure (05)

| Source | Publisher | Access | Format | Cadence | Notes |
|---|---|---|---|---|---|
| Service requests (water, electricity, sewer) | CCT Open Data Portal / ArcGIS REST | Open API | GeoJSON/CSV | Ongoing | **Verified 6 Dec 2026.** Layer `service_requests_2023_01_02_spatial` (services6.arcgis.com/nyYfO9SxHU2ChQd9): ~3.34M points, Jan 2023 to early Dec 2026. Fields: `Sub_Council, Ward, Suburb, Suburb_Clean, C3_Complaint_Type, Work_Center, Notification, Longitude, Latitude, Created_On_Date, Changed_on, Completed_Date, Notification_type`. A tabular twin (`schema_jan2023_iso`) also holds records without coordinates. The previous layer was deprecated in Oct 2026, so pin by item ID and alert on schema change. |
| Load-shedding schedules and status | EskomSePush API (`eskomsepush.gumroad.com/l/api`) | Registered (paid tiers; free ~50 calls/day per third-party listing) | JSON | Real time | Area IDs changed at API v3. Alternative: Eskom + CCT published schedules. |
| Blue Drop / Green Drop / No Drop reports | Dept. of Water and Sanitation (DWS) | Open file | PDF | Irregular (2023 full reports released 5 Dec 2023) | 958 water supply systems, 144 water services authorities. AI extraction per system. |
| Municipal asset and infrastructure layers | CCT Open Data Portal | Open API | ArcGIS REST | Varies | Water mains, substations, roads. |
| Census 2022 household access questions | Stats SA | Open file | CSV | Once | Reported access to water, sanitation, electricity. |
| Capital spend | Municipal Money API capital cubes | Open API | JSON | Quarterly | Feeds `capital_spend_by_unit`. |

## 4. Housing (06)

| Source | Publisher | Access | Notes |
|---|---|---|---|
| Deeds transfers | Office of the Chief Registrar of Deeds (DeedsWeb) | Restricted (paid subscription, per-record) | No official bulk export found. Bulk transfer data since 2002 sold by Lexis WinDeed, Lightstone, AfriGIS. Contains owner names and ID numbers → POPIA. |
| General valuation roll | City of Cape Town | Open file | Municipal valuation per property; legally public. |
| Building plan approvals | CCT Open Data Portal | Open file | Development activity. |
| Zoning | CCT Open Data Portal (Development Management Scheme layers) | Open API | |
| Rental listings | Property24, Private Property | Restricted (terms of use) | Scraping likely breaches terms. Prefer partnership or skip in MVP. |
| Census 2022 tenure, dwelling type | Stats SA | Open file | |

## 5. Healthcare (07)

| Source | Publisher | Access | Notes |
|---|---|---|---|
| Master Facility List (MFL) | NDoH (portal hosted by CSIR, `mfl.csir.co.za`) | Registered / request | Not an open download. Research inventory marks SA as having an Excel list with coordinates. |
| Western Cape health facilities | Western Cape Government / CCT portal | Open file (verify) | Provincial lists often easier. |
| OSM health facilities | OSM | Open | Resolve against MFL. Reference: afrimapr merging workflow. |
| Clinics and PHCs open 24 hours | NDoH (PDF, Jul 2026) | Open file | Opening hours input. |
| DHIS2 / District Health Information | NDoH | Restricted | Facility headcounts; aggregated access only. |

## 6. Economic opportunity (08) and Curriculum (18)

| Source | Publisher | Access | Notes |
|---|---|---|---|
| Quarterly Labour Force Survey (QLFS) | Stats SA; microdata via DataFirst | Open file (tables) / Registered (microdata) | Province + metro level only; not ward. |
| Job adverts | Adzuna API (`api.adzuna.com/v1/api/jobs/za/search/{page}`) | Registered (free App ID + key) | Official API; aggregates multiple boards. Preferred over scraping PNet/Careers24. |
| Organising Framework for Occupations (OFO) 2021 | DHET (annexure to 2024 Occupations in High Demand gazette) | Open file (gazette) | Official occupation codes; use as ISCO-compatible occupation dimension. A third-party CSV of 1,511 occupations exists — verify against gazette. |
| NQF qualifications | SAQA registry (`regqs.saqa.org.za`, `allqs.saqa.org.za`) | Open (per record) | No bulk export seen. |
| University handbooks | Each university | Open file | PDF/HTML. Start with one institution (e.g. UCT, Stellenbosch, UWC, CPUT for Cape Town). |
| ESCO skills taxonomy | European Commission | Open API | Anchor for competency URIs. |
| Business locations | OSM, CCT business licences (verify) | Open | Job density proxy. |

## 7. Education (09)

| Source | Publisher | Access | Notes |
|---|---|---|---|
| Master List of Schools | DBE EMIS; mirrored by DataFirst | Open file (CC BY, DOI) | Quarterly, 2012→. GIS coordinates included. **Eastern Cape lat/long fields swapped** in DBE source. 2023 series only Q2 and Q3. |
| SNAP / school realities | DBE | Open file | Enrolment, educators. |
| School infrastructure (NEIMS) | DBE | Open file (PDF reports) | Toilets, water, electricity. |
| Matric results by school | DBE | Open file (PDF) | Use only with socioeconomic quintile context. |

## 8. Food access (10)

| Source | Publisher | Access | Notes |
|---|---|---|---|
| Household Affordability Index | PMBEJD (`pmbejd.org.za`, mirrored on za.boell.org) | Open file (PDF) | Monthly since 2019; 44-item basket; Jul 2026 basket R5,530.52. Cities include Cape Town, Joburg, Durban, Pietermaritzburg, Springbok, Mthatha. Ask PMBEJD for spreadsheet / permission. |
| CPI average prices | Stats SA (`CPI_Average Prices_All urban`, `_Provinces` XLSX under CPI time series) | Open file | 191 retail items, rand prices, monthly since 2017. |
| CPI P0141 | Stats SA | Open file | Index for deflating money values. |
| Retailers | OSM + CCT business data | Open | Informal traders largely missing. |

## 9. ClearSkies (12)

| Source | Publisher | Access | Notes |
|---|---|---|---|
| SAAQIS | DFFE + SA Weather Service | Unverified for API; data request for bulk | Only station-owner-uploaded data. Station data republished by WAQI (`aqicn.org` token API) — secondary. |
| City of Cape Town air quality network | CCT | Verify on portal | City runs its own monitors. |
| OpenAQ | OpenAQ (`api.openaq.org/v3`) | Registered (API key) | SA coverage not confirmed in research; check `countries_id` for ZA. |
| NAEIS / SAAELIP emissions inventory + AEL register | DFFE | Restricted / unstable | Public summary report downloadable; portal reported unavailable 2024–2026 with manual processes. Bulk data via PAIA request. |
| Sentinel-5P NO₂ | Copernicus | Open API | Modelled column density, not ground exposure. |
| ERA5 reanalysis | Copernicus Climate Data Store | Registered | Wind and weather for source-receptor analysis. |
| Blue Drop / Green Drop | DWS | Open file (PDF) | Water quality, wastewater risk. Shared with 05. |

## 10. Legal constraints (POPIA, Statistics Act, licences)

- **POPIA s15** — further processing compatible where information comes from a public record or was deliberately made public by the data subject. Not a blanket exemption.
- **POPIA s27(1)(d)** — special personal information may be processed for research in the public interest under conditions.
- **POPIA s37** — Information Regulator can grant exemptions by Gazette notice.
- **ASSAF POPIA Code of Conduct for Research** — gazetted under s61(2); align project policy to it.
- **Statistics Act s17** — Stats SA suppresses small counts; do not try to reconstruct suppressed cells.
- **OSM ODbL** — share-alike on derived databases.
- **Deeds data** — contains names and ID numbers. Never ingest into domain marts; aggregate at ingestion boundary.
- **Job boards** — use Adzuna API terms; do not scrape boards whose terms forbid it.
- **PAIA** — route for NAEIS bulk data, MFL, DHIS2 aggregates.

## 11. Gaps found

| Gap | Effect | Mitigation |
|---|---|---|
| Minibus taxi routes not in any open GTFS | PT travel times overstate inaccessibility in most areas | Label coverage; explore WhereIsMyTransport commercial data or research GPS datasets |
| Census 2022 Community Profiles at ward level not released | Ward-level indicators limited | Use Small Area Population Estimates + Census 2011 profiles with vintage label + WorldPop |
| No CIPC bulk / BO register | Supplier ownership analysis blocked | Limit 04 to buyer–supplier patterns; no ownership claims |
| No official bulk deeds data | Housing price index needs paid data | Use valuation roll in MVP; budget for licence later |
| NAEIS portal unavailable | Emission inventory gap | PAIA request; use permit lists and OSM industrial land use |
| AGSA data only in PDFs | Extraction needed | Touchpoint A with quote verification |

## Sources

- [Municipal Money API docs](https://municipaldata.treasury.gov.za/docs) · [Municipal Money home](https://municipaldata.treasury.gov.za/) · [OpenUpSA/municipal-data](https://gh.r-mj.com/OpenUpSA/municipal-data)
- [Open Contracting — South Africa National Treasury publication](https://data.open-contracting.org/en/publication/143) · [vulekamali OCDS summary](https://vulekamali.gov.za/datasets/procurement-portals-and-resources/open-contracting-data-summary)
- [vulekamali datasets](https://vulekamali.gov.za/datasets) · [vulekamali FAQ](https://vulekamali.gov.za/faq) · [vulekamali GitHub](https://www.github.com/vulekamali)
- [SAAQIS — CCAC](https://www.ccacoalition.org/resources/south-african-air-quality-information-system-saaqis) · [GHDx SAAQIS](https://ghdx.healthdata.org/node/133004) · [Open Data SA air quality](https://opendataza.gitbook.io/toolkit/open-data-resources/air-quality-data-resources) · [WAQI API](https://aqicn.org/data-platform/api/A560095/)
- [Stats SA ward statistical product note](https://www.statssa.gov.za/wp-content/uploads/2025/11/Ward-statistical-product-technical-note.pdf) · [DataFirst Census 2022](https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/1131) · [DataFirst harmonised geographies](https://www.datafirst.uct.ac.za/node/641448) · [Stats SA update on Census phase 2](https://statssa.gov.za/?p=17568)
- [OSGeo Africa thread on MDB data portal](https://lists.osgeo.org/pipermail/africa/2021-August/004247.html) · [MDB ward handover 2021](https://www.iol.co.za/news/politics/mdb-hands-over-final-ward-boundaries-to-iec-ahead-of-2021-elections-ef21b9eb-8bac-4504-90f1-ddd9d60c2fdd)
- [MFL user guide](https://knowledgehub.health.gov.za/system/files/elibdownloads/2023-04/MFL%2520User%2520guide%2520v%25201.2.4_20122021.pdf) · [afrimapr merging facility lists](https://afrimapr.github.io/afrimapr.website/blog/2020/merging-health-facility-lists-part1) · [NDoH 24-hour clinics](https://www.health.gov.za/wp-content/uploads/2026/07/CLINICS-AND-PHCs-OPENED-24-HOURS.pdf)
- [DataFirst Master List of Schools](https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/985)
- [CSIR minibus taxi data paper](https://researchspace.csir.co.za/bitstreams/daf8155c-1e70-40ff-9c4a-fe405a8c2ce1/download) · [WhereIsMyTransport data (Bizcommunity)](https://www.bizcommunity.com/Article/196/709/168626.html) · [za_transit](https://github.com/mohag/za_transit)
- [PMBEJD Household Affordability Index](https://za.boell.org/en/household-affordability-index) · [July 2026 HAI (IOL)](https://iol.co.za/business-report/economy/2026-07-29-food-prices-surge-as-household-affordability-index-rises-in-july/)
- [DWS Blue/Green/No Drop 2023 release](https://www.dws.gov.za/Communications/PressReleases/2023/MS%20-%20Release%20of%20Blue%20Green%20and%20No%20Drop%20Reports.pdf)
- [load-shedding PyPI](https://pypi.org/project/load-shedding/0.15.0/) · [eskomsepush-mcp](https://glama.ai/mcp/servers/zukhanyendiki9-code/eskomsepush-mcp/schema)
- [SAAELIP launch](https://www.gov.za/news/media-statements/environmental-affairs-launches-south-african-atmospheric-emission-licensing) · [Cullinans AEL manual process notice](https://cullinans.co.za/?p=433) · [Draft SAAELIP data management policy](https://lib.uct.ac.za/government-publications/articles/2021-07-05-draft-south-african-atmospheric-emission-license-and-inventory-portal-data-management-policy-2021)
- [CCT Open Data Portal](https://www.capetown.gov.za/City-Connect/All-City-online-services/open-data-portal) · [CCT ArcGIS Open_Data_Service layers](https://citymaps.capetown.gov.za/agsext/rest/services/Theme_Based/Open_Data_Service/MapServer/layers) · [capetown-opendata Go package](https://pkg.go.dev/github.com/richardwooding/capetown-opendata)
- [Information Regulator exemptions (Ch.4)](https://inforegulator.org.za/knowledge-base/category/popia/chapter-4-exemption-from-conditions-for-processing-of-personal-information/) · [ASSAF POPIA](https://www.assaf.org.za/popia/) · [USAf POPIA guideline](https://www.wits.ac.za/media/wits-university/about-wits/documents/USAf%20POPIA%20Guideline.pdf)
- [OFO 2024 gazette](https://www.gov.za/sites/default/files/gcis_document/202404/50510gen2414.pdf) · [SAQA registry](https://regqs.saqa.org.za/showQualification.php?id=79808)
- [AGSA MFMA 2024-25 tabling](https://www.sanews.gov.za/node/82413) · [MFMA 2024-25 report](https://groundup.org.za/media/uploads/documents/MFMA-2024-25.pdf)
- [DataFirst GCRO QoL](https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/594)
- [Adzuna developer](https://developer.adzuna.com/) · [Adzuna search docs](https://developer.adzuna.com/docs/search)
- [DeedsWeb FAQ](https://deedsweb.deeds.gov.za/deedsweb/faqs.jsp) · [WinDeed transfer data](https://www.windeed.co.za/?p=482)
- [Open Ownership — South Africa](https://openownership.org/en/map/country/republic-of-south-africa) · [CDH on BO register](https://www.cliffedekkerhofmeyr.com/news/publications/2023/Practice/Corporate/corporate-and-commercial-alert-5-july-2023-cipc-implements-a-beneficial-ownership-register-to-boost-transparency-and-curb-money-laundering)
- [WorldPop South Africa 100m](https://hub.worldpop.org/doi/10.5258/SOTON/WP00246) · [WorldPop ZAF constrained 2020](https://worldpop-public-data.soton.ac.uk/GIS/Population/Global_2000_2020_Constrained/2020/maxar_v1/ZAF)
- [Stats SA CPI average prices article](https://statssa.gov.za/?p=13010) · [P0141 Sept 2026 tables](https://www.statssa.gov.za/publications/P0141/P0141September2026_Tables.pdf)
- [UP external geoportals](https://www.up.ac.za/geography-geoinformatics-and-meteorology/external-geoportals) · [Joburg CGIS](https://eservices.joburg.org.za/Sites/cgismaps/Pages/default.aspx) · [eThekwini GIS](https://gis.durban.gov.za/gis_Website/internetsite/)
