# Topic packs

Since 19 Dec 2026 ([#37](https://github.com/ContinuityStudio/Public-Intelligence/issues/37)), Public Intelligence is **search-first**. People start with a question, such as *"water in Khayelitsha"*, and the platform assembles verified evidence from one connected information layer. See [`00-system-architecture.md` §1.1](../architecture/00-system-architecture.md#11-search-first-entry-point).

The folders here were written as separate products. They are no longer user-facing products. Each one is now a **topic pack**: the domain knowledge one topic needs.

| A topic pack provides | Used by |
|---|---|
| Domain questions and users | Feasibility gates (`domains/<x>/question.yaml`) |
| Indicators and their definitions | Indicator contracts, topic taxonomy (`01` §5.7) |
| Sources, licences and caveats | Source registry, methods pages |
| Entities and relationships | Knowledge graph schema (`01` §5.8) |
| Words people use for the topic | Topic taxonomy synonyms, query interpretation eval set (`02` §6) |

A topic shows as **covered** in search only when it meets the coverage bar in [`03` §6.1](../architecture/03-evidence-governance-controls.md#61-coverage-bar).

## What stays the same

- Each folder keeps its `plan.md` and `research.md`. The research and planning remain valid.
- Folder names and numbers are unchanged, so existing links and work-package IDs (for example `INF-11`) still work.
- Build-time rules between topic packs (indicator contracts, no cycles, pinned versions) are unchanged ([`00` §6](../architecture/00-system-architecture.md#6-cross-topic-connections)).

## What changes

- Read "product" in these plans as "topic pack". "MVP" means the topic pack meets the coverage bar and joins search.
- Screens described in a plan are views over the shared layer, not a separate app.
- Phase 1 seeds Cape Town coverage with 3–5 topics, with water as the anchor ([`99`](../architecture/99-build-roadmap.md)).

| Folder | Topic |
|---|---|
| [04-civic-spending](04-civic-spending/plan.md) | Municipal and public spending |
| [05-infrastructure](05-infrastructure/plan.md) | Water and sanitation (Phase 1 anchor) |
| [06-housing](06-housing/plan.md) | Housing affordability |
| [07-healthcare-access](07-healthcare-access/plan.md) | Access to healthcare |
| [08-economic-opportunity](08-economic-opportunity/plan.md) | Jobs and economic opportunity |
| [09-education-equity](09-education-equity/plan.md) | School resources and need |
| [10-food-access](10-food-access/plan.md) | Food access and affordability |
| [11-social-vulnerability](11-social-vulnerability/plan.md) | Overlapping disadvantage (reads other topic packs) |
| [12-clearskies](12-clearskies/plan.md) | Air quality and environmental exposure |
| [18-curriculum-labour-market](18-curriculum-labour-market/plan.md) | Curriculum and labour-market fit |
| [19-electricity](19-electricity/research.md) | Electricity supply faults (scoping note only) |
