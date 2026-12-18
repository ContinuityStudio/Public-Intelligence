# 00 — System Architecture

Builder's view: what runs, where data moves, what each layer owns. Not the user-facing product flow.

## 1. The board's model, mapped to systems

The board defines the intelligence model as:

`QUESTION → SOURCES → REFINEMENT → RELATIONSHIPS → ANALYSIS → INTERPRETATION → PUBLIC UNDERSTANDING`

Each stage becomes a system layer:

| Board stage | System layer | Owner | Main technology |
|---|---|---|---|
| Question | Question registry + feasibility gate record | Each product | YAML in repo, reviewed by PR |
| Sources | Source registry + connectors | Platform | Python connectors, Dagster sensors/schedules |
| Refinement | Raw zone → staged zone | Platform (mechanics) + product (rules) | Object storage, Parquet, dbt, Pandera |
| Relationships | Harmonised zone: geography, time, entities | Platform utilities, product decisions | PostGIS, H3, Splink, crosswalk tables |
| Analysis | Domain marts + indicator contracts | Product | dbt models, Python notebooks promoted to assets |
| Interpretation | Claims store + AI narrative layer | Platform (store), product (claims) | Postgres, Claude API with grounding checks |
| Public understanding | Serving: API, tiles, exports, web app | Platform | FastAPI, vector tiles, MapLibre web app |

The board says the model is *investigative, not linear*. In the system that means: every layer can be re-run from the raw zone, and every claim keeps a pointer back to the exact source records and transform versions. Going "back to earlier assumptions" is a re-materialisation, not a manual rebuild.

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
  end

  subgraph AI[AI layer]
    X[Document extraction]
    K[Classification + taxonomy mapping]
    N[Grounded narrative]
    Q[Question agent over semantic layer]
  end

  subgraph EVD[Evidence layer]
    CL[(Claims store\nobservation / association / explanation)]
    RV[Review queue]
  end

  subgraph SRV[Serving]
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
  Q --> API
  API & TL & EX --> WEB
```

## 3. Storage zones

| Zone | Content | Format | Mutability | Retention |
|---|---|---|---|---|
| `raw` | Bytes exactly as fetched + fetch manifest (URL, timestamp, HTTP status, headers, sha256, licence snapshot) | Original file in object storage, path `raw/{source_id}/{fetch_ts}/{sha256}.{ext}` | Write-once | Forever (subject to licence) |
| `staged` | One typed table per source release; columns renamed to snake_case, types cast, no semantic change | Parquet / GeoParquet | Rebuildable from `raw` | Last N releases |
| `harmonised` | Shared dimensions joined: geography keys, period keys, entity IDs; source disagreements recorded | Parquet + Postgres/PostGIS | Rebuildable | Versioned |
| `domain` | Product marts and indicator tables | Postgres/PostGIS (serving) + Parquet (analysis) | Rebuildable, versioned by release tag | Every published release kept |
| `claims` | Findings with evidence links | Postgres | Append-only with supersession | Forever |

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
| API | FastAPI | Typed, OpenAPI docs for researcher users |
| Tiles | Martin or pg_tileserv (dynamic), PMTiles (static releases) | Map serving |
| Web | MapLibre GL + React | Open map stack |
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
  ai/
    extraction/          # PDF → structured records with source spans
    classification/      # taxonomy coding (CPV/UNSPSC, ESCO, etc.)
    narrative/           # grounded explanation generation + validators
    agent/               # question agent over semantic layer
    evals/               # golden sets per domain, CI eval runner
  domains/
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

## 6. Cross-product connections

Products connect through **published indicator contracts**, never by reading each other's internal tables. A contract is a versioned gold table plus metadata: unit of analysis, geography vintage, period, definition, confidence field, licence.

```mermaid
flowchart LR
  subgraph FOUND[Shared dimensions]
    GEO[Geography + boundary vintages]
    POP[Population estimates]
    TRV[Travel-time matrices]
    ENT[Entity registry\nagencies, facilities, schools, suppliers, employers]
  end

  CIV[04 Civic spending]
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

Publishing is a release action: a tagged domain release copies marts to serving, regenerates tiles and exports, and freezes claim versions.
