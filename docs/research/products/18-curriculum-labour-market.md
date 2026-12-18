# 18 — Curriculum & labour market: research report

Product question: *Does what universities teach match what employers want?*
First version on the board: 1 Computer Science degree × 1 career path × 4 quarters of job ads → skills gap matrix.
Research date: 8 December 2026. All "verified" dates below are 8 Dec 2026 unless stated.
Scope note: the shared web-search budget ran out near the end of this research. A few items (mostly funders and some expert bodies) could not be checked. They are marked "(unverified)".

---

## 1. Summary

- **Verdict: go with changes.** The idea is useful and can be built, but the job-ad side cannot be built as planned. You cannot legally scrape the big South African job boards for this, and Adzuna's free API key is for evaluation only. Its search results also return only a snippet of each ad, not the full text.
- **Best curriculum data:** SAQA qualification records, which are declared "public property", carry exit-level outcomes and only ask that SAQA be credited. Add to these the official 2026 university handbooks (UCT's 2026 Science handbook was downloaded and checked). The handbook descriptions are short. They give topics, credits, NQF level and assessment weights, but not detailed learning outcomes.
- **Best labour-demand data:**
  - A licensed Adzuna feed (paid academic plan or written agreement).
  - The weekly DPSA Public Service Vacancy Circulars (public sector only).
  - DHET's official Occupations in High Demand list and the OFO occupation codes, used as context.
  - Skills taxonomy: ESCO v1.2.1 (free reuse with credit) and O*NET (CC BY 4.0).
- **Biggest value:** students, lecturers and curriculum committees get a checkable, quote-backed view of which skills employers ask for and where the degree teaches them. Graduate unemployment was 12.4% in Q2 2026, and the ICT sector reports both unfilled vacancies and unemployed graduates.
- **Biggest risk:** getting job ads legally, with full text, for four quarters in a row. A second risk is a university reading a "gap matrix" as a public ranking or attack.
- **Method:** use a language model to pull out skills and tie each one to a quoted line, then map it to ESCO by retrieving candidates and having the model choose with a stated reason. Report the share of ads that mention each skill, with uncertainty ranges. Do not produce a single "match score".
- **Recommended changes:**
  - Start collecting job ads now under a licence, going forward in time. You cannot assume four quarters of past ads are available.
  - Bring in one university department as a partner, used by them for self-assessment, before anything is published.
  - Use SAQA exit-level outcomes plus handbook text for the curriculum side.
  - Treat public-sector circulars as a separate, clearly labelled stream.

## 2. The problem in South Africa

| Indicator | Figure | Period | Source |
|---|---|---|---|
| Official unemployment rate | 33.7% (8.6 million unemployed) | Q3 2026 | Stats SA QLFS via SAnews, 10 Nov 2026 [1] |
| Youth unemployment (15–34) | 47.3% | Q3 2026 | Stats SA QLFS via SAnews [1] |
| Graduate unemployment rate | 12.4% (vs 39.2% for those without matric) | Q2 2026 | NYDA statement on QLFS Q2 2026, 12 Aug 2026 [2] |
| Graduate unemployment, trend | 8.7% (Q4 2024) → 11.7% (Q1 2025) → 12.2% (Q2 2025) → 10.3% (Q4 2025) | 2024–2025 | Stats SA QLFS presentations [3][4]; Q4 2025 figure via NBI summary [5] |
| Youth (15–24) not in employment, education or training (NEET) | 36.4% | Q2 2026 | NYDA [2] |
| ESSA registered work seekers / registered opportunities / placements | 1,114,581 / 268,210 / 116,044 | Apr 2025–Mar 2026 (subject to AG audit) | Parliamentary reply NW3092, 26 Jun 2026 [6] |
| Vacancies captured by Dept of Employment and Labour | 36,336 (2024/25), down from 66,029 in 2016/17 | 2004/05–2024/25 | Parliamentary reply NW2467, 29 May 2026 [7] |
| ICT hard-to-fill vacancies | Software developer had the most hard-to-fill vacancies in an earlier MICT SETA Sector Skills Plan (2,434), as reported by Wits/JCSE. A 2022 study counted 1,435. | Pre-2022 and 2022 | Wits JCSE reporting [8][9] |
| ICT employers recruiting abroad | Rose from 38% to over 50%; difficulty recruiting rose from 20% to 35% | 2022 | JCSE–IITPSA ICT Skills Survey 2022 [9] |

What this means:
- **The "ICT skills paradox".** Employers say they cannot fill ICT posts while ICT graduates stay unemployed. Wits research has named this [10], and TechCentral commentary calls it a shortage of "work-ready" talent rather than of talent [11].
- **Government signals.** Software developer appears on the Home Affairs Critical Skills List of 2 February 2022 (Gazette 45860, revised August 2022) [12][13]. DHET's 2024 National List of Occupations in High Demand was gazetted on 16 April 2024 (Gazette 50510), and the next edition was planned for 2026 [14][15]. I found no published 2026 list as of 8 Dec 2026 (unverified whether one is in press).
- **Gap in public evidence.** The question is studied at sector level by SETA plans and surveys. Nobody publishes, at module level and with quotes to check, which employer-requested skills a given degree covers.

## 3. Who needs it

| User group | Concrete use case |
|---|---|
| Students and prospective students (and career advisers) | "If I want to become a backend developer, which skills do adverts ask for, and which modules cover them?" Choice of electives and side projects. |
| Lecturers, heads of department, curriculum committees | Evidence for programme review cycles. They can check outcome-to-skill mappings and flag errors. This is the self-assessment use the product plan recommends first. |
| University careers services and work-integrated-learning (WIL) offices | Target bootcamps, short courses or placements at the skills that ads ask for but the degree does not cover. |
| SETAs (MICT SETA) and DHET skills planners | A check against Sector Skills Plan surveys and the Occupations in High Demand list, with an advert-based demand signal per skill rather than per occupation. |
| Youth employment intermediaries (Harambee / SA Youth, NYDA) | Translate graduate profiles into employer language. Find short "bridging" skill sets. |
| Journalists and researchers | A checkable dataset on graduate–employer mismatch, with method notes on job-ad bias. |
| Employers and professional bodies (IITPSA) | See how often wish-list requirements (for example, "3 years' experience" for junior roles) appear. This supports better ads and better entry-level hiring. |

## 4. Existing work

### South Africa

| Project | What it does well | Gap relative to this product | Partner potential |
|---|---|---|---|
| **LMI Research Programme** (DHET + DPRU at UCT, funded by the National Skills Fund; Phase 1 was LMIP with HSRC, 2012) [16][17] | Official skills-planning research: Occupations in High Demand, critical skills, PSET monitoring, SETA sector briefs | Occupation-level, not module-level. The "about" page does not mention online job-ad data [16]. | **High.** DPRU is in Cape Town and an ideal method reviewer. |
| **DHET Occupations in High Demand list** (2024, 5th edition) and technical report by DNA Economics [14][18] | Official demand signal by OFO code | Biennial; no skills detail; no curriculum link | Context layer |
| **Dept of Employment and Labour "Job Opportunities and Unemployment" report series** [7][19] | Long vacancy series by occupation and industry. Some editions used online and newspaper adverts (unverified for current editions). | Annual, aggregate, not skill-level | Data request |
| **National Labour Market Information System** (DEL, ILO, Stats SA, launched Sept 2024) [20] | Official labour market data platform | Page content could not be loaded. Contents unverified. | Possible future source |
| **Harambee / SA Youth** [21] | 4.7 m work-seekers supported; 3,500+ employer partners; publishes youth labour insights | Entry-level focus; data not open | **High** for user research and possible aggregate opportunity data |
| **University of Pretoria master's study** [22] | Used 78,783 unique online adverts (2019–2020) against HEMIS supply data and found field and level mismatch | One-off; not public tool | Method precedent |
| **SAJHE study of data-analytics competencies from online job listings** [23] | Peer-reviewed SA example of advert-based competency analysis | One discipline, one-off | Method precedent |
| **JCSE–IITPSA ICT Skills Survey** (Wits) [9] | Long-running employer and practitioner survey (12th edition in 2022) | Survey-based; no 2024/25 edition found | **High.** JCSE/IITPSA are natural reviewers. |
| **OfferZen State of the Developer Nation** (2025 edition, 3,400+ developers) [24] | Detailed developer-side data on tools, pay and job moves | Commercial; developer self-report | Context; possible data partner |
| **Pnet Job Market Trends** and **CareerJunction Employment Insights** reports [25][26] | Regular public summaries from platform data (for example, Pnet: ~54% of adverts required a degree, but only 36% of applicants met that) | Aggregates only; platform-biased | Possible aggregate-data partners |
| **Edupstairs "National Skills Intelligence Explorer"** [27] | Third-party browsing of OFO 2021 codes linked to SAQA qualifications | Not official; flags its own verification limits | Shows demand for this kind of tool |

### International

| Project | What it does well | Relevance |
|---|---|---|
| **Cedefop Skills-OVATE** with Eurostat Web Intelligence Hub [28][29] | Online-ad pipeline with cleaning, dedup, ESCO/O*NET skill coding and ISCO occupation coding. Updated quarterly. It drops unstable portals to keep series comparable and openly states representativeness bias. | **Best model for method and caveats** |
| **Nesta `ojd_daps_skills`** (UK, open source) [30] | Python library that extracts skill phrases and maps them to ESCO or Lightcast | Usable baseline; MIT-style open code (licence not re-checked) |
| **ACM/IEEE-CS/AAAI CS2023 curriculum guidelines** [31][32] | International reference for undergraduate CS: knowledge areas plus a competency model (Software, Systems, Applications) | Curriculum-side taxonomy that lecturers will recognise |
| **Lightcast (formerly Burning Glass/Emsi)** [33][34] | Large commercial skills taxonomy and ad database | Taxonomy API now contract-based; see §5 |
| **O*NET** (US) [35] | Open occupation-to-skill/technology profiles | Secondary anchor |

**The gap:** no public South African tool links module-level curriculum text to quoted, deduplicated job-ad requirements, with a source behind every cell.

## 5. Data sources

| Source | Publisher | URL | Access type | Format | Coverage and update frequency | Licence | Verified? (date) | Quality notes |
|---|---|---|---|---|---|---|---|---|
| Adzuna Jobs API | Adzuna | https://developer.adzuna.com/ | Registered API key; paid plans; licence agreement | JSON | Aggregated ads from many boards. South Africa (`za`) was listed in earlier project research but not confirmed on the pages read this session. Has search, historical, histogram, categories and top-companies endpoints. | Terms of service [36]: free tier "for evaluating the API". Personal and academic research permitted; paid plans exist for academic use. Commercial, government or academic *organisations* get a 14-day trial, after which "a licence agreement is required". Must credit Adzuna as source. Must delete data on termination. Must not contact advertisers. | Yes, terms read (8 Dec 2026) | **Search returns only a snippet of the description** [37], so it is not enough on its own for skill extraction. A full-text feed needs a negotiated licence. |
| DPSA Public Service Vacancy Circulars | Dept of Public Service and Administration | https://www.dpsa.gov.za/ (files hosted on gov.za, e.g. Circular 16 of 2026 [38]) | Open download | PDF (some DOCX) | National and provincial public service posts. Weekly except December. | No licence stated on the circulars (unverified). Government works fall under state copyright. Factual reuse with credit is low risk (unverified legal view). | Yes, files exist (8 Dec 2026) | Public sector only. Few software roles. Requirements text is full and formal. Includes contact names and phone numbers, which must be stripped. |
| ESSA (Employment Services of South Africa) | Dept of Employment and Labour | https://essa.labour.gov.za/ (unverified URL) | Restricted; data request | n/a | 268,210 opportunities registered in 2025/26 [6] | n/a | Figures yes (via PMG); data access no | Not open. Researchers have long noted its potential [39]. Request aggregate data via DEL or PAIA. |
| DEL vacancy series | Dept of Employment and Labour | Parliamentary reply [7] | Published report; data on request | PDF | Annual, 2004/05–2024/25; by major occupation group and industry | n/a | Yes (8 Dec 2026) | Aggregate; good for context, no skills |
| Pnet (StepStone) | P-Net (Pty) Ltd | https://www.pnet.co.za/ | Website only | HTML | Large SA job board | Terms (updated Oct 2026) [40]: Pnet keeps all IP "in the data stored on its platform", including "sui generis database rights". Users must not "use, reproduce, distribute" it, "including … public domain information as represented or formatted on the Pnet platform". robots.txt says other robot use "is strictly prohibited". | Yes (8 Dec 2026) | **Do not scrape.** Use only their published trend reports [25] or a data agreement. |
| Careers24 | Media24 | https://www.careers24.com/ | Website only | HTML | Large SA job board | The jobseeker terms I could read had no explicit scraping clause. Recruiter terms not checked. robots.txt blocks many crawlers (including Scrapy) entirely [41]. | Partly (8 Dec 2026) | **Do not scrape.** No permission granted. Ask for a data partnership. |
| LinkedIn | LinkedIn / Microsoft | https://www.linkedin.com/help/linkedin/answer/a1341387 | Website only | n/a | Global | User Agreement s8.2 prohibits crawlers, scrapers and similar tools [42]. A US court found hiQ breached these terms (2022) [43]. | Yes, via LinkedIn help page excerpt (8 Dec 2026) | **Exclude.** |
| SA Youth / Harambee | Harambee Youth Employment Accelerator | https://www.harambee.co.za/ ; https://sayouth.mobi/ | Partnership only | n/a | Entry-level opportunities; 3,500+ employer partners [21] | Platform terms not found. API terms page returned 404. | Partly (8 Dec 2026) | Entry-level bias. Possible aggregate partner, not a scraping target. |
| OFO 2021 (Organising Framework for Occupations) | DHET | Annexure to 2024 OIHD gazette [14] | Open file | PDF | Version 2021. Example: 2021-251201 Software Developer [27]. | Government publication | Code confirmed via third party only (8 Dec 2026). No official machine-readable file found. | Use as occupation key. Build CSV from the gazette and check it against ISCO-08. |
| National List of Occupations in High Demand 2024 | DHET (technical report by LMI/DNA Economics) | https://www.gov.za/documents/notices/2024-national-list-occupations-high-demand-16-apr-2024 ; report [18] | Open file | PDF | Biennial. 2024 edition. 2026 edition planned but not found. | Government publication | Yes (8 Dec 2026) | Size reported as 350 occupations in news coverage (unverified against gazette) |
| Critical Skills List | Dept of Home Affairs | Gazette 45860 (2 Feb 2022); revised 2 Aug 2022 [12][13] | Open file | PDF | Irregular | Government publication | Yes, existence and dates (8 Dec 2026) | Immigration instrument, not a demand measure. Software developer is listed (via secondary sources). |
| SAQA qualification records (NLRD) | SAQA | e.g. https://regqs.saqa.org.za/viewQualification.php?id=118131 | Open (per record) | HTML | All registered NQF qualifications. Example: Stellenbosch BSc Computer Science, ID 118131, NQF 7, nine exit-level outcomes with assessment criteria. | "Public property … only payment … for service and reproduction … illegal to sell … acknowledge SAQA" [44] | Yes (8 Dec 2026) | **Legally the cleanest curriculum text.** Outcomes are programme-level and generic, and may be dated. No bulk export. |
| UCT Faculty of Science Handbook 2026 | University of Cape Town | https://onlinecourses.uct.ac.za/sites/default/files/media/documents/2026-sci-handbook-11-final-web.pdf | Open file | PDF (text layer, created Dec 2025) | Annual | No copyright notice found in extracted text; normal copyright applies (unverified) | Yes, downloaded and parsed (8 Dec 2026) | Each course entry has: NQF credits/level, entry requirements, a short "course outline" paragraph, practical hours and assessment weights (e.g. CSC2001F: tests 20%, practicals 30%, exam 50%). **It names course convenors**, which must be dropped. No formal learning outcomes. |
| Stellenbosch University Yearbook (Science part) | Stellenbosch University | https://www.sun.ac.za/english/Documents/Yearbooks/Current/Science-2025.pdf | Open file | PDF | Annual. 2026 Science part not located (2026 parts are hosted on files.su.ac.za). | Copyright (unverified) | 2025 edition yes, 2026 no (8 Dec 2026) | Department page says module lists are in the yearbook [45] |
| UWC programme pages and faculty calendars | University of the Western Cape | https://www.uwc.ac.za/study/academic-administration/academic-calendar | Open | HTML/PDF | 2026 BSc CS (4-year, code 3023) page exists | Copyright (unverified) | Partly (8 Dec 2026) | Some module pages appear under unrelated school URLs, so check them |
| CPUT Informatics and Design brochure | CPUT | https://issuu.com/cput6/docs/fid_info_communication_tech_0425 | Open (issuu) | Viewer | 2025 brochure; 2026 handbook not found online | Copyright | Partly (8 Dec 2026) | Subject lists only. Ask the faculty for the handbook. |
| ESCO v1.2.1 | European Commission | https://esco.ec.europa.eu/en/use-esco/download | Open download and API | CSV, ODS, TTL; REST API | v1.2.1 updated 10 Dec 2025; 28 languages (unverified count) | Free reuse "for any purpose" under Decision 2011/833/EU. Must acknowledge ESCO and mark modified versions. API software under EUPL 1.2. [46][47] | Yes (8 Dec 2026) | European bias. Strong on general and transversal skills. Weaker on fast-moving tool names. |
| O*NET 30.x / 31.0 | US Dept of Labor / National Center for O*NET Development | https://www.onetcenter.org/database.html | Open download, API | Text, Excel, SQL | Several releases a year | CC BY 4.0; cite exact version [48] | Yes (8 Dec 2026) | US occupations. "Technology skills" list is useful for tool names. |
| Lightcast Open Skills | Lightcast | https://lightcast.io/open-skills | Browse free; API by contract | API | 33,000+ skills (per docs) | FAQ: "API access is now available on a contract basis". Docs still describe a free tier for nonprofits, approval needed, 50 extraction calls/month [33][34]. | Yes, FAQ read (8 Dec 2026); terms conflict | Good tool coverage. Licence too uncertain for the MVP backbone. |
| ACM/IEEE CS2023 | ACM, IEEE-CS, AAAI | https://csed.acm.org/ | Open | PDF/HTML | Released 2024 | Copyright ACM/IEEE (reuse terms unverified) | Yes (8 Dec 2026) | Curriculum-side reference |
| QLFS | Stats SA | https://www.statssa.gov.za/ | Open (tables); microdata via DataFirst | PDF, Excel | Quarterly | Stats SA terms | Figures via secondary official releases; direct PDF downloads were blocked (8 Dec 2026) | Graduate unemployment is national only; no field-of-study breakdown in headline releases |
| HEMIS / CHE VitalStats | DHET / Council on Higher Education | https://che.ac.za/publications/monitoring/vitalstats-public-and-private-higher-education-2023 | Open file | PDF | Annual | n/a | Page exists (8 Dec 2026) | Supply side (graduates by field). CS often grouped with other sciences. |
| MICT SETA Sector Skills Plan | MICT SETA | https://www.mict.org.za/ (unverified) | Open file | PDF | Annual | n/a | **Not verified.** 2025/26 SSP not found. | Hard-to-fill vacancy lists, as earlier editions had |

## 6. Methods

### State of the art
- **Skill extraction from ads.**
  - *Span tagging*: SkillSpan provides ~14.5k sentences with 12.5k expert-annotated skill and knowledge spans; domain-adapted BERT works best [49].
  - *Taxonomy linking as extreme multi-label classification*: Decorte et al. (2023) used an LLM to generate 138k synthetic (ESCO skill, job-ad sentence) pairs covering 99.5% of ESCO, then trained a bi-encoder [50]. Clavié and Soulié (2023) used LLMs as zero-shot ESCO matchers [51].
  - *Open pipelines*: Nesta's `ojd_daps_skills` [30].
  - *Statistical production*: Cedefop/Eurostat use ontologies plus machine learning with dedup and stable-source selection [28][29].
- **Curriculum–job matching.** Most practical systems map both sides to one shared taxonomy (ESCO or an internal one) and compare coverage, rather than comparing raw text similarity. CS2023 offers a curriculum-side competency model that lecturers accept [31].

### Recommended MVP method
1. **Occupation scope.** Use OFO 2021 251201 Software Developer, plus one or two related codes, cross-walked to ISCO-08 and ESCO occupations. Define "junior" by ad title and experience fields.
2. **Labour side.**
   - Licensed full-text ads (see §11), collected weekly going forward.
   - Dedup by near-duplicate text plus employer plus a date window, as the product plan already specifies.
   - The LLM extracts each requirement **with a verbatim quote**, plus required/preferred, years of experience and qualification. Quote check: the string must appear in the ad.
3. **Curriculum side.**
   - UCT handbook course outlines, or the partner university's, plus SAQA exit-level outcomes for the same degree.
   - Extract topics, tools, practical share and assessment weights. **Drop convenor names.**
4. **Mapping.**
   - Embed and retrieve the top-k ESCO candidates, then have the LLM choose with a written reason.
   - Allow "no match", and add local tool names (for example C#/.NET, cloud services) as versioned extensions marked "modified ESCO".
5. **Matrix.**
   - Rows are skills. Columns show (a) share of deduplicated ads mentioning the skill, split into required and preferred, with Wilson 95% intervals; (b) curriculum coverage: absent / mentioned / practised (practical or assessed); (c) the modules involved.
   - Show the quotes behind every cell.
6. **Human review.**
   - A 200-ad golden set and all curriculum mappings are reviewed by one lecturer and one practitioner.
   - Publish precision and recall for extraction, and agreement for mapping.

### Pitfalls (job-ad bias)
- **Representativeness.** Online ads over-represent professional, formal and urban jobs. A Washington State check found Burning Glass caught ~85% of JOLTS openings, with professional jobs over-represented [52]. Cedefop warns that not all openings are advertised online [28]. Informal hiring and graduate programmes recruited on campus are missed.
- **Wish lists.** Ads list more than employers truly need. Experience demands on "junior" ads inflate gaps.
- **Recruiter duplication** and agencies reposting the same ad. **Employer concentration**, where a few big banks or consultancies dominate.
- **Tool-name churn.** Ads name products ("AWS", "React"). Curricula teach concepts ("distributed systems"). Without a concept layer the matrix will show false gaps.
- **Text similarity ≠ competence** (already a board boundary). Handbook outlines under-describe what is taught.
- **Snippet-only feeds** (Adzuna search) under-count skills.
- **Time and place.** Four quarters is a short window. Cape Town-only ads may be too few for junior roles, so report counts.

### Uncertainty
Publish for each cell: n of ads, interval, dedup rate, top-5 employer share, extraction precision from the golden set, and taxonomy version. Never combine the matrix into a single score.

## 7. Legal, ethical and safety risks

| Risk | Detail | Mitigation |
|---|---|---|
| Job-board terms and database rights | Pnet claims copyright and database rights over the content on its platform, including public-domain content as formatted there, and robots.txt bans other robots [40]. Careers24's robots.txt blocks many crawlers [41]. LinkedIn s8.2 bans scraping [42][43]. | No scraping of these sites. Use a licensed API or feed, or written data agreements. Keep a source register entry with the licence for each feed. |
| Adzuna licence scope | The free key is for evaluation only. Organisations get a 14-day trial, then need a licence. Trial data may not be reused "in original format or in aggregation" for ongoing work. Data must be deleted on termination [36]. | Ask Adzuna in writing for a non-profit research licence that allows publishing aggregates and short quotes. Plan for deletion of raw data, keeping only derived aggregates (confirm in the contract). |
| Copyright in handbooks | Handbooks are copyright works. Reproducing them in full is not allowed without permission. Short quotations with credit for research or review are generally allowed under SA fair dealing (Copyright Act 98 of 1978, s12). Not re-verified this session; take legal advice. | Store the full text privately. Publish only short quotes plus links. Ask the partner university for written permission. Use SAQA records (public property, credit SAQA [44]) where possible. |
| POPIA in job ads | Ads and circulars contain recruiter and contact names, emails and phone numbers. Handbooks contain staff names. | Strip personal fields at ingestion (privacy filter). Store only employer name, role, requirements and date. Never publish recruiter details. Align with the ASSAf POPIA research code, as the earlier project research recommends. |
| Ranking and reputational harm | A "gap matrix" naming one university can read as a league table or an accusation. This conflicts with the "no ranking" and "no inferring wrongdoing" principles. | **First release is for institutional self-assessment.** Use institution-neutral wording ("this curriculum text does not mention X"). Do not compare universities. Give a right of reply before any public release. Label the career path as illustrative. |
| Misleading students | Gaps may reflect handbook wording rather than teaching. | Use practice-evidence levels. Add the boundary statement "similarity does not prove competence". Use a corrections route. |
| Employer naming | Showing employer concentration could single out firms. | Publish concentration as shares, with employer names only above a threshold and never tied to criticism. |

## 8. Experts and reviewers to approach

Organisations and units only. No private contact details.
- **DPRU (Development Policy Research Unit), UCT**, which runs the DHET LMI Research Programme: method and labour-economics review [16].
- **DHET Labour Market Intelligence / skills planning directorate**: OFO and OIHD alignment [16][14].
- **UCT Department of Computer Science** (and/or Stellenbosch, UWC Computer Science departments, CPUT Faculty of Informatics and Design): lecturer reviewer and pilot partner.
- **Joburg Centre for Software Engineering (JCSE), Wits** and **IITPSA**: practitioner reviewers; ICT Skills Survey owners [9].
- **MICT SETA research unit**: Sector Skills Plan alignment (unverified contact route).
- **Harambee Youth Employment Accelerator / SA Youth**: user research with young work-seekers [21].
- **SAQA (NLRD team)**: qualification data and outcomes [44].
- **Council on Higher Education (CHE)**: quality-assurance view; HEMIS context.
- **DataFirst, UCT**: microdata and data-sharing governance (named in earlier project research).
- **ESCO Secretariat (European Commission)**: questions about adapting ESCO locally [46].
- **Southern African Computer Lecturers' Association (SACLA)**: lecturer community (unverified; search budget ran out before checking).

## 9. Funding angles

| Funder / programme | Why it fits | Link | Verified? |
|---|---|---|---|
| National Skills Fund (NSF) | Funds the LMI Research Programme; skills-planning mandate [16] | https://www.nsf.gov.za/ | Funding of LMI verified. Site failed to load (certificate error), so funding windows unverified. |
| Mastercard Foundation (South Africa) | Youth employment research (Africa Youth Employment Outlook 2026), UWC scholars programme, digital and tech partners | https://www.mastercardfdn.org/en/where-we-work/south-africa/ | Yes (8 Dec 2026) |
| DG Murray Trust | Goal 3, "young people on pathways to productivity"; describes itself as a strategic investor; has an "Apply for funding" route | https://dgmt.co.za/ | Yes (8 Dec 2026). Open-call status unverified. |
| Jobs Fund (National Treasury) | Job-creation co-funding | https://www.jobsfund.org.za/ | Site timed out. Unverified. |
| MICT SETA discretionary grants / research | Sector skills research | https://www.mict.org.za/ | Unverified |
| Harambee as a co-funding or in-kind partner | Shared mission; data and users | https://www.harambee.co.za/ | Organisation verified; funding role unverified |

## 10. Feasibility against the 5 gates

| Gate | Status | Reason |
|---|---|---|
| **Data** | **Risk** | Curriculum side passes (SAQA public property, official handbooks). Demand side has no legal full-text ad feed yet. Adzuna free tier is evaluation-only and snippet-only. Four quarters of history are not assured, so prospective collection needs about 12 months. |
| **Method** | **Risk** | Strong state of the art (ESCO linking, LLM extraction with quotes). However, ad bias, wish-list inflation and tool-versus-concept mismatch need a golden set and two reviewers. No SA-labelled skills dataset exists. |
| **Value** | **Pass** | Graduate unemployment is 12.4% and the ICT skills paradox is documented. No public module-level, quote-backed tool exists in SA. Clear users: students, departments, Harambee, SETA. |
| **Safety** | **Risk** | POPIA issues are manageable (strip contacts and staff names). The main risk is reputational: a named-university gap matrix can look like ranking. Pass only with the self-assessment-first rule and right of reply. |
| **Sustainability** | **Risk** | Depends on a paid or negotiated ad licence and yearly handbook re-parsing. Taxonomy updates (ESCO, O*NET) are manageable. Source stability is good for SAQA, DPSA and ESCO, but unknown for commercial feeds. |

## 11. Recommended changes to the MVP and open questions

### Changes
1. **Licence first.** This week, contact Adzuna for a non-profit research licence that includes full-text access (or the right to fetch full ads) and the right to publish aggregates and short quotes. In parallel, ask Pnet/StepStone, CareerJunction and Harambee/SA Youth for aggregate or full-text research data agreements. Do not scrape.
2. **Collect forward, not back.** Start weekly collection as soon as one licence is in place. "4 quarters" then means Q1–Q4 2027. Use DEL vacancy series and Pnet/CareerJunction public reports as context until then.
3. **Add DPSA circulars as a separate stream** (open, weekly). Use it to test the extraction pipeline, while being clear that it covers the public sector only.
4. **Partner with one department.** Pick one Cape Town CS department (UCT, SU, UWC or CPUT) that agrees to the self-assessment pilot. Use its handbook plus the SAQA record. No public naming until the department has reviewed it.
5. **Two-layer taxonomy.** ESCO v1.2.1 as the backbone (marked "modified" where extended), with a tool-name layer from O*NET technology skills and CS2023 knowledge areas for the curriculum side. Skip Lightcast until its licence is clear.
6. **Matrix design.** Show share of ads with intervals and the n behind each figure. Separate required from preferred. Coverage levels: absent / mentioned / practised. Quotes behind every cell. No single score. Flag wish-list ads.
7. **Privacy filter at ingestion** for recruiter contacts and staff names. Document source bias per source.
8. **Widen the career path or region if counts are low.** Cape Town junior backend ads may be few. Consider Western Cape or national, with region reported.

### Open questions
- Does Adzuna's `za` index have enough software ads, and will it license full text for non-profit publication? What does it cost?
- Will any SA job board share aggregate skills data or full text under a research agreement?
- Will DHET publish the 2026 Occupations in High Demand list, and in what format?
- Is a machine-readable OFO 2021 file available from DHET or Stats SA?
- Which university department will pilot, and will it allow publication after review?
- Can recruiter-agency duplicates be told apart from real distinct vacancies with Adzuna metadata alone?
- Legal opinion on quoting handbook text and government circulars (fair dealing, state copyright).

## 12. Sources

All accessed 8 December 2026.

1. SAnews, "Unemployment marginally increases in third quarter" (10 Nov 2026): https://www.sanews.gov.za/node/85558
2. NYDA statement on QLFS Q2 (12 Aug 2026): https://www.gov.za/news/media-statements/nyda-notes-serious-concern-latest-quarterly-labour-force-survey-qlfs-q2-12
3. Stats SA, QLFS Q1 2025 presentation: https://www.statssa.gov.za/publications/P0211/Presentation QLFS Q1 2025.pdf
4. Stats SA, QLFS Q2 2025 presentation: https://www.statssa.gov.za/publications/P0211/Presentation QLFS Q2 2025.pdf
5. NBI, Q4 2025 Labour Force Survey summary: https://www.nbi.org.za/wp-content/uploads/2026/02/Q4-2025-Labour-Force-Survey.pdf
6. PMG, Question NW3092 to the Minister of Employment and Labour: https://pmg.org.za/committee-question/38702/
7. PMG, Question NW2467 to the Minister of Employment and Labour: https://pmg.org.za/committee-question/38072/
8. Wits, "SA ICT sector navigates pandemic unscathed but skills gaps remain": https://www.wits.ac.za/news/latest-news/research-news/2021/2021-09/sa-ict-sector-navigates-pandemic-unscathed-but-skills-gaps-remain.html
9. JCSE–IITPSA ICT Skills Survey 2022: https://www.wits.ac.za/media/wits-university/news-and-events/images/documents/2022/2022 JCSE-IITPSA ICT Skills Survey.pdf
10. Wits WIReDSpace thesis on the ICT skills paradox: https://wiredspace.wits.ac.za/items/4535f5f6-2c35-4aa9-bd4e-5a9eb8662e7b
11. TechCentral, "The real reason SA graduates can't get hired into tech jobs": https://techcentral.co.za/the-real-reason-sa-graduates-cant-get-hired-into-tech-jobs/282979/
12. Stellenbosch University copy of Critical Skills List (Gazette 45860): https://www.sun.ac.za/english/human-resources/Documents/Employment-Equity-Diversity/List of Critical Skills.pdf
13. Home Affairs, revised Critical Skills List statement (2 Aug 2022): https://www.gov.za/news/media-statements/home-affairs-revised-critical-skills-list-gazetted-minister-home-affairs-2
14. DHET, 2024 National List of Occupations in High Demand (Gazette 50510): https://www.gov.za/sites/default/files/gcis_document/202404/50510gen2414.pdf
15. gov.za notice page, 2024 list: https://www.gov.za/documents/notices/2024-national-list-occupations-high-demand-16-apr-2024
16. LMI Research Programme, About: https://lmi-research.org.za/about/
17. HSRC, LMIP emerging findings: https://hsrc.ac.za/press-releases/ied/the-labour-market-intelligence-partnership-emerging-findings/
18. LMI, OIHD technical research report 2024: https://lmi-research.org.za/publication/south-africas-national-list-of-oihd-technical-research-report-2024
19. DEL, Job Opportunities and Unemployment report 2012–2013: https://www.gov.za/sites/default/files/gcis_document/201409/joboppreport2013a.pdf
20. Stats SA, LMIS launch article (content not loaded): https://www.statssa.gov.za/?p=17876
21. Harambee home page: https://www.harambee.co.za/
22. University of Pretoria, "Measuring the mismatch": https://www.up.ac.za/news/measuring-mismatch-masters-student-weighs-supply-and-demand-of-skills-sa
23. SAJHE, "Employability competencies needed by data analytics graduates": https://www.journals.ac.za/sajhe/article/view/5915
24. OfferZen, State of the Software Developer Nation: https://www.offerzen.com/reports/software-developer-south-africa
25. Pnet Job Market Trends Report, Feb 2026: https://www.pnet.co.za/wp-content/uploads/2026/03/Pnet-Job-Market-Trends-Report-Feb-2026.pdf
26. CareerJunction Employment Insights Report, Jan 2024: https://www.careerjunction.co.za/contenthub/wp-content/uploads/2024/09/CareerJunction-Employment-Insights-Report_Jan24.pdf
27. Edupstairs, OFO 2021-251201: https://www.edupstairs.org/national-skills-intelligence-explorer/skills-occupation/2021-251201/
28. Cedefop, Skills-OVATE: https://www.cedefop.europa.eu/en/tools/skills-ovate
29. Eurostat Web Intelligence Hub, OJA data: https://cros.ec.europa.eu/wih/oja
30. Nesta, ojd_daps_skills: https://github.com/nestauk/ojd_daps_skills
31. ACM, CS2023 curricular guidelines release: https://www.acm.org/articles/bulletins/2024/june/cs2023-curricular-guidelines
32. CS2023 knowledge areas: https://csed.acm.org/knowledge-areas/
33. Lightcast Open Skills FAQ: https://lightcast.io/open-skills/faqs
34. Lightcast free API access docs: https://docs.lightcast.io/lightcast-api/docs/free-api-access
35. O*NET database: https://onetcenter.org/database.html
36. Adzuna API terms of service: https://developer.adzuna.com/docs/terms_of_service
37. Adzuna search docs: https://developer.adzuna.com/docs/search
38. DPSA Public Service Vacancy Circular 16 of 2026: https://www.gov.za/sites/default/files/PUBLIC%20SERVICE%20VACANCY%20CIRCULAR%2016%20OF%202026_N.pdf
39. HSRC repository, ESSA employer study: https://repository.hsrc.ac.za/handle/20.500.11910/13000
40. Pnet General Terms and Conditions: https://www.pnet.co.za/about-us/general-terms-conditions
41. Careers24 terms and robots.txt: https://www.careers24.com/terms/ ; https://www.careers24.com/robots.txt
42. LinkedIn Help, Prohibited software and extensions: https://www.linkedin.com/help/linkedin/answer/a1341387
43. LinkedIn, court order on hiQ (Nov 2022): https://news.linkedin.com/2022/november/court-order-affirms-linkedin-s-legal-positions-against-hiq-in-da
44. SAQA, Qualification 118131 (Stellenbosch BSc Computer Science): https://regqs.saqa.org.za/viewQualification.php?id=118131
45. Stellenbosch Computer Science, undergraduate programmes and modules: https://www.su.ac.za/en/science/departments/computer-science/undergraduate-programmes-and-modules
46. ESCO FAQ: https://esco.ec.europa.eu/en/about-esco/faq
47. ESCO download: https://esco.ec.europa.eu/en/use-esco/download
48. O*NET database licence: https://www.onetcenter.org/license_db.html
49. Zhang et al., SkillSpan (NAACL 2022): https://aclanthology.org/2022.naacl-main.366
50. Decorte et al., Extreme Multi-Label Skill Extraction Training using LLMs: https://arxiv.org/abs/2307.10778
51. Clavié and Soulié, LLMs as zero-shot ESCO skills matchers: https://arxiv.org/abs/2307.03539
52. Washington State ESD, Burning Glass vs JOLTS: https://esd.wa.gov/media/2046
53. UCT Faculty of Science Handbook 2026: https://onlinecourses.uct.ac.za/sites/default/files/media/documents/2026-sci-handbook-11-final-web.pdf
54. Stellenbosch Science Yearbook 2025: https://www.sun.ac.za/english/Documents/Yearbooks/Current/Science-2025.pdf
55. UWC academic calendar: https://www.uwc.ac.za/study/academic-administration/academic-calendar
56. CPUT Informatics and Design brochure: https://issuu.com/cput6/docs/fid_info_communication_tech_0425
57. CHE VitalStats 2023: https://che.ac.za/publications/monitoring/vitalstats-public-and-private-higher-education-2023
58. Mastercard Foundation, South Africa: https://www.mastercardfdn.org/en/where-we-work/south-africa/
59. DG Murray Trust: https://dgmt.co.za/
