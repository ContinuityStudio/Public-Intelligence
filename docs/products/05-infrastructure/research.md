# 05 Infrastructure: product research

**Question:** Where are water, power and sanitation reliable, and where are they not?
**First version:** Cape Town water fault reports since January 2023, shown as reports per 1,000 residents by ward (hex map later), with a 12-month trend and an experimental time-to-close.
**Research date:** 8 December 2026. This report builds on `docs/research/za-data-sources.md` (28 Nov 2026) and `docs/research/cct-service-requests-profile.md` (6 Dec 2026). It checks their claims again and adds to them.
**Method note:** Each claim cites a source in section 12. "Verified" means the page or API was opened on the date given. "(Search only)" means the claim comes from a search result summary and the page itself could not be opened. "(unverified)" means it could not be confirmed. The City of Cape Town website (`capetown.gov.za`, `resource.capetown.gov.za`) did not respond to automated requests during this research, apart from the open-data terms page. The City's ArcGIS services did respond. The web-search budget ran out partway through, so some planned checks (listed in section 11) are still open.

---

## 1. Summary

- **Verdict: go with changes.** The core data is real, open, large and live. On 8 Dec 2026 the City's service-request table held 4,631,715 rows (4,622,191 two days earlier). The method needs four changes before release. (1) Add the informal-settlement water codes, which the current spec leaves out. (2) Put a "reporting intensity" baseline next to every rate. (3) Settle the ward-vintage and population-denominator choice. (4) Get written confirmation of the City's reuse terms.
- **Best data:** the City of Cape Town "Service Requests Jan 2023 to Present" ArcGIS layer (SAP C3 notifications; open API) [1][2]. Supporting it are the City's own **Electricity Supply Authority** boundary layer (City vs Eskom areas) [5] and the **Wards** layer (2026 wards) [6]. DWS Blue/Green/No Drop 2025 reports give the treatment-works and water-loss context [13].
- **Biggest value:** no one publishes ward-level, population-adjusted, reproducible trends of water and sanitation faults for Cape Town. Stats SA reports interruptions only at metro level: 7.8% of Cape Town households in 2025 [19]. EskomSePush (ESP) shows live community outage reports but no long-run, per-capita, method-documented history [25].
- **Biggest risk:** the map shows who reports, not where faults happen. Research from New York and Kansas City shows that lower-income areas under-report [28][29]. A City-commissioned study found that formal areas logged **six times** more water and sanitation complaints than informal settlements, even though informal settlements are hit hardest [27]. A naive map would make the worst-served areas look the most reliable.
- **Electricity is not ready for v1.** C3 "No Power" requests cover only the City's licensed supply area. Eskom supplies an estimated 25–30% of the metro, including Khayelitsha, Delft, Philippi and Mfuleni [26] (search only; exact share unverified). There has been no load-shedding since 16 May 2025 [21]. Eskom's remaining "load reduction" targets areas it links to illegal connections [22], so mapping it risks stigmatising those communities.
- **Sanitation is the natural second step.** In Oct 2025 the largest single fault code was `SEW: Blocked/Overflow` (10,797 requests), more than any water code. There are also separate informal-settlement sanitation codes (`SINF:`, 1,020 requests) [2].
- **Licence gap:** the City's open-data terms name no licence and say nothing explicit about reuse or attribution. They only give data "as is" and let the City change terms without notice [4]. Ask the City for written confirmation before public release.

## 2. The problem in South Africa

**National scale**

- **Water interruptions are common and rising.** In Stats SA's General Household Survey (GHS) 2025, 37.6% of households reported some dysfunction in water supply (interruptions of at least 2 days at a time, or 15 days in total, in the past year). In metros the share was 30.0% [19][18]. BusinessTech's reading of the same survey puts households with *any* interruption at 56.8% [18]. The extended-interruption share was 33.7% in 2024 and 24.3% in 2012 [18] (search only for 2024 and 2012).
- **Wastewater treatment is getting worse.** The Green Drop 2025 report (released 31 Mar 2026) assessed 848 wastewater systems across 144 water services authorities for 2023/24. **47% were in critical condition**, up from 39% in 2022. Only 8% were rated excellent or good, down from 14% [14][15].
- **Drinking water is stable but still at risk.** The Blue Drop 2025 progress assessment (1,006 supply systems) found 61.9% low-risk and 7.9% critical-risk [14]. Full Blue Drop and No Drop reports are due in 2027 [14][17].
- **Nearly half of all water is lost.** No Drop 2025 put national non-revenue water at **47.3%**, unchanged from 47.4% in 2023 [15].
- **Basic access is high but not complete.** In 2025, 84.0% of households had improved sanitation and 90.6% had electricity [20].
- **Power cuts have eased.** By 4 Oct 2026 there had been 504 consecutive days without load-shedding (since 16 May 2025). Eskom's "load reduction" still affected 202,590 customers (2.8% of its customer base), mainly in Gauteng and KwaZulu-Natal, and Eskom aims to end it by March 2027 [21].

**Cape Town**

- **Cape Town does relatively well.** It is the metro least likely to report water interruptions: 7.8% of households in 2025, against 43.9% in eThekwini [19] (Stats SA PDF returned 403; figure from the search excerpt of the PDF, consistent with [18]). In the Western Cape, 93% of drinking-water systems are low-risk and none are critical [15]. The province has the lowest non-revenue water [14].
- **But wastewater is slipping.** Western Cape Green Drop results regressed in 2025 [15].
- **Averages hide inequality.** The City's own C3 data shows about 17–22k water fault reports and about 11–13k sewer reports a month (profile; [2]). The 2021 Columbia SIPA study for the City found informal-settlement residents are the most affected but the least likely to file complaints [27]. In 2014 the Social Justice Coalition and Ndifuna Ukwazi audited communal flush toilets in four Khayelitsha informal settlements. They found the fault-reporting system did not work for those toilets, and the City disputed the findings [38] (search only).
- **Electricity is split between two suppliers.** Supply is divided by Nersa licences between the City and Eskom. Eskom ended talks on transferring its areas to the City in May 2024 [26][48] (search only). Residents in Eskom areas report faults to Eskom, so City data has a blind spot over some of the poorest parts of the metro.

**Why it matters:** a citywide average of "7.8%" or "93% low-risk" can hide areas where faults recur and fixes are slow. Ward-level, population-adjusted evidence lets residents, councillors and journalists ask specific questions without relying on anecdote.

## 3. Who needs it

| User group | Real use case |
|---|---|
| **Residents and residents' associations** | "Is my ward's water less reliable than elsewhere, and is it getting better?" Evidence for a ward committee meeting or a petition. |
| **Ward councillors and ward committees** (118 wards from 2026 [6]) | Track fault trends in their ward between council meetings. Prepare questions for the Water and Sanitation portfolio committee. |
| **Journalists** (GroundUp, Daily Maverick, Cape Argus, community papers) | Check claims of "worsening service" against settled data before reporting. Find recurring hotspots worth covering on the ground. |
| **Civil society and legal NGOs** (e.g. Social Justice Coalition, Ndifuna Ukwazi; see section 8) | Find where reporting is unusually low relative to need. Support social audits and submissions on the IDP and budget. |
| **Researchers** (UCT, UWC, Stellenbosch, CPUT) | Reusable, documented ward-month panels of service faults, joined to Census and population data. |
| **City officials** (Water and Sanitation; Data Science Unit) | An outside, reproducible check on public data. Early warning when data quality drops, e.g. the fall in recorded completion dates from 2025. |
| **Oversight bodies** (DWS regulator, SALGA, provincial COGTA, AGSA) | Context for Blue/Green/No Drop and municipal performance reporting. |

## 4. Existing work

| Project or tool | Who | What it does well | Gap |
|---|---|---|---|
| **ESP (EskomSePush)** Cape Town outage page [25] | WELLWELLWELL (private) | Live, community-reported power and water outages by area, with monthly totals and contact routes for the City and Eskom. Very wide reach. | Counts what app users report. No per-capita figures, no long history, no published method. API licence bars redistribution (section 7) [23]. |
| **City C3 open data** [1][3] | City of Cape Town | Every service request since Jan 2023, open via API. | Raw rows only. No per-capita rates, no ward trends, no bias notes. |
| **City Technical Dispatch Centre / pump-station control room** [44] (search only) | City W&S | Live monitoring of pump stations and reservoirs. | Internal; not public. |
| **W&S Asset Matching and Advanced Zone Management dashboards** [30] | City + Open Cities Lab, funded by UK FCDO | Reconciles SAP and GIS assets; spots pressure-zone anomalies and leaks "weeks sooner". | Internal officials' tools. |
| **DWS IRIS** (Blue/Green/No Drop, My Water, Water Services Performance Dashboard) [13] | Dept. of Water and Sanitation | Regulator scores per treatment system and water services authority. | PDFs and per-system views. Scores treatment works, not household faults. No ward detail. |
| **Stats SA GHS** [19][20] | Stats SA | Survey-based interruption rates, comparable over time. | Metro and province only, once a year. |
| **OurPower** (Johannesburg) [40] (search only) | Independent | Turns Johannesburg Water notices into plain language. | Johannesburg only; notices, not faults. |
| **WaterSePush** [41] (search only) | Community project | Uses AI to extract outage notices into structured data. | Early stage; coverage unverified. |
| **GCRO Quality of Life Survey** [34] | UJ, Wits, Gauteng government | Residents' views of services, every two years. | Gauteng only. |
| **SJC/Ndifuna Ukwazi social audits** [38][39] (search only) | Civil society | Ground truth in informal settlements. | One-off and labour-intensive. |
| **International: NYC / Kansas City 311 research** [28][29] | NYU Marron and CUSP | Methods to estimate under-reporting in complaint data. | US-specific; needs adapting. |

**The gap Public Intelligence can fill:** a public, reproducible, ward-level and population-adjusted record of water (and later sanitation) faults. It would be open about who reports and who does not, with every number traceable to the City's own rows. Nobody found in this research does that for Cape Town.

**Potential partners:** City of Cape Town Water and Sanitation and its Data Science / open-data team (data questions; right of reply); Open Cities Lab (already works with City W&S data [30][31]); OpenUp (civic-data tools; runs the DDISA Fund for digital-democracy CSOs [32]); UCT Future Water Institute (water justice and urban water research [33]); Social Justice Coalition and Ndifuna Ukwazi (informal-settlement ground truth; roles unconfirmed).

## 5. Data sources

| Source | Publisher | URL | Access type | Format | Coverage and update frequency | Licence | Verified? (date) | Quality notes |
|---|---|---|---|---|---|---|---|---|
| Service Requests Jan 2023 to Present (tabular) | City of Cape Town (owner `cctgis`) | [1], [2] | Open API (ArcGIS FeatureServer) | JSON/GeoJSON; CSV export | All C3 notifications since Jan 2023, citywide. Updated continuously; item last modified Oct 2026. 4,631,715 rows on 8 Dec 2026. | CCT open-data terms [4]: no named licence | Yes, 8 Dec 2026 (row count; Oct 2025 grouped by type) | Dates only. Coordinates and completion dates are filled in late. About 6% duplicate IDs. Ward field mixes delimitations. Completion recording fell after 2025. Oct 2025: 98,010 requests, of which `WAT` 12,291, `WMM` 6,308, `SEW` 12,814, `No Power` 8,100, `WINF` 679, `SINF` 1,020. |
| Service Requests Jan 2023 to present (Spatial) | City of Cape Town | [3] | Open API | GeoJSON | Only rows with usable coordinates | As above | Yes (item found), 8 Dec 2026 | Date fields are named differently from the tabular layer. |
| Wards (2026) | City of Cape Town | [6] | Open API | Polygons | Description says 2000–2026 vintages | CCT terms | Yes, 8 Dec 2026 | **The live layer returns only `WARD_YEAR = 2026` (118 wards), despite its description.** The 2021 wards must come from MDB or an older City export. |
| Electricity Supply Authority | City of Cape Town | [5] | Open API | Polygons, `SUPPLY_AUTHORITY` = CCT / Eskom | Last modified 28 Jul 2026 | CCT terms | Yes, 8 Dec 2026 | Key mask: shows where City "No Power" data is blind. |
| Loadshedding Schedule 2018–2025; Load Shedding Blocks | City of Cape Town | [7], [8] | Open API | Table and polygons | City supply area only; to 2025 | CCT terms | Yes (items), 8 Dec 2026 | Schedules show *planned* cuts, not actual outages. Of mostly historical use since May 2025. |
| Electricity voltage dips (to Oct 2026) | City of Cape Town | [9] | Open file (XLSX) | Monthly | 3 distribution areas only (North, South, East) | CCT terms | Yes (item), 8 Dec 2026 | Too coarse for ward analysis; useful as context. |
| Energy Use and Perceptions Survey 2023 | City of Cape Town | [10] | Open file (CSV) | Survey | Unelectrified households in informal settlements | CCT terms | Yes (item), 8 Dec 2026 | Survey design and sample size not checked. |
| Suburb Level Water Billing 2021–Sep 2026 | City of Cape Town | [11] | Open API | Suburb aggregates | Monthly | CCT terms | Yes (item), 8 Dec 2026 | Possible proxy for formal connections per suburb. Excludes unbilled informal supply. |
| Blue / Green / No Drop 2025 and earlier | DWS | [13] | Open file | PDF (national and provincial); web views (My Water, Water Services Performance Dashboard) | Per treatment system / water services authority; full reports irregular (GD 2025 on 31 Mar 2026; full BD/ND 2027) | Not stated (government publication) | Yes, IRIS page, 8 Dec 2026 | Western Cape GD file `GD25 Report_Western Cape_Rev01_29Mar26.pdf`. No municipal-level file; City of Cape Town is inside the provincial reports. |
| General Household Survey 2025 | Stats SA | [19] | Open file (PDF); microdata via DataFirst | Tables | National, provincial, metro; annual (2025 release ~26 May 2026 [20]) | Stats SA terms (not checked) | Partly: PDF returned 403; figures via SAnews [20] and search excerpt | Metro level only. Survey-based, so not affected by complaint bias. Good independent check. |
| Ward-level Small Area Population Estimates 2022 | Stats SA | [46] | Open file (unverified route) | Tables | Ward population, 2021 wards | Stats SA | No; PDF returned 403 on 8 Dec 2026 (listed in earlier research) | Main candidate denominator. Built by raking Census 2022 and 2011. Small cells suppressed. |
| Census 2022 Cape Town profile | City of Cape Town | [42] | Open file (PDF) | Report | Once | CCT | No: site timed out. Search only: 98.3% of households have piped water on site or within 200 m | "Access" is not reliability. |
| WorldPop 100 m population | Univ. of Southampton | [47] | Open file | GeoTIFF | Annual | CC BY 4.0 | From earlier research (28 Nov 2026) | Needed to put population into 2026 wards and H3 cells. |
| ESP outage pages / API | WELLWELLWELL (EskomSePush) | [25], [23], [24] | Registered (paid API; free tier) | JSON | Live; Cape Town power and water community reports | ESP API Licence (eff. 1 Aug 2022) | Yes (licence and Cape Town page), 8 Dec 2026 | **Licence allows only "personal or internal business or research use" and forbids redistribution.** Free tier: non-commercial, home residence only. Not suitable for publication. |
| Eskom load-shedding / load-reduction notices | Eskom; press | [21], [22] | Open (web notices) | HTML/PDF | Irregular | Eskom website terms (not checked) | Partly (SAnews and press), 8 Dec 2026 | Unstructured. Linked to illegal-connection narratives (see section 7). |

## 6. Methods

**State of the art**

- *Under-reporting estimation.* Boxer, Hong, Kontokosta and Neill (Annals of Applied Statistics, 2025) fit a latent-variable model to New York's 311 heating complaints. The model estimates two things separately: how likely a problem is (from building traits) and how likely people are to report it (from population traits). It then flags "less-than-expected" reporting [29]. It needs an independent ground truth, here building inspections.
- *Reporting propensity.* Kontokosta and Hong (2021) joined 311 data with a resident survey and objective street-condition data. They classified neighbourhoods as over- or under-reporting, and found that low-income and minority areas report less despite greater need [28].
- *Small-area rates.* Standard practice is empirical-Bayes or hierarchical Poisson smoothing of rates. Areas are shown in funnel plots (rate against population, with control limits) rather than league tables. This is general epidemiology practice, not checked against a specific source in this research.

**Recommended MVP method (water, Cape Town)**

1. **Unit:** each report is placed in a 2026 ward from its coordinates (`ward_2026_from_point`). Reports without coordinates use the reported ward only after it has been checked against the vintage, and are labelled. H3 res 8 is used only as a secondary view, in settled months with at least 85% coordinate coverage.
2. **Groups:** keep `supply_failure`, `network_leak` and `water_quality` from `question.yaml`. **Add `informal_settlement_water`** (`WINF:` codes, plus `Water Standpipes`, `Standpipe Leak`, `Taps Leaking` and similar). These codes exist in the data (679 `WINF` requests in Oct 2025) but the current spec leaves them out. Leaving them out silently removes informal-settlement faults from the measure. **Correction, 30 Dec 2026:** `Water Standpipes` and `Taps Leaking: Inside / Outside` were checked against the live layer and must stay out. The first is a billing queue and the second is plumbing in council rental homes. `question.yaml` 0.2.0 lists the codes that count.
3. **Rate:** distinct notifications ÷ ward population × 1,000, by month and by 12-month total. Denominator options: (a) Stats SA ward SAPE 2022, which uses 2021 wards and must be moved onto 2026 wards; or (b) WorldPop 2025/26 summed to 2026 wards, then calibrated to the City total. Prefer (b) for 2026 wards and record (a) as a check.
4. **Bias handling (no model in v1, just honest context):**
   - **Reporting-intensity baseline.** For each ward, show all *non-infrastructure* C3 requests per 1,000 (e.g. refuse, billing, street lights) next to the water rate. The ratio "water reports ÷ all reports" separates "this ward reports a lot in general" from "this ward reports water a lot". Label it a proxy.
   - **Coverage flags.** Mark wards that contain informal settlements (source still to be found; see section 11) and Eskom electricity areas [5]. Mark wards whose share of reports with coordinates is low.
   - **Independent anchor.** Show the GHS metro figure (7.8% of households with interruptions in 2025 [19]) as a citywide survey-based check, so readers see that complaint counts are a different thing.
   - **Later (v2):** a latent-variable model in the style of Boxer et al. [29]. It would need a ground truth, such as pressure-zone data from the City, or a household survey run with civil-society partners.
5. **Trend:** last 12 settled months vs the 12 before, at least 3 months after month-end. Show Poisson or empirical-Bayes 90% intervals. Call a change only when the intervals do not overlap and the ward has at least 30 reports in each period (threshold to confirm with the method reviewer).
6. **Time to close:** experimental, whole days only. Report it only for months with at least 90% recorded completion. It is not a performance claim (see the profile).

**Pitfalls**

- A low rate can mean "no faults" or "no reporting". Never colour low rates as "good".
- Duplicate reports of one burst inflate counts. Keep them, but publish the share of reports that repeat another.
- Ward renumbering in 2026: 32% of September 2026 points disagree with their reported ward (profile).
- Channel changes shift volumes. WhatsApp reporting was suspended in mid-2025 and later restored [50] (search only). Mark channel events on trend charts.
- Completion recording fell from about 97% to about 75% after 2025. Do not read this as slower repairs.
- No Drop / Blue Drop scores describe treatment works and systems, not household experience. Show them as context, never combine them into a score.

**Showing uncertainty**

- Use a funnel plot per ward instead of a ranking table.
- Put interval bands on trends and a "provisional" hatch on the last 3 months.
- Use a sequential colour scale with an explicit "low reports — may mean under-reporting" class for wards that are low on both the water rate and the reporting-intensity baseline.
- Suppress cells with fewer than 5 reports (already in the spec).

## 7. Legal, ethical and safety risks

| Risk | Detail | Mitigation (fits principles in `03-evidence-governance-controls.md`) |
|---|---|---|
| **POPIA: location of a home** | Points can fall on a single property, and some free-text fields hold notes ("No water since Wednesday"). | Do not ingest `Notification_type` free text into marts. Publish ward and H3 res-8 aggregates only, with fewer-than-5 suppression. Never show points. Raw data stays in a restricted zone. |
| **POPIA: staff** | `Work_Center` names teams; no staff names were seen. | Do not publish work centres; aggregate by ward only. |
| **Licence and terms (City)** | No named licence. Data given "as is". The City can remove access for "any User who breach any term" and change terms without notice [4]. | Ask the City for written confirmation of reuse and attribution wording. Until then, the licence gate stays "pending" and the publish allowlist blocks the source. |
| **Licence (ESP)** | Bars distribution and sublicensing; free tier is non-commercial and home-only [23]. | Do not use ESP data in published outputs. Contact ESP if a partnership is wanted. |
| **Licence (DWS, Stats SA)** | Government publications; reuse terms not confirmed in this research. | Cite and quote; do not republish whole PDFs. |
| **Ranking communities** | A ward choropleth reads as a league table. | Use funnel plots and "above/within/below expected range" bands rather than ordered lists. No "worst ward" headlines generated by machine. |
| **Inferring wrongdoing** | Eskom says load reduction targets areas with illegal connections and tampering [21][22]. Mapping it suggests those communities are to blame. Slow closure times suggest neglect. | Leave load reduction out of v1. Write no cause statements (pipe age, theft, politics) unless a human reviewer approves them. |
| **Harm through under-reporting** | Informal settlements report about six times less [27] and could be shown as "reliable". | Add the informal-settlement codes and the reporting-intensity baseline. Explain this in plain words on every view. |
| **Political sensitivity** | Local government elections fall around the 2026 ward change. A ward map of faults can be used in campaigns. | Publish method first. Give the City a right of reply before launch. Use a neutral tone. Use the correction pathway (`POST /corrections`). |
| **Safety at sites** | Showing exact asset failures (pump stations, reservoirs) could help vandalism or theft. | Aggregate only; no asset-level layer in v1. |

## 8. Experts and reviewers to approach

- **City of Cape Town Water and Sanitation Directorate**, and the City's open-data / Data Science team (via the open-data portal contact). Questions: the completion-rate drop, settle-time, duplicate IDs, ward vintage switch-over, and reuse terms.
- **UCT Future Water Institute**: method review (water justice, urban water) [33].
- **Open Cities Lab**: has worked inside City W&S data [30][31].
- **NYU Marron Institute / CUSP (Kontokosta group) and NYU Machine Learning for Good Lab**: reporting-bias method [28][29]. Approach through their institutional pages.
- **Social Justice Coalition and Ndifuna Ukwazi**: informal-settlement sanitation experience and social-audit methods [38] (approach through organisation contacts).
- **Dept. of Water and Sanitation, Water Services Regulation (IRIS / Drop programmes)**: interpreting Drop scores [13].
- **Stats SA (GHS team; Census small-area estimates)**: denominator and survey comparison [19][46].
- **DataFirst (UCT)**: Census geography crosswalks [45].
- **Water Research Commission**: research reviewer and funder [35].
- **GCRO**: method lessons from the Quality of Life Survey [34].
- Also worth asking (not checked in this research): UWC (C3 participation research; a UWC thesis studies C3 in Langa (search only)), Stellenbosch University Water Institute, and the CSIR (unverified).

## 9. Funding angles

| Funder / programme | Fit | Link |
|---|---|---|
| **Water Research Commission: RDI Annual Call for Proposals** | Water services research; data methods | https://www.wrc.org.za/ (Research Funding → RDI Annual Call) [35] |
| **RAITH Foundation** | Social justice grants since 2010 (core, emergency, discretionary, institutional development) | https://raith.org.za/ [36] |
| **DG Murray Trust** | Themes "data and technology" and "civil society and public innovation"; has an apply page | https://dgmt.co.za/ [37] |
| **OpenUp DDISA Fund** (launched Mar 2026) | Grants and support for CSOs working on digital democracy | https://openup.org.za/ [32] |
| **UK FCDO** (funded the City–Open Cities Lab water data partnership) | Urban data, municipal water losses | via Open Cities Lab [30] (programme status unverified) |
| Also worth checking (not verified here): Open Society Foundations Africa, Mott Foundation, the National Lotteries Commission | — | (unverified) |

## 10. Feasibility against the 5 gates

| Gate | Status | Reason |
|---|---|---|
| **Data** | **Risk** | Volume, coverage and API access are confirmed (4.63M rows; about 91% have a ward). Open blockers: (1) population denominator; (2) the City's ward layer now holds only 2026 wards, so 2021 wards must come from MDB; (3) the licence is not explicit [4]; (4) coordinates and completion dates arrive late. |
| **Method** | **Risk** | The grouping is sound but must add `WINF` / informal-settlement codes. The reporting-bias baseline needs review. No water-services reviewer has been named yet. |
| **Value** | **Pass (provisional)** | No public, ward-level, per-capita, reproducible fault trend for Cape Town was found. ESP is live but unstructured and cannot be redistributed. GHS is metro-level only. Confirm with users (councillors, journalists) before signing off. |
| **Safety** | **Risk (manageable)** | Aggregation and suppression cover POPIA. The main harm is the under-reporting misread and the ranking effect; mitigations in sections 6–7. Electricity and load reduction are held back. |
| **Upkeep** | **Risk** | The City replaced the layer in Oct 2026. The 4 h/month estimate is plausible with schema checks, but a source change could break it. Pin by item ID [1] and alert on schema change. |

No gate is a fail. Water v1 is feasible. Electricity v1 is not, for now (blind spot in Eskom areas, ESP licence, stigma risk).

## 11. Recommended changes to the MVP and open questions

**Changes**

1. **Add an `informal_settlement_water` group** (`WINF:` codes, standpipe and tap codes) to `question.yaml`, shown separately.
2. **Add a reporting-intensity baseline** (all non-infrastructure C3 requests per 1,000) next to the water rate on every ward view. Add a "low reports may mean under-reporting" legend class.
3. **Use point-derived 2026 wards** as the primary unit. Population comes from WorldPop calibrated to Stats SA totals. Use 2021 wards (MDB) only to read older reported-ward values.
4. **Swap ranking for funnel plots**, and show intervals on trends.
5. **Plan sanitation as v1.1:** `SEW:` (about 12.8k a month) and `SINF:` (about 1k a month) codes, using the same pipeline.
6. **Hold electricity** until there is a partner or source for Eskom-area faults. When built, mask Eskom areas using the City's Supply Authority layer [5] and never compare City and Eskom areas.
7. **Keep Blue/Green/No Drop as context cards** (provincial and system level), not as a ward measure.
8. **Treat the licence as a release blocker** until the City confirms reuse and attribution in writing.
9. **Use the City's planned-maintenance notices as dated events.** The City posts them about once a week, with the area and the hours, for example [24 to 29 January 2026](https://www.capetown.gov.za/media-and-news/planned-water-supply-maintenance-for-24-to-29-january-2026/). They are text pages, not a dataset (checked 30 December 2026).

**Open questions**

- Where can an official City informal-settlements boundary layer be found? None was found on the City's ArcGIS; only third-party copies exist.
- Can Stats SA ward SAPE 2022 be downloaded as data, and under what terms? (The PDF returned 403.)
- What is the exact Eskom supply share of the metro's population? (The 25–30% figure is search only.)
- Will the City explain the post-2025 drop in completion dates and the settle-time?
- Can the City share pressure-zone or planned-outage data to act as ground truth for a v2 under-reporting model?
- Could ESP agree to a research data-sharing arrangement that allows aggregate publication?
- Checks not done because the web-search budget ran out: Municipal Money service-delivery indicators for Cape Town; DWS Water Services Performance Dashboard contents; Open311 and international water-outage maps (e.g. UK, Kenya); Stellenbosch and CSIR water units.

## 12. Sources

1. City of Cape Town, "Service Requests Jan 2023 to Present", ArcGIS item — https://www.arcgis.com/home/item.html?id=da3b6d46845e4671bde500e8de7e1d3e (metadata via https://www.arcgis.com/sharing/rest/content/items/da3b6d46845e4671bde500e8de7e1d3e?f=json; checked 8 Dec 2026)
2. Service requests FeatureServer — https://services6.arcgis.com/nyYfO9SxHU2ChQd9/arcgis/rest/services/schema_jan2023_iso/FeatureServer/0 (count and grouped queries, 8 Dec 2026)
3. City of Cape Town, "Service Requests Jan 2023 to present (Spatial)" — https://www.arcgis.com/home/item.html?id=6e8f77f27ea84763abbc11023561a406
4. City of Cape Town, Terms of use – open data — https://www.capetown.gov.za/General/Terms-of-use-open-data (8 Dec 2026)
5. City of Cape Town, Electricity Supply Authority — https://www.arcgis.com/home/item.html?id=bdd9bc5101134f96a647acb7a8675aa3 ; service https://esapqa.capetown.gov.za/agsext/rest/services/Theme_Based/ODP_SPLIT_1/FeatureServer/3
6. City of Cape Town, Wards — https://www.arcgis.com/home/item.html?id=358f42b351c2451f89e2b38dd6f2668f ; service https://esapqa.capetown.gov.za/agsext/rest/services/Theme_Based/ODP_SPLIT_5/FeatureServer/6
7. City of Cape Town, Loadshedding Schedule 2018 to 2025 — https://www.arcgis.com/home/item.html?id=803dc834b8ed4ff78d39f83d981fe806
8. City of Cape Town, Load Shedding Blocks — https://www.arcgis.com/home/item.html?id=10660842ff274c5f90977dc53e9ff804
9. City of Cape Town, Electricity Voltage dips up to October 2026 — https://www.arcgis.com/home/item.html?id=4032615eb4c0465e9608d6fcca1b9a14
10. City of Cape Town, Energy Use and Perceptions Survey — https://www.arcgis.com/home/item.html?id=57aa634d59c44485a51b0b396f63ff7a
11. City of Cape Town, Suburb Level Water Billing 2021 to September 2026 — https://www.arcgis.com/home/item.html?id=a3e3fda17c1e4ab8b94fa8cf3d2e2328
12. City of Cape Town, Electricity Distribution Capacity — https://www.arcgis.com/home/item.html?id=9da6c1a24d2d4c3ea1a3b997c414d9fc
13. DWS IRIS, Latest results (Blue/Green/No Drop reports and tools) — https://ws.dws.gov.za/IRIS/latestresults.aspx (8 Dec 2026)
14. Mail & Guardian, "SA's water crisis deepens: nearly half of wastewater systems critical", 31 Mar 2026 — https://mg.co.za/the-green-guardian/2026-03-31-sa-s-water-crisis-deepens-nearly-half-of-wastewater-systems-critical/
15. PMG, "Green, Blue and No Drop Reports 2025: Ministry briefing", 9 Jun 2026 — https://pmg.org.za/committee-meeting/43264/
16. PMG presentation, GD/BD/ND overall findings, 9 Jun 2026 — https://static.pmg.org.za/260609_GD_BD_ND_overall_findings_PC_9_June_26.pdf (search only)
17. SA Government, "Water and Sanitation crowns Steve Tshwete Local Municipality as 2025 Green Drop Champions" — https://www.gov.za/news/media-statements/water-and-sanitation-crowns-steve-tshwete-local-municipality-2025-green-drop (search only)
18. BusinessTech, "Situation critical for South Africa", 20 Jun 2026 — https://businesstech.co.za/news/government/863772/situation-critical-for-south-africa-2/
19. Stats SA, General Household Survey 2025 (P0318) — https://www.statssa.gov.za/publications/P0318/P03182025.pdf (403 on fetch; figures from search excerpt)
20. SAnews, "Stats SA: household access to basic services improves over 23 years", 26 May 2026 — https://www.sanews.gov.za/south-africa/stats-sa-household-access-basic-services-improves-over-23-years
21. SAnews, "No load shedding in over 500 days, says Eskom", 4 Oct 2026 — https://www.sanews.gov.za/node/84735
22. The Citizen, "Cape Town load reduction: Here are areas to face darkness", 6 Jan 2026 — https://www.citizen.co.za/news/south-africa/cape-town-load-reduction-here-are-areas-to-face-darkness
23. EskomSePush, License Agreement (effective 1 Aug 2022) — https://esp.info/license-agreement
24. EskomSePush API subscription — https://eskomsepush.gumroad.com/l/api (search only)
25. ESP, City of Cape Town outages page — https://www.esp.info/za/western-cape/city-of-cape-town
26. City of Cape Town, "How it works: City and Eskom electricity supply areas" — https://www.capetown.gov.za/Media-and-news/How%20it%20works:%20City%20and%20Eskom%20electricity%20supply%20areas (search only; site timed out)
27. Columbia SIPA Capstone for City of Cape Town, "Evaluation of Feedback Mechanisms to Improve Water and Sanitation Service Delivery in Informal Settlements in Cape Town", 26 Apr 2021 — https://www.sipa.columbia.edu/sites/default/files/migrated/downloads/Columbia%2520SIPA%2520Capstone.pdf
28. Kontokosta & Hong (2021), "Bias in smart city governance…", Sustainable Cities and Society 64:102503 — https://marroninstitute.nyu.edu/papers/bias-in-smart-city-governance-how-socio-spatial-disparities-in-311-complaint-behavior-impact-the-fairness-of-data-driven-decisions
29. Boxer, Hong, Kontokosta & Neill (2025), "Estimating reporting bias in 311 complaint data", Annals of Applied Statistics 19(2):1691–1713, doi:10.1214/24-AOAS2003 — https://cs.nyu.edu/~neill/papers/AOAS2003.pdf
30. Open Cities Lab, "Connecting water data to support more proactive infrastructure management in Cape Town" (case study) — https://www.opencitieslab.org/wp-content/uploads/Case-Study-Water-and-Sanitation-City-of-Cape-Town-compressed.pdf
31. Open Cities Lab — https://www.opencitieslab.org/
32. OpenUp — https://openup.org.za/
33. UCT Future Water Institute — https://futurewater.uct.ac.za/
34. Gauteng City-Region Observatory — https://www.gcro.ac.za/
35. Water Research Commission — https://www.wrc.org.za/
36. RAITH Foundation — https://raith.org.za/
37. DG Murray Trust — https://dgmt.co.za/
38. Social Justice Coalition / Ndifuna Ukwazi social audit report (2014), via Heinrich Böll Stiftung — https://za.boell.org/sites/default/files/uploads/2014/12/social-audit-report-final.pdf (search only)
39. Rossouw, "True, reliable and valid? Data and community experience in the case of the janitorial service social audit", UCT — https://open.uct.ac.za/items/f3b74e8c-538e-483e-bd39-426433ea9f43 (search only)
40. OurPower, Johannesburg water outages — https://ourpower.co.za/water-outages/jhb-water (search only)
41. WaterSePush — https://watersepush.vercel.app/ (search only)
42. City of Cape Town, 2022 Census Cape Town profile — https://resource.capetown.gov.za/documentcentre/Documents/City%20research%20reports%20and%20review/2022_Census_Cape_Town_profile.pdf (search only; site timed out)
43. City of Cape Town, "City logging nearly 115 000 service requests per month" — https://www.capetown.gov.za/Media-and-news/City%20logging%20nearly%20115%20000%20service%20requests%20per%20month (search only; site timed out)
44. City of Cape Town, "Cape Town launches digital hub for live tracking of water and sanitation infrastructure performance" — https://www.capetown.gov.za/Media-and-news/Cape%20Town%20launches%20digital%20hub%20for%20live%20tracking%20of%20water%20and%20sanitation%20infrastructure%20performance (search only)
45. DataFirst, Census 2022 catalogue — https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/1131 (from earlier research)
46. Stats SA, Ward statistical product technical note (Nov 2025) — https://www.statssa.gov.za/wp-content/uploads/2025/11/Ward-statistical-product-technical-note.pdf (403 on 8 Dec 2026; from earlier research)
47. WorldPop South Africa 100 m — https://hub.worldpop.org/doi/10.5258/SOTON/WP00246 (from earlier research)
48. News24, "Eskom backs out of talks to transfer supply areas to Cape Town", 14 May 2024 — https://www.news24.com/fin24/climate_future/energy/eskom-backs-out-of-talks-to-transfer-supply-areas-to-cape-town-20240514 (search only)
49. Stats SA, GHS 2024 (P0318) — https://www.statssa.gov.za/publications/P0318/P03182024.pdf (search only)
50. City of Cape Town, "Good news: WhatsApp is back for water and electricity fault reporting and service requests" — https://www.capetown.gov.za/Media-and-news/Good%20news%20WhatsApp%20is%20back%20for%20water%20and%20electricity%20fault%20reporting%20and%20service%20requests (search only)
