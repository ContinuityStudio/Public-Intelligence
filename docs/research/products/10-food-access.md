# 10 Food access: research report

Product question: **Can households afford and reach nutritious food?**
Board first version: travel time to a full supermarket, plus basket cost as a share of income.
Known risk: spaza shops and street traders are missing from the data.

Research date: 8 December 2026. Jurisdiction: South Africa. First city: City of Cape Town.
Method: web research, plus direct checks of open APIs (OpenStreetMap Overpass, City of Cape Town ArcGIS). Numbers in brackets like [3] point to section 12.

Research limits (please read):
- Stats SA's website (statssa.gov.za) blocked every automated download with a bot-protection page (Incapsula) on 8 Dec 2026. Stats SA figures below come from Stats SA statements quoted by SAnews and gov.za, from search-result extracts of Stats SA PDFs, and from DataFirst. Where I could not open the Stats SA document itself, the claim says so.
- The session's web-search allowance ran out part-way through. Some planned checks were not done: Census 2022 vehicle questions, the City's Informal Trading Amendment By-law text, and a fuller funder scan. They are listed as open questions in section 11.

---

## 1. Summary

- **Verdict: go with changes.** Affordability has strong, current data. "Reach" can only be measured honestly for formal supermarkets, and in Cape Town's townships those are not the main way people buy food. The MVP has to show that gap. It should not hide it.
- **Best affordability data:** the PMBEJD Household Affordability Index [1]. It is monthly, and the November 2026 Cape Town basket was R5 463,11, with prices collected in Gugulethu, Philippi, Khayelitsha, Langa, Delft and Dunoon. It is published only as PDF and no reuse licence is stated, so we need written permission before using it.
- **Best outcome data:** the Stats SA General Household Survey (GHS) 2025 microdata, released by DataFirst under CC BY with a metro identifier [4][5]. It gives a City of Cape Town figure for households reporting inadequate food access and hunger. Nationally the figure was 22,0% of households in 2025 [3].
- **Best location data:** OpenStreetMap (ODbL). An 8 Dec 2026 query found 349 supermarkets in the City of Cape Town [Overpass check]. It also found only 375 convenience shops, while the City received **6 510** spaza Certificate of Acceptability applications in just six weeks of 2024 [11]. OSM therefore misses most spazas.
- **New open layer found:** the City's Informal Trading Bay layer has 6 227 bays and 356 trading locations, with no personal data [Section 5]. It covers permitted street trading only, not spazas, and does not say what is sold.
- **Biggest value:** one place that puts the price of a basic basket next to grant and wage levels, with a source behind every number, plus an honest map of which areas are far from formal grocery stores.
- **Biggest risk:** stigma and harm. Labelling areas "food deserts" can be wrong in South African cities, where informal trade fills the gap, and research warns against the frame [14][15]. Spaza data also touches on nationality: about 37% of national registration applications came from foreign nationals (reported, not opened [13]). That creates a xenophobia risk if location data is misused.
- **Main change to the MVP:** split the product into two separate, clearly labelled views. (a) Affordability: basket cost against reference incomes such as wages and grants, at city level. (b) Formal-store reach by ward, with an informal-trade coverage warning on every map. Drop the combined score from v1.

## 2. The problem in South Africa

**Household food access (Stats SA GHS)**
- 2025: 22,0% of households said their access to food was inadequate or severely inadequate. That is 4,2 percentage points above 2019, before COVID-19. The Northern Cape was highest (43,0%) and Limpopo lowest (6,1%) [3]. *Verified via SAnews report of Stats SA release, 26 May 2026.*
- The 2025 indicator table splits the national figure into 13,1% inadequate and 9,0% severely inadequate, with 78,0% adequate. The Western Cape "adequate" value appears as 83,6%, which implies about 16,4% inadequate or severely inadequate (*from a search extract of the Stats SA PDF; I could not open the PDF because of the blocking. Partly verified*) [2].
- 2024: 22,2% inadequate or severely inadequate. Northern Cape 34,3%, Eastern Cape 31,3%, Mpumalanga 30,4% [6]. The Citizen estimated this at about 14 million people (*media estimate*).

**Severe food insecurity (HSRC National Food and Nutrition Security Survey 2021–2023)**
- More than 34 500 households were visited. The national average HFIAS score was 8,3, and 17,5% of households scored 18 or more, which means severe food insecurity [7]. The survey was commissioned by the Department of Agriculture, Land Reform and Rural Development. A Western Cape provincial report exists [8], but its headline figures were not checked.

**Child stunting (chronic undernutrition)**
- SADHS 2016: about 27% of children under five were stunted, with boys at 30% and girls at 25% [9][1]. This is the last nationally representative measured survey by Stats SA/DHS. Its sample was small (2 024 children measured), so subgroup estimates are uncertain [9].
- HSRC NFNSS 2021–2023: 29% of children aged 0–5 were stunted nationally, and 48,3% in the Northern Cape [7].
- UCT Children's Institute, Child Gauge 2024: "Over 1 in every 4 children under 5 are stunted", and a further 1 in 4 young children are overweight or obese, a "double burden" [10].

**Cost of food against income (PMBEJD, November 2026) [1]**
- The household food basket averaged R5 530,83 across all 7 areas, and was R5 463,11 in Cape Town, up 2,1% on the year. Onions in Cape Town were up 145% year on year and potatoes up 45%.
- A "basic nutritious diet" costs R6 708,19 a month for a family of seven and R3 838,00 for a family of four.
- The National Minimum Wage for 20 working days is R4 836,80. After transport and electricity, PMBEJD estimates a minimum-wage worker underspends on food by at least 56,9%.
- The Child Support Grant (R580) is 33% below the food poverty line (R868) and 41% below PMBEJD's cost of a basic nutritious diet for a child (R978,15).

**Food safety and the informal sector**
- In his address of 15 November 2024, the President reported 890 food-borne illness incidents since early September 2024 and the deaths of at least 22 children. Six children died in Naledi, Soweto, linked to the pesticide terbufos [12].
- Spaza registration drive: about 82 000 spaza shops were reported as registered when registration closed on 28 February 2025. Verification confirmed 44 696, and only about 15 000 hold approved trading permits or licences. The government stresses that "registration does not equal licensing" [13].
- In Cape Town, City Health received 6 510 Certificate of Acceptability (COA) applications from spaza owners between 15 Nov and 31 Dec 2024, mostly from Khayelitsha, Mitchells Plain and Strand. Food-related service requests rose 55%, from 128 in 2023 to 199 in 2024 [11].

**Cape Town food environment (research)**
- The AFSUN 2008 survey of poor areas found that about 80% of sampled households were moderately or severely food insecure (*figure as reported in secondary sources; I could not open the report*) [14].
- GIS research found supermarkets are spread very unequally across the city, and that stores in poorer areas stock less healthy food. It also found that supermarkets "often conflict with the consumption strategies of the poorest households", which shows "the limits of a food desert approach" [15] (*abstract-level check*).

## 3. Who needs it

| User group | Real use case |
|---|---|
| Ward councillors and sub-council staff (City of Cape Town) | Evidence for ward allocations, informal trading plans, and where to place trading bays or markets. |
| City of Cape Town Economic Development and City Health | See where formal grocery access is weakest alongside COA applications (aggregated), to plan support and inspections without targeting individuals. |
| Western Cape Government (DEDAT, Agriculture, Social Development) | Planning food relief, community kitchens and spaza support. |
| Community organisations, soup kitchens and food banks | Show funders a sourced picture of local need. Plan distribution points within walking reach. |
| Journalists | Monthly basket-versus-grant stories with a checkable source trail. A standard explainer on why the Child Support Grant is below the food poverty line. |
| Advocacy groups (e.g. on grant levels or the National Minimum Wage) | Submissions to Parliament and to National Treasury's budget process, citing basket cost against grant values. |
| Researchers (UWC, UCT, HSRC) | Reusable, documented layers such as formal store reach by ward, plus an open method they can critique. |
| Spaza and informal trader associations | Evidence that their members are a major food-access route, in support of permits, trading space and support funds. Handle with care (section 7). |

## 4. Existing work

| Project | What it does well | Gap our product could fill | Partner potential |
|---|---|---|---|
| **PMBEJD Household Affordability Index** [1] | Monthly real shelf prices from 52 supermarkets and 36 butcheries used by low-income women. Basket designed with those women. Includes Cape Town township areas. Very current: data is collected and released in the same month. | PDF only, no machine-readable series, no stated licence. No map or ward detail. | **High.** Ask for spreadsheet access and written reuse permission. Credit them clearly. |
| **NAMC Food and Input Cost Report / Food Price Monitor** [16] | Quarterly official urban and rural basket (28-item urban basket, per NAMC reports). Urban basket R1 363,35 in May 2026 (*from search extract, not opened*). | National only. Not a nutrition basket. | Medium. Use as a cross-check. |
| **Stats SA CPI average prices** [17] | Official monthly average prices for about 191 items since 2017, all-urban and by province (*per Stats SA article; file not downloaded because of the blocking*). | Province-level at best. No township or store detail. | Data source, not a partner. |
| **Stats SA GHS food-access tables** [2][3] | Official, annual, national to metro. | Published reports show province only. Metro figures need microdata work. | Data source. |
| **HSRC NFNSS** [7][8] | Large survey with HFIAS, diet and anthropometry. District detail. | One-off (2021–23). Not updated monthly. | Medium. HSRC is a possible method reviewer. |
| **AFSUN / Hungry Cities Partnership** [14][18] | Deep Cape Town household and informal food sector research. Cape Town listed as a partner city. Funded by SSHRC Canada. | Mostly static reports. No live data. | **High** as method and ethics reviewers. |
| **UCT Children's Institute: Child Gauge** [10] | Trusted child poverty and nutrition analysis. | Annual. No mapping of food environment. | Medium. Reviewer for child nutrition framing. |
| **USDA Food Access Research Atlas** (USA) [19][20] | The best-known public method. Distance thresholds (0,5 and 1 mile urban, 10 and 20 miles rural), vehicle access, low-income tracts. In 2026 it moved from "food desert" wording to "low income and low access", with a new SNAP-retailer map. | Built for US data. Formal retailers only. | Method template. |
| **World Bank / FAO Food Prices for Nutrition** [21] | Cost and affordability of a healthy diet, 170+ countries, 51 indicators. | National only, annual, purchasing-power-parity (PPP) based. | Benchmark for the "healthy diet" concept. |
| **GAIN Food Systems Dashboard** [22] | Global food systems indicators. | National level. | Low for MVP. |

**The gap:** nobody publishes a Cape Town, ward-level, open and sourced view that puts (1) formal grocery reach, (2) informal trade coverage and (3) basket cost against grants and wages side by side, with the limits shown plainly.

## 5. Data sources

| Source | Publisher | URL | Access type | Format | Coverage and update frequency | Licence | Verified? (date) | Quality notes |
|---|---|---|---|---|---|---|---|---|
| Household Affordability Index | Pietermaritzburg Economic Justice & Dignity Group (PMBEJD) | https://pmbejd.org.za/ | Open file | PDF (monthly, about 20 pages) | 7 areas: Joburg, Durban, Cape Town, Springbok, Pietermaritzburg, Mtubatuba, Mthatha. Monthly, data collected in the first week of each month. Cape Town series since 2020 pilot. | **None stated.** Footer reads "© 2026 PMBEJD". Treat as all rights reserved. | Yes, 8 Dec 2026 (Nov 2026 PDF opened and parsed) | 44 foods, family of seven, "not nutritionally complete". Weighted average with Cape Town at 22,7%. **Internal inconsistency:** page 1 says 52 supermarkets and 36 butcheries, methodology page says 47 and 32. Store names are not published. The earlier repo note said "Jul 2026 basket R5 530,52"; the Nov 2026 average is R5 530,83, so recheck the July figure. Text extracts cleanly with `pdftotext`. |
| General Household Survey 2025 (report + tables) | Stats SA | https://www.statssa.gov.za/publications/P0318/P03182025.pdf | Open file (bot-blocked) | PDF, XLSX | National and provincial. Annual (2025 released 26 May 2026). | Stats SA copyright, reuse with attribution (*Stats SA terms not opened*) | Partly, 8 Dec 2026 (via SAnews [3] and search extract; direct download blocked) | Food access is self-reported adequacy, plus hunger questions. Stats SA's bot protection will break automated connectors, so use the DataFirst copy. |
| GHS 2025 microdata | Stats SA, distributed by DataFirst (UCT) | https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/1144 | Registered | Stata/CSV microdata | Province and metro. Annual. | **CC BY.** Users must send DataFirst publications based on it. | Yes, 8 Dec 2026 | Gives a City of Cape Town metro estimate with survey weights. Small sample at metro level, so show confidence intervals. No ward detail. |
| Food Security in SA 2019, 2022, 2023 (Report 03-10-28) | Stats SA | https://statssa.gov.za/publications/03-10-28/03-10-28.pdf | Open file (bot-blocked) | PDF | National and provincial | Stats SA | Not opened (blocked); existence confirmed by search, 8 Dec 2026 | Use for method wording on food-insecurity scales. |
| CPI average prices (all urban, provinces) | Stats SA | https://statssa.gov.za/?p=13010 | Open file | XLSX | About 191 items, monthly since 2017, all-urban and provincial | Stats SA | Partly (article confirmed via search; files not downloaded, blocked) | Average prices across outlets. Not township-specific. Good for a cross-check and long series. |
| National Food and Nutrition Security Survey (national and Western Cape reports) | HSRC for DALRRD | https://hsrc.ac.za/outputs/14842/ ; https://foodsecurity.ac.za/wp-content/uploads/2024/08/Western-Cape-Report-Copy-compressed-compressed.pdf | Open file | PDF | 2021–2023, one-off, district detail | Not checked | Partly, 8 Dec 2026 (HSRC news opened [7]; WC report not opened) | HFIAS, stunting, diet. Good context layer. |
| SA Demographic and Health Survey 2016 | Stats SA, NDoH, SAMRC | http://www.statssa.gov.za/publications/Report%2003-00-09/Report%2003-00-092016.pdf (as cited by PMBEJD) | Open file | PDF; microdata via DHS Program (*unverified*) | National and provincial, 2016 | Not checked | Partly (figures confirmed via secondary sources [9][1]) | Old. Small sample. Do not map below province. |
| NIDS-CRAM | SALDRU-led consortium; data on DataFirst | https://cramsurvey.org/ ; https://cramsurvey.org/data/ | Registered | Microdata | National panel of about 7 000 adults, 2020–2021 (5 waves, *wave dates not confirmed on site*) | Not stated. Site says "© CRAM Survey. All rights reserved"; data "freely available" after DataFirst registration. | Yes, 8 Dec 2026 (site) | COVID-era household and child hunger. Historical context only. National, no city detail. |
| SANHANES-1 | HSRC and SAMRC | (report not opened) | — | — | 2011–12 | — | **Unverified** (secondary figures only: 26,0% experiencing hunger, 28,3% at risk) | Too old for MVP. Cite only as history. |
| OpenStreetMap shops | OSM contributors (Geofabrik extract) | https://www.openstreetmap.org/copyright | Open API / file | PBF, Overpass JSON | Global, daily updates | **ODbL 1.0.** Attribution required. Share-alike on derived databases. | Yes, 8 Dec 2026 (Overpass query) | City of Cape Town: **349** `shop=supermarket` (Pick n Pay 59, Shoprite 45, Spar 30, Woolworths 27, Checkers 26...), 375 `shop=convenience`, 14 greengrocers, 29 marketplaces. Only 180 of the 349 supermarkets carry a `brand` tag. Completeness not yet checked against retailer lists. |
| Informal Trading Bay (Rental Status) | City of Cape Town | https://citymaps.capetown.gov.za/agsext/rest/services/Theme_Based/ODP_SPLIT_2/FeatureServer/12 (item 9c5b629f2ef04a4488c9f37325641012) | Open API | ArcGIS REST, polygons | 6 227 bays, citywide. Updated 2026. | City open data terms: "as is", **no named licence** | Yes, 8 Dec 2026 | Fields: bay name, bay status, rental status, floor, dining level. Status codes have no published meanings yet. No trader names (good). Does not show goods sold. |
| Informal Trading Location (Planning Status) | City of Cape Town | .../ODP_SPLIT_2/FeatureServer/11 | Open API | ArcGIS REST | 356 locations | As above | Yes, 8 Dec 2026 | Planned trading areas. |
| Informal Trade Goods Jun 2017; bay occupancy 2013–2021 | City of Cape Town | ArcGIS items 05d90799b577450cbd65866ce1e14cb8, 5c91b3a30f1748ffb8fcafb1fe1b5248 | Open file | XLSX/CSV | Snapshot 2017; occupancy 2013–2021 | As above | Metadata only, 8 Dec 2026 | Goods per bay. Can flag food bays. Old. |
| Spaza COA applications and certificates | City of Cape Town Environmental Health | https://www.capetown.gov.za/City-Connect/Apply/Licences-and-permits/Business-and-trade/Apply-for-a-certificate-of-acceptability | **Restricted** (no public list) | — | Since Nov 2024 | — | Checked, 8 Dec 2026: **no public register found** | Holds owner names and addresses. Request **ward-level counts only** (PAIA or partnership). Counts reflect applications, not trading shops or food sold. |
| National spaza registration figures | DSBD, the dtic, SEDFA, NEF; COGTA | https://www.gov.za/news/media-statements/small-business-development-and-trade-industry-and-competition-update-spaza | Open (statements) | HTML, PDF | National totals, irregular | — | Yes, 8 Dec 2026 | Totals don't reconcile (82 000 reported vs 44 696 verified). Not usable for mapping. |
| Retailer store locators (Shoprite/Checkers/Usave, Pick n Pay, SPAR, Woolworths) | Retailers | e.g. https://www.spar.co.za/robots.txt | Website only | HTML/JS | National, ongoing | Retailer copyright | Checked, 8 Dec 2026 | **SPAR robots.txt disallows `/store-finder` and `/api/store-finder`.** Shoprite and Checkers return 403 to automated requests. Pick n Pay asks for a 10 s crawl delay and visits only 04:00–08:45 UTC. **Do not scrape.** Use only to spot-check OSM by hand, or ask retailers for a data release. |
| NAMC Food and Input Cost Report | National Agricultural Marketing Council | https://www.namc.co.za/wp-content/uploads/2026/04/NAMC-Food-and-Input-Cost-Report-Q4-March-2026-FINAL.pdf | Open file | PDF | National urban and rural, quarterly | Not checked | Listing confirmed via search, 8 Dec 2026; not opened | Cross-check only. |
| Food Prices for Nutrition DataHub | World Bank and FAO | https://www.worldbank.org/en/programs/icp/brief/foodpricesfornutrition | Open API (Data Catalog) | CSV/API | 170+ countries, annual | **Not stated on page** | Partly, 8 Dec 2026 | National benchmark for a healthy-diet cost. |
| Population grid | WorldPop | (see za-data-sources.md) | Open file | GeoTIFF | 100 m | CC BY 4.0 | From earlier research, 28 Nov 2026 | Origins for travel time. |
| Household income, vehicle access | Stats SA Census 2022 / SuperWEB2 | (see za-data-sources.md) | Open | CSV | Ward detail limited | Stats SA | **Vehicle question in Census 2022 unverified** | Census 2022 ward community profiles are not released (earlier research). Income bands at ward may need Census 2011 with a vintage label. |
| Public transport | MyCiTi GTFS; minibus taxi gap | (see za-data-sources.md) | Open file | GTFS | Partial | — | From earlier research | Minibus taxis, the main mode in many areas, are not in any open GTFS. Public-transport travel times will be wrong for those areas. |

## 6. Methods

**State of the art: the food environment ("reach")**
- *Proximity measures:* distance or travel time from population to the nearest store of a given type. The USDA Atlas uses distance thresholds plus vehicle access and low-income tracts, and since 2026 it uses "low income and low access" rather than "food desert" [19][20].
- *Density and mix measures:* the count of healthy versus less-healthy outlets within reach. The INFORMAS food-environment framework (*named from background knowledge; not checked in this session*) combines availability, price and marketing.
- *South African critique:* Cape Town research shows that formal-store proximity misses how poor households buy food. They use informal traders and spazas for small, frequent, credit-based purchases, and travel to supermarkets for bulk monthly buys around grant pay day [14][15]. Any reach measure that counts only supermarkets is **incomplete by design**.

**State of the art: affordability**
- *Cost-of-diet baskets:* the FAO/World Bank "cost of a healthy diet" approach uses the cheapest foods that meet dietary guidelines [21]. PMBEJD uses a basket defined by low-income women, plus a separate nutrition basket [1].
- *Affordability ratio:* basket cost divided by a reference income. Standard practice is to compare against **reference incomes** (minimum wage, grant values, poverty lines) rather than estimated local income, because local income at small areas is weakly measured.
- *Outcome measures:* self-reported adequacy (GHS), HFIAS (HSRC), FIES (FAO, used in Stats SA's 2019–2023 analysis [2] *(per report title and contents; not opened)*), and stunting.

**Recommended MVP method**
1. **Affordability view (city level, monthly).** Show the PMBEJD Cape Town basket (with permission) and PMBEJD's nutrition baskets against the National Minimum Wage, Child Support Grant, SRD grant, Old Age Grant and Stats SA poverty lines. Show the ratios. Keep the basket version and source PDF page with each number. Cross-check the direction of change against CPI average prices and the NAMC urban basket.
2. **Reach view (ward level, annual refresh).** Minutes to the nearest large-format grocery store (OSM supermarkets, checked by hand against retailer lists for Cape Town), by walking and by public transport where GTFS exists. Report the "% of ward population within 15 / 30 minutes' walk". Label the measure "reach to formal grocery stores", not "food access".
3. **Coverage layer, always shown alongside reach.** Show permitted informal trading bays (City layer), OSM convenience shops, and, if we can get them, ward counts of spaza COA applications. These are shown as **evidence of other food sources that we cannot measure well**, not as a score.
4. **Outcome context.** GHS 2025 City of Cape Town metro estimate of inadequate food access, with a 95% confidence interval, computed from DataFirst microdata.
5. **No combined score in v1.** Keep (basket + trip cost)/income as a later research output once transport costs by area are sourced.

**Handling informal traders**
- Never present an area as having "no food access" based on formal stores alone. Every reach map carries a banner: "Informal traders and spaza shops are a main food source in many areas and are largely missing from this map."
- Show the size of the gap with real numbers. For example, OSM has 375 convenience shops citywide, while the City received 6 510 spaza COA applications in six weeks [11].
- Build ground truth with partners, not by scraping. Options: a small field audit in 2–3 wards with a university partner, or partnership access to anonymised spaza survey data. Several Survey123 "spaza mapping" layers exist on ArcGIS from other organisations, but none was found for Cape Town.
- Aggregate to ward or H3 cells at a coarse resolution. Never publish point locations of individual spazas or traders.

**Pitfalls**
- **Ecological fallacy:** a store being near a ward does not mean households shop there. The plan's board boundary already says this; keep it.
- **Single-city basket price:** PMBEJD gives one Cape Town price. Ward "basket share of income" would vary only because of the income estimate, which suggests price detail we do not have. Do not publish ward-level affordability in v1.
- **Store definition:** "full supermarket" is vague. A Usave or Shoprite in a township is a full grocer for many households, while a Woolworths Food may be unaffordable. Define format by brand and size, and publish the list.
- **OSM bias:** better mapping in richer areas, so gaps in townships may be mapping gaps. Check OSM against retailer lists before publishing.
- **Transport:** minibus taxis are missing from GTFS, so public-transport times are too pessimistic in exactly the areas of concern.
- **Price series breaks:** PMBEJD changed its basket in 2020. Version the basket and show breaks.
- **Inconsistent source numbers:** PMBEJD store counts differ between pages, and spaza national totals don't reconcile. Show them as reported and do not pick one quietly.

**Uncertainty**
- Survey outcomes: show confidence intervals from survey weights. Suppress metro subgroup cells with small samples.
- Reach: show a sensitivity range, such as walking speed 4–5 km/h, OSM-only versus OSM plus manually added stores.
- Coverage: rate each ward's informal-trade data as known, partial or unknown.
- Basket: note that PMBEJD's store sample is chosen by the women collecting prices and is not statistically sampled.

## 7. Legal, ethical and safety risks

| Risk | Detail | Mitigation |
|---|---|---|
| POPIA: trader and spaza owner data | COA applications, business licences and the national registration drive collect names, ID or passport numbers, addresses and nationality. | Ingest **aggregated counts only** (ward or larger). Never ingest the registers. Agree minimum cell sizes (for example, suppress counts under 5). Tag any personal fields `pii` and block them at the ingestion boundary, per governance doc 03. |
| Xenophobia and targeting | Spaza ownership is a flashpoint, with about 37% of national applications reportedly from foreign nationals [13] (*reported, not opened*). Maps of spaza locations could be used to target shops. | No point maps of spazas. No nationality fields at any level. Safety review before any informal-trade layer is published. |
| Stigma of "food desert" labels | The label can stigmatise areas, hide informal food systems and push policy towards supermarket subsidies that research questions [15]. It also conflicts with the board rule of not ranking communities. | Do not use the term "food desert". Do not rank wards. Use neutral, measured wording ("% of residents within 30 min walk of a large grocery store"). Show informal-trade coverage alongside. |
| Inferring wrongdoing | Linking food-poisoning incidents, closures or fines to areas or shops could imply blame. | Do not publish incident, closure or fine data at shop or small-area level. City-level totals only, with source. |
| PMBEJD licence | No licence stated, "© 2026 PMBEJD". | Get written permission before ingesting or republishing. Until then, link to and quote headline figures with attribution only. |
| Retailer website terms and scraping | SPAR's robots.txt explicitly disallows its store finder. Shoprite and Checkers block automated clients. Retailer price scraping is likely to breach terms. | No scraping. Use OSM plus manual spot checks, or ask retailers or the Consumer Goods Council (*unverified as a data holder*) for a release. |
| OSM share-alike | Derived store databases must be released under ODbL if distributed. | Publish the derived retailer layer under ODbL with attribution. Keep it in a separate table from non-ODbL data. |
| City of Cape Town open data | Terms of use say data is "as is" and name no licence. | Treat as reusable with attribution (the City Open Data Policy wording was not checked; unverified); confirm in writing; record in licence allowlist. |
| Stats SA | Automated access blocked. | Use DataFirst copies (CC BY) for microdata. Download Stats SA tables manually and keep hashed raw copies. |
| Harm from wrong numbers | A wrong affordability figure could mislead advocacy or policy. | Every number links to source PDF page. Human review of every narrative. Corrections pathway. |

## 8. Experts and reviewers to approach

Organisations and units only. No contact details for private individuals.

- **Pietermaritzburg Economic Justice & Dignity Group (PMBEJD):** basket method, data permission, framing of affordability [1].
- **DSI-NRF Centre of Excellence in Food Security, University of the Western Cape:** food security and nutrition research. Hosts a copy of the HSRC Western Cape NFNSS report [23][8].
- **Institute for Poverty, Land and Agrarian Studies (PLAAS), UWC:** lists food systems as a core focus [24].
- **Hungry Cities Partnership / MiFOOD (with AFSUN history):** Cape Town is a partner city. Urban food systems and informal food trade [18].
- **African Centre for Cities, UCT:** home of much Cape Town urban food research (*affiliation of past AFSUN and Battersby work assumed; unverified in this session*).
- **Children's Institute, UCT (South African Child Gauge):** child nutrition framing [10].
- **Human Sciences Research Council (HSRC):** NFNSS method and HFIAS [7].
- **DataFirst, UCT:** GHS and NIDS-CRAM microdata access, and disclosure control advice [5].
- **Southern Africa Food Lab:** multi-stakeholder food systems convenor, with nutrition and place-based work [25].
- **Grow Great:** zero-stunting campaign. A user and reviewer for child-nutrition messaging [26].
- **City of Cape Town:** Environmental Health (COA counts), Economic Development (informal trading layers), Open Data team.
- **Western Cape Government DEDAT:** spaza support programme [27].
- **National Agricultural Marketing Council (NAMC):** price monitoring cross-check [16].

## 9. Funding angles

| Funder | Why it fits | Link | Status (8 Dec 2026) |
|---|---|---|---|
| DG Murray Trust | Goal includes stopping child stunting. Runs a "Let's close the food gap" campaign on nutritious food prices. Funds South African public benefit organisations. | https://dgmt.co.za/apply-for-funding/ | Window 31 Aug–30 Nov 2026 has closed. **Next window: 1 Feb–31 May 2027.** Five-page proposal, budget template, NPO/PBO documents. |
| Social Sciences and Humanities Research Council of Canada (via Hungry Cities Partnership) | Funds HCP's urban food research, including Cape Town. Reachable only through an academic partner. | https://hungrycities.net/ | Partnership route only. |
| IDRC (Canada) | Funds African research. Past calls on AI in Africa and food-related livestock. | https://idrc-crdi.ca/en/funding | **No open calls** listed on 8 Dec 2026. Watch for calls. |
| National Research Foundation (SA) | Funds Centres of Excellence and research grants. Route via a university partner. | https://www.nrf.ac.za/ | Check the open calls page. |
| GAIN | Food systems data work (Food Systems Dashboard). | https://www.gainhealth.org/ | No South Africa country office listed. Low fit for direct grant. |

Other candidates such as national philanthropy for nutrition and international open-data funders were **not verified** in this session because the search allowance ran out. Do not approach them until they are checked.

## 10. Feasibility against the 5 gates

| Gate | Status | Reason |
|---|---|---|
| **Data** | **Risk** | Formal stores: pass (OSM, ODbL, 349 supermarkets; needs a completeness check). Affordability: risk (PMBEJD is the best data but has no licence; permission needed; PDF extraction). Outcome: pass (GHS 2025 microdata CC BY, metro level). Informal trade: **fail for measurement** (no spaza register is public; trading bays cover permitted street trade only). Can pass if informal trade is shown as a coverage gap, not measured. |
| **Method** | **Risk** | Methods are standard, but the South African critique of proximity measures is strong. Needs a named domain reviewer (UWC CoE-FS, PLAAS or HCP) before release. Ward-level affordability is not supportable in v1. |
| **Value** | **Pass** | No existing open, sourced Cape Town view combines affordability against grants, formal reach and informal coverage. Clear users: councillors, City, NGOs, journalists. |
| **Safety** | **Risk** | Food-desert stigma, xenophobia linked to spaza data, and POPIA on registers. Mitigable: no ranking, no point data on spazas, aggregate counts only, human review. |
| **Sustainability** | **Risk** | PMBEJD monthly PDF needs an extraction job and permission. Stats SA bot blocking forces manual downloads. OSM needs periodic manual validation. Estimate (*own estimate*): 6–10 hours a month after build. |

## 11. Recommended changes to the MVP and open questions

**Recommended changes**
1. **Split the product into two views.** (a) "What does a basic basket cost against wages and grants?" at city level, monthly. (b) "How far is the nearest large grocery store?" at ward level, with informal-trade coverage. Drop the combined (basket + trip)/income score from v1.
2. **Change the affordability denominator** from ward income to reference incomes: NMW, CSG, SRD, Old Age Grant and poverty lines. This avoids false ward-level price detail.
3. **Rename the reach measure** to "reach to large-format grocery stores". Ban "food desert" in UI and narrative, and add it to the claims validator's blocked-term list.
4. **Add the City's Informal Trading Bay layer** (6 227 bays) and OSM convenience shops as a coverage layer. Do not use them as a score.
5. **Request ward-level counts of spaza COA applications and issued certificates** from City Health, by partnership or PAIA. Counts only.
6. **Add the GHS 2025 metro estimate** (CC BY via DataFirst) as the outcome anchor, with a confidence interval.
7. **Contact PMBEJD first**, for spreadsheet access and written permission. This is a hard dependency.
8. **Validate OSM supermarkets** by hand against retailer store lists for Cape Town, and add missing stores to OSM itself, which keeps the data open. Record the completeness rate.
9. **Correct `docs/research/za-data-sources.md` §8 later.** PMBEJD covers 7 areas (Joburg, Durban, Cape Town, Springbok, Pietermaritzburg, Mtubatuba, Mthatha), and the July 2026 basket figure should be rechecked. This report does not edit that file.

**Open questions**
- Does Census 2022 include a household vehicle question published at ward level? (Not verified.)
- What do the Informal Trading Bay status codes (`BAY_STS`, `RNTL_STS`) mean? Ask the City for the domain values.
- What do the 2025 sections 7A and 7B of the City's Informal Trading By-law say about spazas? The by-law page returned 403.
- Will PMBEJD allow reuse, and under what licence? Can it share which store types are sampled?
- Is there any partner dataset of mapped spaza shops in Cape Town, for example from university fieldwork or the Western Cape spaza support programme?
- What is the GHS 2025 City of Cape Town estimate and its confidence interval? This needs the microdata to be analysed.
- What transport cost should be used for future combined measures? Minibus taxi fares for Cape Town routes are not in an open dataset (PMBEJD uses Pietermaritzburg fares as a proxy [1]).

## 12. Sources

All checked on 8 December 2026 unless marked.

1. PMBEJD, Household Affordability Index November 2026 (PDF, opened and parsed): https://pmbejd.org.za/wp-content/uploads/2026/11/November-2026-Household-Affordability-Index-PMBEJD_25112026.pdf ; site: https://pmbejd.org.za/
2. Stats SA, General Household Survey 2025 statistical release (blocked; search extract only): https://www.statssa.gov.za/publications/P03182/P031822025.pdf ; report: https://www.statssa.gov.za/publications/P0318/P03182025.pdf ; Food Security in SA 2019, 2022, 2023 (Report 03-10-28): https://statssa.gov.za/publications/03-10-28/03-10-28.pdf
3. SAnews, "Stats SA: household access to basic services improves over 23 years" (26 May 2026): https://www.sanews.gov.za/node/81705
4. Stats SA GHS 2024 release statement (gov.za): https://www.gov.za/news/media-statements/statssa-releases-general-household-survey-2024-27-may-2025
5. DataFirst, General Household Survey 2025 catalogue: https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/1144
6. The Citizen, "Statistics show almost a quarter of South African households go hungry": https://www.citizen.co.za/business/statistics-show-almost-quarter-of-sa-households-go-hungry
7. HSRC, "Food survey shows need for area-specific interventions in SA" (6 Feb 2024): https://hsrc.ac.za/news/aisa/food-survey-shows-need-for-area-specific-interventions-in-sa/
8. HSRC NFNSS outputs: https://hsrc.ac.za/outputs/14842/ ; Western Cape report (not opened): https://foodsecurity.ac.za/wp-content/uploads/2024/08/Western-Cape-Report-Copy-compressed-compressed.pdf ; repository record: https://repository.hsrc.ac.za/handle/20.500.11910/22771?show=full
9. SADHS 2016 stunting, secondary: UCT Children's Institute https://ci.uct.ac.za/media/94767 ; Health-e News https://health-e.org.za/2017/05/22/stands-stunted-kids-obese-adults/ ; SADHS 2016 KIR as cited by PMBEJD: http://www.statssa.gov.za/publications/Report%2003-00-09/Report%2003-00-092016.pdf
10. UCT Children's Institute, Child Gauge 2024 press statement (21 Aug 2024): https://ci.uct.ac.za/media/634365
11. City of Cape Town, "City Health records 55% increase in food-related service requests" (22 Jan 2025): https://www.capetown.gov.za/Media-and-news/City%20Health%20records%2055%20increase%20in%20food-related%20service%20requests ; Cape Argus (15 Jan 2025): https://capeargus.co.za/news/2025-01-15-over-6-500-spaza-shops-registered-in-cape-town-9-shut--amid-crackdown ; COA application page: https://www.capetown.gov.za/City-Connect/Apply/Licences-and-permits/Business-and-trade/Apply-for-a-certificate-of-acceptability
12. President Ramaphosa, Address on food-borne illnesses (15 Nov 2024): https://www.gov.za/news/speeches/president-cyril-ramaphosa-address-food-borne-illnesses-15-nov-2024 ; SAnews on terbufos: https://www.sanews.gov.za/south-africa/death-six-soweto-children-linked-terbufos
13. DSBD, the dtic, SEDFA and NEF, update on Spaza Shop Support Fund (29 May 2026): https://www.gov.za/news/media-statements/small-business-development-and-trade-industry-and-competition-update-spaza ; The Citizen on foreign-national applications (not opened): https://citizen.co.za/news/south-africa/over-30k-spaza-shop-applications-were-from-foreign-nationals ; COGTA presentation to PMG (Nov 2025, not opened): https://static.pmg.org.za/251112_COGTA_Presentation.pdf ; SAnews on Nelson Mandela Bay compliance (6 Jul 2026): https://www.sanews.gov.za/node/82683
14. Battersby, J. (2011) The State of Urban Food Insecurity in Cape Town, AFSUN Urban Food Security Series No. 11 (record; PDF not opened): https://library.alnap.org/node/48909
15. Battersby and Peyton (2014), "The Geography of Supermarkets in Cape Town", Urban Forum (abstract via citation record): https://catalog.ihsn.org/citations/52580 ; Springer PDF link: https://rd.springer.com/content/pdf/10.1007%2Fs12132-014-9217-5.pdf ; Al Jazeera op-ed (2013): https://www.aljazeera.com/opinions/2013/9/8/the-real-solution-to-south-africas-food-problem
16. NAMC, Food and Input Cost Report Q4 March 2026 (listing only): https://www.namc.co.za/wp-content/uploads/2026/04/NAMC-Food-and-Input-Cost-Report-Q4-March-2026-FINAL.pdf ; Food Input Cost Policy Advisory Report June 2026: https://www.namc.co.za/wp-content/uploads/2026/07/FOOD-INPUT-COST-POLICY-ADVISORY-REPORT-ISSUE-1-JUNE-2026.pdf
17. Stats SA, CPI average prices article (blocked; via search): https://statssa.gov.za/?p=13010
18. Hungry Cities Partnership: https://hungrycities.net/
19. USDA ERS, Food Access Research Atlas, About the Atlas (page updated 15 Oct 2026): https://www.ers.usda.gov/data-products/food-access-research-atlas/about-the-atlas
20. USDA ERS, Food Access Research Atlas documentation (search extract): https://www.ers.usda.gov/data-products/food-access-research-atlas/documentation
21. World Bank, Food Prices for Nutrition: https://www.worldbank.org/en/programs/icp/brief/foodpricesfornutrition
22. GAIN: https://www.gainhealth.org/
23. DSI-NRF Centre of Excellence in Food Security: https://foodsecurity.ac.za/
24. PLAAS, UWC: https://plaas.org.za/
25. Southern Africa Food Lab: https://www.southernafricafoodlab.org/
26. Grow Great: https://www.growgreat.co.za/
27. Western Cape Government, Support for spaza shop owners: https://www.westerncape.gov.za/support-spaza-shop-owners
28. NIDS-CRAM: https://cramsurvey.org/ ; data page: https://cramsurvey.org/data/
29. OpenStreetMap copyright and licence: https://www.openstreetmap.org/copyright ; OSMF licence page: https://osmfoundation.org/wiki/Licence
30. City of Cape Town open data terms of use: https://www.capetown.gov.za/General/Terms-of-use-open-data
31. City of Cape Town ArcGIS, Informal Trading Bay (Rental Status) layer: https://citymaps.capetown.gov.za/agsext/rest/services/Theme_Based/ODP_SPLIT_2/FeatureServer/12 ; item metadata: https://www.arcgis.com/sharing/rest/content/items/9c5b629f2ef04a4488c9f37325641012?f=json ; Informal Trading Location layer: https://citymaps.capetown.gov.za/agsext/rest/services/Theme_Based/ODP_SPLIT_2/FeatureServer/11
32. Retailer robots.txt checks: https://www.spar.co.za/robots.txt ; https://www.pnp.co.za/robots.txt ; https://www.woolworths.co.za/robots.txt ; https://www.checkers.co.za/robots.txt (403) ; https://www.shoprite.co.za/robots.txt (403)
33. OpenStreetMap Overpass API (query run 8 Dec 2026, City of Cape Town admin area): https://overpass-api.de/api/interpreter
34. DG Murray Trust: https://www.dgmt.co.za/ ; apply: https://dgmt.co.za/apply-for-funding/
35. IDRC funding: https://idrc-crdi.ca/en/funding
36. National Research Foundation: https://www.nrf.ac.za/
37. SANHANES-1 secondary coverage (unverified): https://www.engineeringnews.co.za/article/food-security-in-the-balance-survey-2013-08-06
38. Shoprite store count context (Wikipedia, not relied on for numbers): https://en.wikipedia.org/wiki/Shoprite_Holdings
