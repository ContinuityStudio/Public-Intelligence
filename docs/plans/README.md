# Public Intelligence — Technical Plans

Source: FigJam board "continuum-project-board" → section *PUBLIC INTELLIGENCE / Research Manifesto* (21 Nov 2026), plus section 18.

The board mixes two kinds of content. These plans separate them:

| Board section | Kind | Plan file |
|---|---|---|
| 01 Problem space, 02 Product thesis, 03 Intelligence model | Framing | [00-system-architecture.md](00-system-architecture.md) |
| 13 Shared data foundation | Platform | [01-shared-data-foundation.md](01-shared-data-foundation.md) |
| (implied by 03, 14, 15) | Platform | [02-ai-integration.md](02-ai-integration.md) |
| 14 Evidence, 15 Ethics, 16 Public value, 17 Feasibility gates | Platform controls | [03-evidence-governance-controls.md](03-evidence-governance-controls.md) |
| 04 Civic intelligence | Product | [products/04-civic-spending.md](products/04-civic-spending.md) |
| 05 Infrastructure intelligence | Product | [products/05-infrastructure.md](products/05-infrastructure.md) |
| 06 Housing intelligence | Product | [products/06-housing.md](products/06-housing.md) |
| 07 Healthcare equity | Product | [products/07-healthcare-access.md](products/07-healthcare-access.md) |
| 08 Economic opportunity | Product | [products/08-economic-opportunity.md](products/08-economic-opportunity.md) |
| 09 Education equity | Product | [products/09-education-equity.md](products/09-education-equity.md) |
| 10 Food access | Product | [products/10-food-access.md](products/10-food-access.md) |
| 11 Social vulnerability | Product (consumer of others) | [products/11-social-vulnerability.md](products/11-social-vulnerability.md) |
| 12 ClearSkies | Product (first-class) | [products/12-clearskies.md](products/12-clearskies.md) |
| 18 Curriculum & labour-market | Product (Education sub-module) | [products/18-curriculum-labour-market.md](products/18-curriculum-labour-market.md) |
| — | Data pipeline (South Africa): fetch, clean, transform, store | [04-data-pipeline-za.md](04-data-pipeline-za.md) |
| — | Source research (South Africa) | [../research/za-data-sources.md](../research/za-data-sources.md) |
| — | Cape Town service-request data profile | [../research/cct-service-requests-profile.md](../research/cct-service-requests-profile.md) |
| 05 first slice | Question + gates file | [../../domains/infrastructure/question.yaml](../../domains/infrastructure/question.yaml) |
| — | Sequencing | [99-build-roadmap.md](99-build-roadmap.md) |
| — | Contributor blueprints (template, 05, platform) | [../blueprints/TEMPLATE.md](../blueprints/TEMPLATE.md), [../../domains/infrastructure/BLUEPRINT.md](../../domains/infrastructure/BLUEPRINT.md), [../../pi_platform/BLUEPRINT.md](../../pi_platform/BLUEPRINT.md) |

## Reading order

1. `00` — the whole system on one page, layer by layer.
2. `01` — what every product reuses (ingestion, raw store, provenance, geo, entity resolution).
3. `02` — where AI sits in the pipeline, and where it is not allowed.
4. `03` — evidence model, governance checks and feasibility gates as code, not as policy text.
5. Product plans — each one uses the same template so they can be compared.
6. `99` — build order and the first vertical slice.

## Product plan template

Every product file has the same sections:

1. Question (from the board)
2. Sources and connectors
3. Pipeline: raw → staged → harmonised → domain marts
4. Core entities and data model
5. Analysis methods
6. AI integration points
7. Cross-product interfaces (consumes / publishes)
8. Validation and boundary enforcement
9. MVP slice
10. Open decisions and risks

## Jurisdiction

**South Africa** (decided 28 Nov 2026). First metro: **City of Cape Town** (confirmed 6 Dec 2026). First vertical slice: **05 Infrastructure** (decided 6 Dec 2026; replaces ClearSkies, which moves to second). Product plans written before this decision still mark local sources as `TBD`; the concrete sources are in `../research/za-data-sources.md`.
