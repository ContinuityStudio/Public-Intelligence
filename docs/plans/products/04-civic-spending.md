# 04 — Civic Intelligence: Public Spending & Accountability

## 1. Question
Where does public money go, what is it intended to achieve, and what can be established about the public value delivered?

## 2. Sources and connectors

| Source type | Connector | Format | Cadence | Notes |
|---|---|---|---|---|
| Budgets + revised estimates | `pdf_document`, `file_drop` | PDF, XLSX | Annual + mid-year | AI extraction (touchpoint A) for PDF tables |
| Expenditure records | `ckan` / `file_drop` | CSV | Monthly/quarterly | Jurisdiction `TBD` |
| Procurement notices + awards | `ocds` | JSON release packages | Daily | Best case; otherwise scrape tender portal under terms |
| Supplier registry | `file_drop` / API | CSV/API | Monthly | Company registration numbers |
| Beneficial ownership | API where lawful | JSON | Varies | Only where lawfully available (board) |
| Project locations + milestones | `arcgis_rest`, `pdf_document` | GeoJSON, PDF | Quarterly | Often in infrastructure plans |
| Completion records | `pdf_document` | PDF | Irregular | |
| Audit outcomes | `pdf_document` | PDF | Annual | Auditor reports; AI extraction of findings per entity |

## 3. Pipeline

```mermaid
flowchart LR
  B[Budget PDFs] --> AX[AI extraction\nline items + quotes] --> SB[stg_budget_line]
  E[Expenditure CSV] --> SE[stg_expenditure]
  O[OCDS feed] --> SO[stg_ocds_release\nflattened tender/award/contract]
  SU[Supplier registry] --> SS[stg_supplier]
  P[Project data] --> SP[stg_project]
  A[Audit PDFs] --> AA[AI extraction\nfindings per entity] --> SA[stg_audit_finding]

  SB & SE --> H1[h_budget_programme\nprogramme ↔ vote ↔ department]
  SO --> H2[h_contract\nwith CPV code via AI classification]
  SS & SO --> ER[Splink: supplier resolution] --> H3[h_supplier]
  SP --> H4[h_project\ngeocoded]
  H1 & H2 & H3 & H4 & SA --> M1[m_money_trail\nallocation → commitment → payment → delivery]
  M1 --> M2[m_delivery_gap]
  H2 & H3 --> M3[m_award_patterns]
  M1 --> M4[m_spend_by_area]
```

## 4. Core entities

- `budget_programme(programme_id, department_id, fiscal_year, allocated, revised, source_ids)`
- `contract(ocid, tender_id, award_id, buyer_entity_id, supplier_entity_id, value, currency, cpv_code, award_date, procedure_type)`
- `project(project_id, programme_id, geom, planned_start, planned_end, status, budget)`
- `milestone(project_id, milestone, planned_date, reported_date, evidence_ref)`
- `audit_finding(entity_id, fiscal_year, finding_type, amount, quote, doc_id, page)`
- **Money-trail link table** `trail_link(from_type, from_id, to_type, to_id, link_method, confidence)` — links are often not explicit in sources; record how each link was made (shared ID, fuzzy match, manual).

## 5. Analysis

- Allocation vs expenditure vs contracted value by programme and period.
- Planned vs reported implementation per project (delivery gap = milestones overdue, spend without completion evidence).
- Award patterns: supplier concentration per buyer (HHI), repeat awards, single-source share, award-near-threshold counts.
- Spend per area: geocoded project spend per capita by boundary unit.

## 6. AI integration
- **A** Extraction of budget tables and audit findings from PDFs (largest AI workload).
- **C** CPV/UNSPSC classification of tenders from title + description.
- **D** Supplier entity-resolution notes.
- **E** Narrative — strict causal-language blocklist: "corruption", "fraud", "irregular", "inflated" require explanation-level claim with editorial sign-off.

## 7. Cross-product interfaces
- **Publishes:** `capital_spend_by_unit` (to 05 Infrastructure), `sector_spend_by_unit` filtered to health and education (to 07, 09).
- **Consumes:** geography, population, entity registry (public bodies).

## 8. Validation and boundary enforcement
- Board boundary: *an unusual payment, repeated award or delivery gap is a signal, not proof.* Award-pattern outputs are stored as `association` claims and labelled "signal for investigation".
- Sum checks: budget line items sum to programme totals within tolerance; failures logged, not hidden.
- Currency and real-terms adjustment recorded per value (nominal vs CPI-adjusted).
- Supplier personal data: sole proprietors may be natural persons → privacy filter on names where supplier type is individual.

## 9. MVP slice
One government level, one fiscal year, OCDS awards + budget programmes for one department. Output: money-trail view for that department and an award-concentration table. No audit extraction in MVP.

## 10. Open decisions and risks
- Does the jurisdiction publish OCDS? If not, procurement ingestion becomes scraping, with higher maintenance cost (sustainability gate).
- Linking budget programmes to contracts is often impossible from public data. Plan for low link coverage and show it.
- Legal review required before publishing supplier-level patterns.
