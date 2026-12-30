# 00 — System Architecture

Builder's view: what runs, where data moves, what each layer owns. §1.1 sketches the search flow only as far as the system needs it; screen design lives elsewhere.

## 1. The board's model, mapped to systems

The board defines the intelligence model as:

`QUESTION → SOURCES → REFINEMENT → RELATIONSHIPS → ANALYSIS → INTERPRETATION → PUBLIC UNDERSTANDING`

Each stage becomes a system layer:

| Board stage | System layer | Owner | Main technology |
|---|---|---|---|
| Question | User search query → place, topic, time, intent; question registry + feasibility gate record per topic pack | Platform (search), each topic pack (gates) | Claude API for query interpretation; YAML in repo, reviewed by PR |
| Sources | Source registry + connectors; candidate source store for sources found during searches | Platform | Python connectors, Dagster sensors/schedules, Postgres |
| Refinement | Raw zone → staged zone | Platform (mechanics) + topic pack (rules) | Object storage, Parquet, dbt, Pandera |
| Relationships | Harmonised zone: geography, time, entities; gazetteer, topic taxonomy and knowledge graph | Platform utilities, topic pack decisions | PostGIS, H3, Splink, crosswalk tables, Postgres graph tables |
| Analysis | Domain marts + indicator contracts | Topic pack | dbt models, Python notebooks promoted to assets |
| Interpretation | Claims store + AI narrative layer | Platform (store), topic pack (claims) | Postgres, Claude API with grounding checks |
| Public understanding | Serving: search, result pages with audience lenses, API, tiles, exports | Platform | FastAPI, static web pages, vector tiles |

The board says the model is *investigative, not linear*. In the system that means: every layer can be re-run from the raw zone, and every claim keeps a pointer back to the exact source records and transform versions. Going "back to earlier assumptions" is a re-materialisation, not a manual rebuild.

**Learn stage (ARCH-04, decided 30 December 2026).** The manifesto adds a last step: what an intervention changed should feed back into the question. This is part of the model, after Phase 1. It adds no new layer. Interventions become graph nodes linked to claims from before and after them (`01` §5.8), under the rules in `03` §10.1.

### 1.1 Search-first entry point

Decided 19 Dec 2026 ([#37](https://github.com/ContinuityStudio/Public-Intelligence/issues/37)).

People do not start from a product or a dataset. They start with a question in a search box, such as *"water in Khayelitsha"*. The platform resolves the question to a place, a topic and a time range, then assembles verified evidence from one shared, connected information layer. Maps, charts, reports and source lists are views over that layer, not separate products.

> Don't make people search for datasets. Give them a way to investigate the questions that matter.

```mermaid
flowchart TD
    Q["User query<br/>'water in Khayelitsha'"] --> P["Query interpretation (AI)<br/>place + topic + time + intent"]
    P --> G["Gazetteer + topic taxonomy<br/>resolve names and aliases to graph nodes"]
    G --> W["Graph walk<br/>from Place and Topic nodes outward"]
    W --> V["Verified layer<br/>indicators, claims, sources"]
    W --> C["Candidate sources<br/>found, not yet verified"]
    V --> R["Result page<br/>shown through the chosen audience lens"]
    C --> R
    R --> N["Follow-up questions<br/>narrow place, topic or time"]
    N --> P
    C --> VQ["Verification queue"]
    VQ -->|approved| V
```

Steps:

1. **Interpret.** An LLM turns free text into structure: place, topic, time range and intent (overview, trend, comparison, money). See `02` touchpoint G.
2. **Resolve.** The gazetteer maps place names and aliases to graph nodes (suburb → ward → municipality). The topic taxonomy maps words to topics and indicators. See `01` §5.6–5.7.
3. **Walk.** Retrieval starts at the resolved Place and Topic nodes and follows graph edges to indicators, claims, datasets and documents. See `01` §5.8.
4. **Assemble.** Verified evidence forms the main result. Candidate sources appear in a separate panel, labelled *found, not yet verified*. See `01` §1.1 and `03` §7.
5. **Present.** The chosen audience lens shapes layout and language, never facts. See `03` §8.
6. **Narrow.** Follow-up suggestions move from broad to specific.

If a query falls outside coverage, the result is a **not covered yet** page (`03` §6.2), not an empty list.

What this changes, and what it does not:

| Unchanged | Changed |
|---|---|
| Raw → staged → harmonised → marts, with row lineage | Products are no longer user-facing. Their plans become **topic packs** (`docs/products/README.md`) |
| Claims trace back to exact source records and transform versions | New concept layer: gazetteer, topic taxonomy, knowledge graph |
| Feasibility gates per question | Gates decide which topic × place combinations count as covered |
| AI never invents evidence | AI also interprets queries and walks the graph; it still writes nothing that a claim does not support |
| Pilot locked to the City of Cape Town | Phase 1 is a Cape Town coverage seed of 3–5 topics, not a single product (`99`) |

## 2. Layered architecture

```mermaid
flowchart TB
  subgraph SRC[External sources]
    A1[Open data portals\nCKAN / Socrata / ArcGIS REST]
    A2[Standards feeds\nOCDS, GTFS, OpenAQ]
    A3[Documents\nPDF budgets, audits, curricula]
    A4[Web listings\njob ads, prices]
    A5[Reference data\nboundaries, census, OSM]
  end

  subgraph ING[Ingestion — platform]
    R[Source registry\nsources.yaml]
    C[Connectors]
    O[Dagster orchestration\nschedules + sensors]
  end

  subgraph LAKE[Storage zones]
    Z0[(raw — immutable\nobject storage + fetch manifest)]
    Z1[(staged — typed Parquet\nper source)]
    Z2[(harmonised — shared dims\ngeo, time, entities)]
    Z3[(domain marts\nper product)]
  end

  subgraph SHARED[Shared services]
    G[Geo service\nboundaries, H3, crosswalks]
    T[Travel-time service\nrouting + GTFS]
    E[Entity resolution\nSplink]
    P[Provenance + lineage\nOpenLineage]
    V[Validation\ndbt tests + Pandera]
    PR[Privacy filter\nsmall-cell suppression]
    GZ[Gazetteer + topic taxonomy]
  end

  subgraph KGL[Knowledge layer]
    KG[(Knowledge graph\nPostgres nodes + edges)]
    CS[(Candidate sources\nfound, not yet verified)]
    VQ[Verification queue]
  end

  subgraph AI[AI layer]
    X[Document extraction]
    K[Classification + taxonomy mapping]
    N[Grounded narrative]
    QI[Query interpretation]
    Q[Question agent\ngraph walk + semantic layer]
    SD[Source discovery]
  end

  subgraph EVD[Evidence layer]
    CL[(Claims store\nobservation / association / explanation\n+ epistemic status)]
    RV[Review queue]
  end

  subgraph SRV[Serving]
    SR[Search API\nresult pages + audience lenses]
    API[FastAPI]
    TL[Vector tiles]
    EX[Exports + method sheets]
    WEB[Web app]
  end

  SRC --> C
  R --> C
  O --> C
  C --> Z0 --> Z1 --> Z2 --> Z3
  A3 -. PDFs .-> X --> Z1
  Z1 --> K --> Z2
  G & T & E --> Z2
  V -.checks.-> Z1 & Z2 & Z3
  P -.lineage.-> Z0 & Z1 & Z2 & Z3
  Z3 --> CL
  CL --> N --> RV --> CL
  Z3 --> PR --> API & TL & EX
  CL --> API
  Z2 & Z3 & CL --> KG
  GZ --> KG
  WEB -- query --> SR --> QI --> Q
  Q -- walk --> KG
  QI -. no verified match .-> SD --> CS
  CS --> VQ -. approved, added to registry .-> R
  KG & CS --> SR
  Q --> API
  API & TL & EX & SR --> WEB
```

## 3. Storage zones

| Zone | Content | Format | Mutability | Retention |
|---|---|---|---|---|
| `raw` | Bytes exactly as fetched + fetch manifest (URL, timestamp, HTTP status, headers, sha256, licence snapshot) | Original file in object storage, path `raw/{source_id}/{fetch_ts}/{sha256}.{ext}` | Write-once | Forever (subject to licence) |
| `staged` | One typed table per source release; columns renamed to snake_case, types cast, no semantic change | Parquet / GeoParquet | Rebuildable from `raw` | Last N releases |
| `harmonised` | Shared dimensions joined: geography keys, period keys, entity IDs; source disagreements recorded | Parquet + Postgres/PostGIS | Rebuildable | Versioned |
| `domain` | Product marts and indicator tables | Postgres/PostGIS (serving) + Parquet (analysis) | Rebuildable, versioned by release tag | Every published release kept |
| `claims` | Findings with evidence links and epistemic status | Postgres | Append-only with supersession | Forever |
| `graph` | Knowledge graph nodes and edges, built from harmonised rows, marts, claims and curated records | Postgres | Rebuildable, except curated nodes and edges, which are versioned in the repo | Versioned with releases |
| `candidates` | Sources found during searches, with content snapshots, request counts and review status | Postgres + object storage for snapshots | Append-only status history | Forever, including rejected records |

Rule from board section 13: **preserve the original record and its meaning.** `staged` must never drop source columns, only add typed copies.

## 4. Recommended stack

| Concern | Choice | Reason |
|---|---|---|
| Language | Python 3.12 | Geo, data and ML libraries |
| Orchestration | Dagster | Asset-based model gives lineage per table; partitions per source release; sensors for new files |
| Transformation | dbt-core (dbt-duckdb for lake, dbt-postgres for serving) | SQL transforms as versioned, tested code |
| Analytical engine | DuckDB + spatial extension | Fast local and CI runs over Parquet |
| Serving DB | Postgres 16 + PostGIS + pgvector | Geo queries, API backing store, embeddings for retrieval |
| Object storage | S3-compatible (MinIO local, cloud bucket in prod) | Raw zone |
| Validation | dbt tests + Pandera (Python) | Schema and value checks at each zone |
| Entity resolution | Splink | Probabilistic matching with explainable match weights |
| Geo | GeoPandas, Shapely, H3, PostGIS | Boundaries, grids, spatial joins |
| Routing | r5py (multimodal with GTFS) or OSRM/Valhalla (road only) | Travel-time matrices for access products |
| Lineage | OpenLineage events from Dagster + own `transform_run` table | Every output row traceable |
| AI | Claude API (default `claude-opus-5-5`) via Anthropic Python SDK | Extraction, classification, narrative, question agent — see `02` |
| Embeddings | Open-source embedding model, stored in pgvector | Claude API has no embedding endpoint |
| Knowledge graph | Node and edge tables in Postgres, or the Apache AGE extension | Sits next to PostGIS and the claims store. Move to a dedicated graph database only if graph queries become a measured bottleneck |
| Search | Query interpretation (Claude API) + gazetteer lookup + graph walk; Postgres full-text and pgvector as fallback | Structured retrieval first, loose text matching second |
| API | FastAPI | Typed, OpenAPI docs for researcher users |
| Tiles | Martin or pg_tileserv (dynamic), PMTiles (static releases) | Map serving |
| Web | Astro static site with small scripts; MapLibre GL only when a reader asks for a street map | Works on slow phones and with JavaScript off (PLT-26) |
| CI | GitHub Actions: dbt build on sample data, Pandera checks, AI eval suite | Regression gates |

## 5. Repository layout

```
public-intelligence/
  platform/
    connectors/          # one module per connector type (ckan, socrata, arcgis, ocds, gtfs, openaq, pdf, web)
    registry/            # source registry schema + loader
    storage/             # raw-zone writer, manifest, hashing
    geo/                 # boundary registry, crosswalks, H3, areal interpolation
    routing/             # travel-time matrices
    entities/            # Splink configs, entity registry
    provenance/          # lineage tables, OpenLineage emitter
    validation/          # shared Pandera schemas, check helpers
    privacy/             # suppression, k-anonymity, location coarsening
    claims/              # claims-store models and API
    gazetteer/           # place names, aliases, place hierarchy
    taxonomy/            # topic taxonomy built from topic packs
    graph/               # knowledge-graph schema, builders, walk queries
    candidates/          # candidate source store and verification queue
  ai/
    extraction/          # PDF → structured records with source spans
    classification/      # taxonomy coding (CPV/UNSPSC, ESCO, etc.)
    narrative/           # grounded explanation generation + validators
    query/               # query interpretation: free text → place, topic, time, intent
    discovery/           # source discovery for queries with no verified match
    agent/               # question agent: graph walk + semantic layer
    evals/               # golden sets per domain, CI eval runner
  domains/               # one folder per topic pack (folder names kept from the product plans)
    civic/  infrastructure/  housing/  healthcare/  economic/
    education/  food/  social_vulnerability/  clearskies/  curriculum/
      question.yaml      # question + feasibility gate record
      sources.yaml       # domain sources (references platform registry)
      dbt/               # domain dbt project
      assets.py          # Dagster assets
      indicators.yaml    # published indicator contracts
      methods.md         # method documentation published with outputs
  serving/
    api/  tiles/  exports/
  apps/web/
  docs/
    architecture/  products/  tasks/  research/  templates/
```

## 6. Cross-topic connections

Since the search-first decision (§1.1), users no longer see products. The numbered product plans below are **topic packs**: the domain questions, indicators, sources and caveats for one topic. The build-time rules in this section still apply between topic packs. The knowledge graph (`01` §5.8) sits on top of these contracts and links their outputs for search; it does not replace them.

Topic packs connect through **published indicator contracts**, never by reading each other's internal tables. A contract is a versioned gold table plus metadata: unit of analysis, geography vintage, period, definition, confidence field, licence.

```mermaid
flowchart LR
  subgraph FOUND[Shared dimensions]
    GEO[Geography + boundary vintages]
    POP[Population estimates]
    TRV[Travel-time matrices]
    ENT[Entity registry\nagencies, facilities, schools, suppliers, employers]
  end

  CIV[04 Municipal spending]
  INF[05 Infrastructure]
  HOU[06 Housing]
  HEA[07 Healthcare access]
  ECO[08 Economic opportunity]
  EDU[09 Education equity]
  FOO[10 Food access]
  SVI[11 Social vulnerability]
  CSK[12 ClearSkies]
  CUR[18 Curriculum & labour market]

  FOUND --> CIV & INF & HOU & HEA & ECO & EDU & FOO & CSK & CUR
  CIV -- capital spend by project location --> INF
  CIV -- education / health spend --> EDU & HEA
  INF -- service reliability index --> SVI
  INF -- water/sanitation service status --> CSK
  HOU -- affordability pressure --> SVI
  HEA -- travel time to care --> SVI
  HEA -- sensitive sites (clinics) --> CSK
  EDU -- school locations, capacity --> CSK
  EDU -- programme catalogue --> CUR
  ECO -- job access index --> SVI
  ECO <-- labour-market indicators --> CUR
  FOO -- basket affordability --> SVI
  CSK -- exposure indicators --> SVI
```

Rules:
- **Social Vulnerability (11) is a pure consumer.** It owns no raw sources of its own except where no other product covers a domain.
- **No cycles at build time.** Dagster asset graph must stay acyclic. `ECO ↔ CUR` is two separate contracts, each built from its own inputs.
- **Contract versions are pinned** by consumers. A producer can publish v2 without breaking v1 consumers.
- Board section 12: products "connect without collapsing into one another". The contract boundary enforces that.

## 7. Environments

| Env | Data | Purpose |
|---|---|---|
| `local` | Sample extracts committed under `tests/fixtures` | Dev, dbt build in seconds |
| `ci` | Same fixtures + AI golden sets | Tests, evals, contract checks |
| `staging` | Full data, private | Domain review, method review |
| `prod` | Full data, published releases only | Public serving |

Publishing is a release action: a tagged domain release copies marts to serving, regenerates tiles and exports, freezes claim versions and rebuilds the generated part of the knowledge graph.

## 8. Open questions (search-first)

1. **Name.** "Intelligence" carries state-security associations in South Africa. Test the name with community organisations and municipal staff.
2. **Verification capacity.** *Decided 30 December 2026* (SEED-06): checklist, reviewers and target times are in `03` §7.1.
3. **Live fetch limits.** *Decided 30 December 2026* (SEED-05): policy in `02` §3 H, domains in `pi_platform/candidates/allowlist.yaml`.
4. **Graph build.** How much of the graph is generated from the harmonised zone and marts, and how much is curated by hand (institutions, responsibilities)?
5. **Lens default.** Is there a default audience lens, or must users pick one first?
6. **Gazetteer authority.** *Decided 30 December 2026* (SEED-04): the City's Official Suburb layer. See `01` §5.6.
7. **Search evaluation.** A gold set of Cape Town queries with expected place, topic and evidence is needed before launch (`02` §6).
