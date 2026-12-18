# 12 ClearSkies: research report

Product question: **"Who lives, learns and breathes near pollution?"**
First city: City of Cape Town. Research date: 8 December 2026.
Status: desk research only. Nothing here has been reviewed by an environmental scientist yet.

How to read this report:
- Each source has the date we checked it. Most were checked on 8 December 2026.
- "(unverified)" means we could not open a primary page to confirm the claim.
- On the check date, `capetown.gov.za`, `resource.capetown.gov.za` and the national emission licence portal (SAAELIP) did not respond. Facts from those sites come from search-engine excerpts of the official pages, and the report says so where it uses them.
- The shared web-search budget ran out partway through. After that, only known URLs could be opened directly. Some topics (PurpleAir in Cape Town, NAEIS access, the airport and port) therefore have thinner evidence. These gaps are listed in section 11.

---

## 1. Summary

- **Verdict: go with changes.** The core of the MVP can be built now and is useful: a map of monitor coverage and gaps, plus schools and clinics near licensed facilities. To get there safely, the plan needs four changes:
  - Show PM10 and PM2.5 separately, and label clearly which pollutants each station measures.
  - Use **official licence and inventory records only** for named facilities.
  - Drop "burden by ward" as a ranked league table.
  - Get an environmental scientist to sign off before anything is published.
- **Best data.**
  - The **City of Cape Town and Western Cape monitoring stations**, reported to SAAQIS. The City has about 14 stations and the province about 10, and they are quality-assured to SANAS TR-07-03.
  - The **ACAG / WashU satellite-derived PM2.5** grids (V6.GL, about 1 km, CC BY 4.0), used as modelled context.
  - **CAMS EAC4** reanalysis (CC BY), with ERA5 for wind.
- **Strongest local finding already on the public record.** The Western Cape's own 2024 State of Environment Outlook found that the annual PM10 standard (40 µg/m³) was exceeded at **Khayelitsha and Wallacedene**. Both are low-income areas. The report links this to wood burning and windblown dust, and calls for PM monitoring to be "prioritised in the province's low-income areas". This is exactly the inequality the product is built to show.
- **Biggest value.** No public tool in Cape Town today puts these three things on one map: where monitors are, what they measure, and which schools, clinics and dense neighbourhoods sit far from any monitor or close to licensed emitters.
- **Context.** Across the whole province, satellite-based PM2.5 is fairly low: about 7 µg/m³ population-weighted in 2023 (CREA and Greenpeace). That is below the SA standard but above the WHO guideline of 5 µg/m³. So the Cape Town story is about **local hotspots and gaps**, not about a whole city that fails the standard. A province-wide average can hide the hotspots.
- **Biggest data risk.** Bulk access to SAAQIS needs a login or a data request. WAQI/aqicn, which republishes SAAQIS data, **forbids caching and redistribution**, so it cannot be our data store. The emission licence portal was unreachable on the check date, and NAEIS has no public bulk access.
- **Biggest safety risk.** Implying that a named facility (for example the Astron refinery in Milnerton) causes health harm, or that a neighbourhood is "dangerous". This brings both defamation risk and stigma risk. The fix is to keep evidence types apart (measured, modelled, licensed, reported) and to publish facts about facilities only from official records, with a right of reply.

---

## 2. The problem in South Africa

**National burden**
- **SAMRC peer-reviewed estimate.** Roomaney and others, writing in the SA Medical Journal in 2022, attributed **19,672 deaths in 2006** (95% uncertainty interval 11,526–27,086) to ambient PM2.5, and **1,591** to ozone. Gauteng carried the highest burden in 2012 [5][6]. *Checked via search excerpt and DOAJ listing; full text not opened.*
- **CREA and Greenpeace Africa (June 2025)**, using the van Donkelaar/Hammer satellite PM2.5 dataset for 2023 [7][8]:
  - About **42,000 deaths** in 2023 were linked to PM2.5, roughly 8% of all deaths. This includes more than 1,200 deaths of children under five.
  - Meeting the national standard would avoid about 9,300 deaths. Meeting the WHO guideline would avoid about 30,000.
  - Health costs are about USD 52 billion, or R960 billion, a year.
  - The population-weighted national PM2.5 level is **27 µg/m³**, above the national annual standard of 20 µg/m³.
  - These figures are higher than earlier estimates because the study uses newer exposure-response functions. Treat them as an advocacy-grade estimate, not an official figure.
- **SAMRC report on the three priority areas** (5 December 2025, revised 7 January 2026) [9]:
  - It found statistically significant links between weekly mortality and PM10 and SO₂ in districts of the Highveld, Vaal and Waterberg-Bojanala areas. For example, the odds ratio for PM10 in spring in Nkangala was 1.38 (95% CI 1.15–1.64).
  - It used SAAQIS station data.
  - It notes that SAWS manages "125 [stations] in 2019".

**Western Cape and Cape Town**
- **Satellite estimate (CREA/Greenpeace) [8]:**
  - Population-weighted PM2.5 in the Western Cape was about **7 µg/m³** in 2023, the lowest of all provinces.
  - There were about **2,300 attributable deaths**, or 31 per 100,000 people, again the lowest rate.
  - Meeting the WHO guideline would still avoid about **550 deaths a year**.
- **Monitoring evidence (2024 Western Cape State of Environment Outlook, air quality chapter) [10]:**
  - The annual PM10 standard was **exceeded at Khayelitsha and Wallacedene**, both City stations, over 2010–2022. The report attributes this to "windblown dust and wood burning for cooking and space heating" and calls it a "disproportionate impact of air pollution between high-income and low-income areas".
  - The province has monitored **18 locations** over time, with **10 operating now**.
  - Stations have been closed for lack of budget: Hout Bay and Oudtshoorn were decommissioned in March 2023, and Saldanha Bay's PM10 monitor in 2018. **The monitoring gap is getting worse, not better.**
- **Brown haze.** The City's Brown Haze study reportedly attributed **65% of visible brown haze to vehicles, 49% to diesel vehicles**. Episodes are tied to winter temperature inversions between May and September [11]. *This comes from a 2015 press report and is secondary.*
- **City reporting.** A City media release (date not visible in the excerpt) says its **14 fixed stations recorded 10 days of exceedances** in the last financial year [12]. *Taken from a search excerpt; the City site was unreachable.*
- **A gap study.** A 2022 CPUT study measured PM2.5 and NO₂ at households in Khayelitsha and Marconi-Beam. It did so precisely because these neighbourhoods "are not monitored by the fixed-site monitoring station". Weekly PM2.5 averaged about 7 µg/m³ in summer and 13 µg/m³ in winter [13].

**Standards**
- **SA national PM2.5 standard** (GN 486, Government Gazette 35463, 2012) [14][10]:

  | Averaging period | Until 31 Dec 2029 | From 1 Jan 2030 |
  |---|---|---|
  | 24-hour | 40 µg/m³ | 25 µg/m³ |
  | Annual | 20 µg/m³ | 15 µg/m³ |

- **WHO 2021 guidelines** [15]:
  - PM2.5: **5 µg/m³** annual, **15 µg/m³** 24-hour.
  - NO₂: 10 µg/m³ annual, 25 µg/m³ 24-hour.
  - Interim targets for annual PM2.5 are 35, 25, 15 and 10 µg/m³.
- **What this means for the product.** "Within the national standard" does not mean "safe". It must always be shown next to the WHO guideline, and the national standard must never be described as a health threshold.

**Legal context**
- In *groundWork & Vukani v Minister of Environmental Affairs* ("Deadly Air", Gauteng High Court, Pretoria, **18 March 2022**), the court held that air quality in the Highveld Priority Area breaches the section 24(a) constitutional right to an environment that is not harmful to health [16][17][18].
- The court's directions included improving the monitoring network "to produce verified, reliable data" and making ambient and emissions data publicly available [16].
- On **11 April 2025** the Supreme Court of Appeal largely dismissed the Minister's appeal. It confirmed the unconstitutional delay, but set aside the directions on what the regulations must contain [19].

---

## 3. Who needs it

| User group | Real use case |
|---|---|
| Residents and community organisations (for example in Khayelitsha, Wallacedene, Table View/Milnerton) | See whether any monitor measures their air, and which pollutants it covers. Prepare comments on an emission licence renewal: the Astron Cape Town refinery's licence was valid to 18 June 2024 and a renewal was applied for in January 2024 [20]. Residents told EWN in June 2026 that they want faster communication after flares [21]. |
| School governing bodies and the Western Cape Education Department | Find schools that are both far from a monitor and close to licensed emitters or major roads. This helps decide where to put school-based sensors (as Code for Africa did with schools in Durban and Johannesburg [22]). |
| City Air Quality Management and provincial DEA&DP | Evidence for where to place new stations or replace closed ones. The 2024 State of Environment Outlook already asks for PM monitoring in low-income areas [10]. |
| Clinics and primary health managers | Context for winter respiratory caseloads. This is context only, never cause and effect. |
| Journalists | Check claims after incidents (for example the June 2026 refinery flare [21]) against what monitors exist and what they recorded. |
| Legal NGOs and researchers (CER, groundWork, universities) | Reusable coverage and proximity tables, with method notes, for submissions and studies. |

---

## 4. Existing work

| Project | What it does well | Limits for our question |
|---|---|---|
| **SAAQIS** (DFFE and SAWS) [1][2][3] | The national store of reference-grade station data. Data from 1985 onward. Different averaging periods available on request. | Bulk download needs a login or a request. No ready-made coverage or proximity analysis. Data completeness varies by station. |
| **City of Cape Town air quality network** [12][23] | About 14 continuous reference stations, including a new Milnerton Lagoon station in 2025. Quality-assured. | Stations sit in a limited set of places. No public open-data feed was found on the City portal [24] (portal search returned nothing on the check date). |
| **Western Cape DEA&DP network** [10][25] | 10 stations operating, including Khayelitsha. SANAS TR-07-03 quality assurance. An annual State of Air report. | Budget-driven closures. Reports are PDFs. |
| **WAQI / aqicn.org** [26][27] | Real-time display of SAAQIS stations. The SA listing shows 58 stations, including Cape Town sites (Goodwood, Foreshore, Table View, Bellville South, Khayelitsha). | Terms ban caching, redistribution and paid use. Non-profit public use needs prior notice. **Cannot be our data source.** |
| **OpenAQ** [28][29][30] | Open API (v3, needs a key). Ingests some SA government reference stations, for example Eskom-Sivukile. Each record carries licence metadata. OpenAQ's 2024 landscape report names South Africa as sharing data "in a fully open, transparent manner". | How many Cape Town stations are in OpenAQ was not confirmed: the API needs a key, which we do not yet have. |
| **CREA / Greenpeace Africa 2025** [7][8] | National and provincial burden estimates from satellite PM2.5. | Deliberately avoids local analysis because ground data is short. |
| **sensors.AFRICA (Code for Africa)** [22][31][32] | Citizen-science low-cost sensors since 2017. A blog post lists Cape Town among its sites. School sensors in Durban and Johannesburg. | The site now shows "beta / launching soon". Current Cape Town sensors not confirmed (unverified). |
| **SACAQM / AI_r (Wits)** [33] | Low-cost sensors made in SA, with a public dashboard. A hosting programme opened in May 2026. | Focused on Gauteng. No Cape Town hosts were named. |
| **AirQo** [34] | Strong low-cost network practice across 16 or more African cities. | No South African deployments found. |
| **Clean Air Fund / Breathe Cities** [34][35][36] | Johannesburg is a Breathe City. Funded a Cape Town youth-runner data campaign (UrbanBetter). | Their Cape Town work is small. |
| **PurpleAir** | Global low-cost sensor map. | Whether there are Cape Town sensors, and the data licence, are (unverified). |

**The gap.** There is no open, reusable layer for Cape Town that combines:
1. where reference monitors are and what each one measures;
2. modelled PM2.5 and NO₂ context;
3. licensed emission sources; and
4. sensitive sites (schools and clinics),

with each type of evidence kept separate and a source behind every number.

**Potential partners:**
- OpenAQ (ingestion and licensing).
- Code for Africa / sensors.AFRICA (low-cost sensor work in schools).
- CPUT Environmental and Occupational Studies (local field studies).
- Wits SACAQM (calibration).
- The City and provincial air quality units (data access).

---

## 5. Data sources

| Source | Publisher | URL | Access type | Format | Coverage and update frequency | Licence | Verified? (date) | Quality notes |
|---|---|---|---|---|---|---|---|---|
| SAAQIS | DFFE + South African Weather Service | https://saaqis.environment.gov.za | Web portal with a login; bulk data on request [1] | Web tables / exports (unverified) | National. Data from 1985. Western Cape network data reported monthly or quarterly [10] | Not stated (unverified) | Partly. Home page loads with a login link (8 Dec 2026) | The authoritative data store. Completeness varies. The SAMRC 2026 report used it [9]. |
| City of Cape Town AQ network | CCT Scientific Services / Air Quality Management | https://www.capetown.gov.za (news release on Milnerton Lagoon) | No open feed found; through SAAQIS | — | About 14 stations: Athlone, Atlantis, Bellville South, Bothasig, Foreshore, Goodwood, Khayelitsha, Molteno, Plattekloof, Somerset West, Potsdam, Table View, Wallacedene, Milnerton Lagoon [23] | Not stated | Search excerpt only; site unreachable (8 Dec 2026) | Reference grade. Pollutants differ by station. **Need a per-station pollutant list from the City** (AQMP 2024, Table 1 [37]). |
| Western Cape AQ network | DEA&DP | https://www.westerncape.gov.za/eadp/air-quality-management | Reports (PDF); data through SAAQIS | PDF | 10 stations operating; annual State of Air reports 2012–2024 | Not stated | Yes (8 Dec 2026) | Quality-assured to US EPA methods, ISO 17025 and SANAS TR-07-03 [10]. |
| WC State of Environment Outlook 2024, Air chapter | Western Cape Government (hosted by CapeNature) | https://www.capenature.co.za/uploads/files/SoEOR2024_Air-Quality.pdf | Open PDF | PDF | 2010–2022 trends | Not stated | Yes, text read (8 Dec 2026) | Key official finding on Khayelitsha and Wallacedene PM10. |
| OpenAQ API v3 | OpenAQ | https://api.openaq.org/v3 | Free API key | JSON | Some SA reference stations; near real time | Per location (`licenses` field) | API answered "key required" (8 Dec 2026) | Check the Cape Town station list and licences once we have a key. |
| WAQI / aqicn | World Air Quality Index Project | https://aqicn.org/api/ | Token | JSON | 58 SA stations listed | **Bans redistribution and caching**; attribution required | Yes (8 Dec 2026) | Cross-check only. Do not store or republish. |
| ACAG / WashU satellite PM2.5 (SatPM V6.GL.03) | Atmospheric Composition Analysis Group | https://satpm.org/ ; https://registry.opendata.aws/surface-pm2-5-v6gl/ | Open download (Box, AWS without sign-in) | NetCDF | Global, annual and monthly, 0.01° and 0.1°, 1998 onward | CC BY 4.0 (stated for V6.GL.02.04) | Partly (8 Dec 2026). V6.GL.03 is current on satpm.org; licence for .03 per a third-party page only | Modelled, not measured. Few African ground monitors for calibration, so city-scale bias is likely. |
| CAMS global reanalysis EAC4 | ECMWF / Copernicus | https://ads.atmosphere.copernicus.eu/datasets/cams-global-reanalysis-eac4 | Free registration | GRIB / netCDF | 0.75°, 3-hourly, 2003–2025; updated twice a year | CC-BY | Yes (8 Dec 2026) | Too coarse for neighbourhoods. Regional context only. |
| Sentinel-5P TROPOMI (NO₂, SO₂, aerosol index) | ESA / Copernicus | https://dataspace.copernicus.eu/explore-data/data-collections/sentinel-data/sentinel-5p | Free registration (unverified) | NetCDF | Daily, global, April 2018 onward; sampling listed as 7×7 km² on SentiWiki [38] | Copernicus free and open policy (unverified on page) | Partly (8 Dec 2026) | A column amount, not ground concentration. Clouds and coastal effects. |
| ERA5 | Copernicus C3S | (see the earlier za-data-sources research) | Free registration | GRIB / netCDF | Hourly, global | Copernicus licence | Not re-checked | Wind for source-to-receptor direction. |
| SAAELIP emission licence register | DFFE | https://saaelip.environment.gov.za/... (PublicApplicationList) | Public list (per OpenData SA [39]) | Web | National licence applications | Not stated | **Did not load** (8 Dec 2026) | Earlier research found it unstable. Plan a PAIA request as backup. |
| NAEIS (emissions inventory) | DFFE | naeis.environment.gov.za | — | — | — | — | **Domain did not resolve** (8 Dec 2026) | Bulk data probably only via PAIA (unverified). |
| Astron refinery licence renewal documents | SRK Consulting (for Astron Energy) | https://srk.com/en/public-documents/astron-cape-town-refinery-ael-renewal | Public consultation documents | PDF | Licence valid to 18 June 2024; renewal applied for January 2024 | Copyright of the authors | Search excerpt only; page returned 403 (8 Dec 2026) | Good example of facility facts available from licence processes. |
| City AQ Management Plan 2024 | CCT | https://resource.capetown.gov.za/documentcentre/Documents/City%20strategies,%20plans%20and%20frameworks/Air_Quality_Management_Plan_2024.pdf | Open PDF | PDF | Network map (Figure 5), pollutant table (Table 1) | Not stated | **Could not download** (timeout, 8 Dec 2026) | Priority document to obtain. |
| Schools and clinics | Products 09 and 07 (DBE masterlist, NDoH facility list) | See the earlier za-data-sources research | — | — | — | — | Not re-checked here | Inputs taken through data contracts. |

---

## 6. Methods

**State of the art**
- **Proximity analysis (environmental justice screening).**
  - The tools in this field count or distance-weight sources within buffers around populated cells, schools or clinics, sometimes weighted by emissions and wind.
  - Examples are US EPA EJScreen-style indicators and CalEnviroScreen. These are international precedents, not checked in this round.
  - Proximity is a **screening indicator**, not exposure.
- **Monitor network gap analysis.**
  - Distance from each populated cell to the nearest monitor, per pollutant.
  - Population and sensitive sites outside a fixed radius.
  - Comparison of source density against where monitors are placed.
  - Siting guidance from SANAS TR-07-03 and the national monitoring norms (the provincial report cites TR-07-03 [10]).
- **Satellite downscaling.**
  - ACAG combines aerosol optical depth from satellites, the GEOS-Chem chemistry model and ground monitors, with geographically weighted regression, to produce grids of about 1 km [7][40].
  - Machine-learning downscaling uses land use, roads and TROPOMI NO₂ to reach 100 m to 1 km. This is common in the literature but needs local monitors to validate against, and Cape Town has few (state of the art described from general knowledge; unverified for SA).
- **Low-cost sensor fusion.** Co-locate sensors with a reference monitor, correct for humidity, then label the data separately. This is the practice of AirQo and SACAQM [33][34].

**Recommended MVP method**
1. **Monitor inventory.**
   - One row per station: owner, coordinates, pollutants, years active, and percentage of data captured per year.
   - Get these from SAAQIS (through an official request) plus the City AQMP Table 1 and the provincial State of Air report.
2. **Coverage per pollutant.** Do this separately for PM2.5, PM10, NO₂ and SO₂.
   - Distance from each H3 cell (resolution 8, roughly 0.7 km²) to the nearest operating monitor.
   - Population (from the shared grid) living beyond 5 km.
   - Schools and clinics beyond 5 km.
   - The 5 km threshold is provisional. A reviewer must set it.
3. **Proximity to sources.**
   - Count licensed facilities (from the official register only) within 1, 2 and 5 km of each school and clinic, and of each cell.
   - Add distance to major roads (from OSM) as a separate layer.
   - Show counts, not scores.
4. **Modelled context layer.**
   - ACAG annual PM2.5 at 0.01°, shown in its own tab and labelled "modelled estimate".
   - Show it next to the station annual means at station locations, so users can see how well the two agree.
5. **No interpolated surface, no composite index, no ranking.**

**Pitfalls**
- Annual PM10 exceedances (Khayelitsha, Wallacedene) are not PM2.5. Many stations do not measure PM2.5 at all [8][10].
- Low data capture: a year with less than about 75% of data should not be shown as an annual mean. This threshold follows common practice and must be confirmed with the reviewer.
- Stations are often placed to watch specific sources or to represent background air. Being near a monitor does not mean the monitor represents your air.
- Satellite PM2.5 in coastal, windy Cape Town may under-represent smoke from household burning, which is very local.
- Facility registers may be incomplete. Informal burning, vehicles, the port and the airport are not licensed point sources.
- Ward-level averages hide differences within a ward, and the boundaries change between vintages.

**Uncertainty**
- Publish the per-station data-capture rate.
- Publish the ACAG error estimate or a validation statistic, where provided (unverified for V6.GL.03).
- Publish distance thresholds as parameters, plus a sensitivity table for 3, 5 and 10 km.
- Every layer carries an `evidence_kind`: measured, modelled, licensed or reported.

---

## 7. Legal, ethical and safety risks

| Risk | Detail | Mitigation |
|---|---|---|
| Defamation and naming emitters | Saying or implying that a named facility harms health or breaks the law, for example after a flare. Under SA law, a defamatory statement can be defended if it is true and in the public interest, or if it is reasonable publication (general legal position; not checked against case law in this round, unverified). | Publish only facts from official records: licence holder, listed activity, licence validity, and official compliance notices. No causal wording. Use a fixed template ("X is a licensed facility within Y km"). Give facilities a right of reply and a corrections route. Legal review before the first release that names facilities. |
| Health claims | Linking exposure to individual illness, or presenting proximity as dose. | The claims store allows observation and association levels only. Templates never use the words "causes", "safe" or "clean". Missing monitors are shown as "no measurement" [plan §8]. |
| Stigma and ranking communities | Calling Khayelitsha or Wallacedene "the most polluted" could stigmatise residents and property. | No rankings or league tables. Show station facts with the official interpretation, quoting the province's own words [10]. Review wording with community organisations. |
| Data licences | WAQI terms forbid redistribution. SAAQIS licence is not stated. OpenAQ licence varies by location. | Use only sources whose licence is known (allowlist). Write to SAAQIS/DFFE and the City for written permission to republish. Cite ACAG and CAMS under CC BY. |
| Low-cost sensor data | Uncalibrated readings may alarm people or be dismissed. | Leave out of the MVP, or show separately with calibration status. |
| Misuse | Property marketing or sites used to argue against social housing. | Aggregate to H3 cells. Publish no house-level points. Set out allowed and disallowed uses in the methods note. |
| Personal data | Very little: facility owners are companies. School and clinic locations are public. | Follow existing POPIA controls. Never publish complainants' identities. |

---

## 8. Experts and reviewers to approach

Organisations and units only. No personal contact details are recorded here.

- **Environmental science and method review**
  - CPUT, Environmental and Occupational Studies, Faculty of Applied Sciences (Cape Town). Authors of the Khayelitsha/Marconi-Beam study [13].
  - SAMRC, Environment and Health research unit (the priority-area report and burden-of-disease work) [5][9]. The unit's web page returned 404, so its exact current name is unverified.
  - University of Pretoria (low-cost sensor work with Clean Air Fund) [35].
  - Wits / SACAQM (sensor calibration) [33].
  - UCT, Centre for Environmental and Occupational Health Research (unverified).
  - North-West University, Atmospheric Chemistry Research Group (unverified).
- **Professional body.** National Association for Clean Air (NACA): more than 500 members, an annual conference held alongside the government Air Quality Lekgotla, and the Clean Air Journal [41]. A good place for peer feedback.
- **Data owners.**
  - City of Cape Town Air Quality Management / Scientific Services.
  - Western Cape DEA&DP Directorate: Air Quality Management.
  - DFFE and SAWS (SAAQIS).
- **Legal and community.**
  - Centre for Environmental Rights (Cape Town office, pollution programme, PAIA resources) [42].
  - groundWork [35].
- **International data.**
  - OpenAQ.
  - ACAG (WashU) for satellite PM2.5 questions [40].
  - CREA (author of the 2025 SA study) [7].

---

## 9. Funding angles

| Funder / programme | Fit | Link | Status |
|---|---|---|---|
| Clean Air Fund (South Africa programme) | Has funded groundWork, SAMRC, University of Pretoria and a Cape Town youth air-data campaign; signed an agreement with DFFE | https://www.cleanairfund.org/where-we-work/south-africa/ | Checked 8 Dec 2026 |
| EPIC Air Quality Fund (University of Chicago) | Funds monitors and "open data to communities" | https://epic.uchicago.edu/area-of-focus/air-quality-fund/ | The 2026 round closed on 30 April. The next round's timing is unverified |
| Breathe Cities (Bloomberg Philanthropies, Clean Air Fund, C40) | South African city is Johannesburg only, so fit is indirect. A possible route for a method later reused in Cape Town | https://breathecities.org/ | Checked 8 Dec 2026 |
| OpenAQ community or partner programmes | Data infrastructure | https://openaq.org | Unverified |

---

## 10. Feasibility against the 5 gates

| Gate | Status | Reason |
|---|---|---|
| **Data** | **Risk** | Station locations and pollutants can be compiled from official reports. Hourly bulk data needs a SAAQIS login or request, and redistribution rights are unclear. The emission licence register and NAEIS were unreachable. ACAG and CAMS are open (CC BY). |
| **Method** | **Risk** | Coverage and proximity methods are simple and well established. Thresholds, data-capture rules and the role of the satellite layer need sign-off from an environmental scientist. No reviewer is lined up yet. |
| **Value** | **Pass** | Official reports confirm the exceedances in low-income areas and that monitoring needs to be prioritised there [10]. No existing public tool combines coverage, sources and sensitive sites for Cape Town. |
| **Safety** | **Risk** | Defamation and stigma risks around named facilities and named neighbourhoods. These can be managed with template claims, official-record-only facility data, no ranking and a right of reply. |
| **Sustainability** | **Risk** | Station metadata changes slowly, so monthly upkeep is light. However, access depends on fragile government portals, and stations keep closing for lack of budget. Estimate about 8–12 hours a month once built (unverified estimate). |

---

## 11. Recommended changes to the MVP and open questions

**Changes**
1. **Make the monitor inventory the first deliverable, with pollutant-specific coverage.** For each pollutant (PM2.5, PM10, NO₂, SO₂), show which areas are measured and which are not. Show stations that have closed (Hout Bay in 2023, Saldanha PM10 in 2018) as part of the gap story.
2. **Replace "proximity burden by ward" with counts around schools, clinics and H3 cells, shown without ranking.** If wards are used, show counts only, never ordered lists.
3. **Facility layer from official licence records only.** Do not resolve facilities from OSM industrial land use in the MVP. OSM can be used as a separate, unnamed "industrial land use" context layer.
4. **Add a clearly labelled ACAG PM2.5 modelled layer** next to station annual means. The plan already treats satellite data as optional; this is a cheap, open layer that adds context.
5. **Use WAQI only for internal cross-checks.** Get data from SAAQIS/OpenAQ and request written reuse permission.
6. **Show the WHO 2021 guideline next to the SA standard** on every chart.
7. **Add separate non-point-source layers:** major roads, the port and the airport (OSM). These are not licensed facilities.

**Open questions**
- Can DFFE or SAWS grant bulk SAAQIS access and permission to republish? If not, what can OpenAQ provide for Cape Town?
- Which pollutants does each City station measure today? We need AQMP 2024 Table 1; the City site was unreachable on the check date.
- Is the City of Cape Town the licensing authority for emission licences inside the metro? Under NEM:AQA section 36, metros are licensing authorities (unverified this round). Does the City publish a licence list, or is a PAIA request needed?
- Was the Astron refinery's licence renewal (applied for January 2024) granted, and on what conditions?
- Are any sensors.AFRICA, PurpleAir or SACAQM sensors active in Cape Town? (unverified)
- What distance thresholds and data-capture rules will the reviewer accept?

---

## 12. Sources

All checked 8 December 2026 unless noted. "(excerpt)" means only a search-engine excerpt was seen.

1. https://ghdx.healthdata.org/node/133004 (excerpt)
2. https://saaqis.environment.gov.za/
3. https://www.ccacoalition.org/resources/south-african-air-quality-information-system-saaqis
4. https://opendataza.gitbook.io/toolkit/open-data-resources/air-quality-data-resources
5. https://doaj.org/article/12b5b6c0a6f0462986b181f1cb95a90e (excerpt)
6. https://www.samrc.ac.za/sites/default/files/attachments/2025-03/Deadly%20Air%20-%20SAMRC%20SAMRC%206%20March%202025.pdf (excerpt)
7. https://energyandcleanair.org/publication/unmasking-the-toll-of-fine-particle-pollution-in-south-africa
8. https://www.greenpeace.org/static/planet4-africa-stateless/2025/05/9521879f-greanpeace-africa-sa-air-pollution-report_compressed.pdf
9. https://www.samrc.ac.za/sites/default/files/attachments/2026-02/Report%20Air%20Pollution%20in%20SA.pdf
10. https://www.capenature.co.za/uploads/files/SoEOR2024_Air-Quality.pdf
11. https://www.iol.co.za/news/cape-air-dirtier-than-durbans-1839899 (excerpt)
12. https://www.capetown.gov.za/Media-and-news/World%20Environmental%20Health%20Day%20City%20rallies%20support%20for%20even%20cleaner%20air (excerpt; site unreachable)
13. https://digitalknowledge.cput.ac.za/bitstream/11189/9236/1/Assessment_air_pollution_informal_settlements.pdf
14. https://www.gov.za/documents/national-environmental-management-air-quality-act-national-ambient-air-quality-standard-0
15. https://iris.who.int/server/api/core/bitstreams/551b515e-2a32-4e1a-a58c-cdaecd395b19/content (excerpt)
16. https://cer.org.za/virtual-library/judgments/high-courts/groundwork-trust-vukani-environmental-justice-alliance-movement-in-action-v-minister-of-environmental-affairs-others-highveld-priority-area-deadlyair-judgment
17. https://www.ucc.ie/en/youthclimatejustice/caselawdatabase/groundwork-trust--others-v-minister-of-environmental-affairs--others-deadlya.html
18. https://earthjustice.org/press/2022/major-court-victory-for-communities-fighting-air-pollution-in-south-africa
19. https://www.dailymaverick.co.za/article/2025-04-13-highveld-deadly-air-supreme-court-scathing-of-states-regulations-delay/
20. https://srk.com/en/public-documents/astron-cape-town-refinery-ael-renewal (excerpt; 403 on fetch)
21. https://ewn.co.za/2026/06/12/cape-town-residents-report-headaches-burning-eyes-after-astron-refinery-flicker
22. https://ijnet.org/en/story/sensors-aid-coverage-health-and-environmental-issues-cities-across-africa (excerpt)
23. https://www.capetown.gov.za/Media-and-news/Air%20quality%20monitoring%20expanded%20at%20Milnerton%20Lagoon (excerpt; site unreachable)
24. https://odp-cctegis.opendata.arcgis.com/search?q=air%20quality
25. https://www.westerncape.gov.za/eadp/air-quality-management
26. https://aqicn.org/station/country/za/south-africa
27. https://aqicn.org/api/
28. https://docs.openaq.org/resources/locations
29. https://explore.openaq.org/locations/230805
30. https://documents.openaq.org/reports/OpenAQ+Data+Landscape+2024+Sub-Saharan+Africa_EN.pdf
31. https://sensors.africa/
32. https://medium.com/code-for-africa/cfa-partners-with-fibre-network-to-map-deadly-air-pollution-5e95d102a095 (excerpt)
33. https://www.wits.ac.za/news/latest-news/research-news/2026/2026-05/sacaqm-opens-air-sensor-hosting-programme.html
34. https://www.cleanairfund.org/news-item/advancing-clean-air-in-africa/
35. https://www.cleanairfund.org/where-we-work/south-africa/
36. https://breathecities.org/
37. https://resource.capetown.gov.za/documentcentre/Documents/City%20strategies,%20plans%20and%20frameworks/Air_Quality_Management_Plan_2024.pdf (excerpt; download timed out)
38. https://sentiwiki.copernicus.eu/web/s5p-mission
39. https://saaelip.environment.gov.za/SAAELIP/SAAELIP_FACILITY/Client/SNAEL/Pages/PublicApplicationList.aspx (did not load)
40. https://satpm.org/ and https://registry.opendata.aws/surface-pm2-5-v6gl/ (excerpt for AWS)
41. https://www.naca.org.za/
42. https://cer.org.za/programmes/pollution-climate-change
43. https://ads.atmosphere.copernicus.eu/datasets/cams-global-reanalysis-eac4
44. https://dataspace.copernicus.eu/explore-data/data-collections/sentinel-data/sentinel-5p
45. https://epic.uchicago.edu/area-of-focus/air-quality-fund/
46. https://www.samrc.ac.za/sites/default/files/attachments/2022-08/pmexposure.pdf (2005 CPUT report on Cape Town PM stations; historical)
