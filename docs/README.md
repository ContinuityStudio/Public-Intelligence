# Public Intelligence: documentation

Start with the [manifesto](MANIFESTO.md): why Public Intelligence exists and where it aims to go.
It is a statement of vision. Decisions live in `architecture/`.

| Folder | What is in it |
|---|---|
| [`architecture/`](architecture/) | The whole system: architecture, shared data foundation, AI, governance, pipeline, roadmap |
| [`products/`](products/) | Topic packs (formerly products): one folder per topic, each with `plan.md` and `research.md`. See [`products/README.md`](products/README.md) |
| [`research/`](research/) | Research that spans products: South African data sources, source data profiles, the [guide for testing the name](research/name-test-guide.md) |
| [`governance/`](governance/) | Policies of the initiative. The [independence policy](governance/independence.md) is a proposal and not in force |
| [`tasks/`](tasks/) | The project board (`README.md`) and one document per board task, named by task ID |
| [`templates/`](templates/) | Templates for new documents, such as product blueprints |
| [`assets/`](assets/) | Images used by the documentation |

## Technical plans


Source: FigJam board "continuum-project-board" → section *PUBLIC INTELLIGENCE / Research Manifesto* (21 Nov 2026), plus section 18.

The board mixes two kinds of content. These plans separate them:

| Board section | Kind | Plan file |
|---|---|---|
| 01 Problem space, 02 Product thesis, 03 Intelligence model | Framing, including the search-first entry point (§1.1) | [00-system-architecture.md](architecture/00-system-architecture.md) |
| 13 Shared data foundation | Platform | [01-shared-data-foundation.md](architecture/01-shared-data-foundation.md) |
| (implied by 03, 14, 15) | Platform | [02-ai-integration.md](architecture/02-ai-integration.md) |
| 14 Evidence, 15 Ethics, 16 Public value, 17 Feasibility gates | Platform controls | [03-evidence-governance-controls.md](architecture/03-evidence-governance-controls.md) |
| 04 Municipal spending | Product | [products/04-civic-spending/plan.md](products/04-civic-spending/plan.md) |
| 05 Infrastructure intelligence | Product | [products/05-infrastructure/plan.md](products/05-infrastructure/plan.md) |
| 06 Housing intelligence | Product | [products/06-housing/plan.md](products/06-housing/plan.md) |
| 07 Healthcare equity | Product | [products/07-healthcare-access/plan.md](products/07-healthcare-access/plan.md) |
| 08 Economic opportunity | Product | [products/08-economic-opportunity/plan.md](products/08-economic-opportunity/plan.md) |
| 09 Education equity | Product | [products/09-education-equity/plan.md](products/09-education-equity/plan.md) |
| 10 Food access | Product | [products/10-food-access/plan.md](products/10-food-access/plan.md) |
| 11 Social vulnerability | Product (consumer of others) | [products/11-social-vulnerability/plan.md](products/11-social-vulnerability/plan.md) |
| 12 ClearSkies | Product (first-class) | [products/12-clearskies/plan.md](products/12-clearskies/plan.md) |
| 18 Curriculum & labour-market | Product (Education sub-module) | [products/18-curriculum-labour-market/plan.md](products/18-curriculum-labour-market/plan.md) |
| — | Data pipeline (South Africa): fetch, clean, transform, store | [04-data-pipeline-za.md](architecture/04-data-pipeline-za.md) |
| — | Source research (South Africa) | [research/za-data-sources.md](research/za-data-sources.md) |
| — | Cape Town service-request data profile | [research/cct-service-requests-profile.md](research/cct-service-requests-profile.md) |
| 05 first slice | Question + gates file | [domains/infrastructure/question.yaml](../domains/infrastructure/question.yaml) |
| — | Sequencing | [99-build-roadmap.md](architecture/99-build-roadmap.md) |
| — | Contributor blueprints (template, 05, platform) | [templates/blueprint.md](templates/blueprint.md), [domains/infrastructure/BLUEPRINT.md](../domains/infrastructure/BLUEPRINT.md), [pi_platform/BLUEPRINT.md](../pi_platform/BLUEPRINT.md) |

## Reading order

1. `00` — the whole system on one page, layer by layer. Start with §1.1, the search-first entry point.
2. `01` — what every topic reuses (ingestion, raw store, provenance, geo, entity resolution), plus the gazetteer, topic taxonomy, knowledge graph and candidate source store.
3. `02` — where AI sits in the pipeline, and where it is not allowed.
4. `03` — evidence model, epistemic status, coverage, unverified sources, audience lenses and feasibility gates as code, not as policy text.
5. Topic packs (formerly product plans) — each one uses the same template so they can be compared.
6. `99` — build order and Phase 1, the Cape Town coverage seed.

## Topic pack template

Every topic pack plan has the same sections (written when these were products, so some still say "product"):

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

**South Africa** (decided 28 Nov 2026). First metro: **City of Cape Town** (confirmed 6 Dec 2026). First vertical slice: **05 Infrastructure** (decided 6 Dec 2026; replaces ClearSkies, which moves to second). Entry point: **search-first** (decided 19 Dec 2026, [#37](https://github.com/ContinuityStudio/Public-Intelligence/issues/37)); Phase 1 is now a Cape Town coverage seed with water as the anchor topic. Product plans written before this decision still mark local sources as `TBD`; the concrete sources are in [`research/za-data-sources.md`](research/za-data-sources.md).
