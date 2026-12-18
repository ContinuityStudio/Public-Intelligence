# 09 — Education Equity: Resources & Opportunity

## 1. Question
Do educational resources and opportunities correspond with the needs of learners and communities?

## 2. Sources and connectors

| Source type | Connector | Notes |
|---|---|---|
| School master list + locations | education department `file_drop` | Entity type `school` |
| Enrolment, capacity | annual school survey | |
| Learner-to-teacher ratios | staff establishment data | |
| Infrastructure, connectivity | school infrastructure reports (`pdf_document`) | AI extraction |
| Funding and expenditure | from 04 Civic + school allocation lists | |
| Population growth (school-age) | `census`, projections | |
| Transport access | shared travel-time service | |
| Attendance, outcomes | exam results where responsibly available | Aggregate only |

## 3. Pipeline

```mermaid
flowchart LR
  SM[School list] --> HS[h_school]
  EN[Enrolment survey] --> HE[h_enrolment]
  ST[Staff data] --> HT[h_staffing]
  IR[Infrastructure PDFs] --> AX[AI extraction:\ntoilets, water, electricity, internet] --> HI[h_school_infrastructure]
  FU[Funding] --> HF[h_school_funding]
  POP[school-age population projections] --> MC
  HS & HE --> MC[m_capacity_pressure\nenrolment / capacity, growth]
  HT & HE --> MR[m_resource_ratio]
  HI --> MG[m_infrastructure_gap]
  HF & HE --> MP[m_funding_per_learner]
  TT[Travel time] & HS --> MA[m_school_access]
```

## 4. Core entities
- `school(entity_id, phase, sector, geom, quintile_or_band, source_ids)`
- `school_year(entity_id, year, enrolment, capacity, educators, funding, infra jsonb)`
- `school_access(h3, phase, mode, minutes_to_nearest, seats_within_reach)`

## 5. Analysis
- Capacity pressure and growth mismatch by area.
- Resource distribution: learner-to-educator ratio, funding per learner, by socioeconomic band.
- Infrastructure gaps per school, aggregated by area.
- Seats reachable per school-age child by area.

## 6. AI integration
- **A** Infrastructure report extraction.
- **E** Narrative.

## 7. Cross-product interfaces
- **Publishes:** `school_locations_capacity` (to 12), `programme_catalogue` placeholder for higher education (to 18), `education_resource_index` (to 11).
- **Consumes:** `sector_spend_by_unit` (education) from 04, travel-time, population.

## 8. Validation and boundary enforcement
- Board boundary: *rankings misrepresent performance without context.* No school rankings. Outcome data shown only alongside socioeconomic band and data-quality flags.
- Learner-level data never ingested.

## 9. MVP slice
One district: school list + enrolment + capacity + population projection → capacity-pressure map with growth trend.

## 10. Open decisions and risks
- Capacity definitions differ between sources; record definition per source.
- Outcome data publication is politically sensitive; method gate must include educator review.
