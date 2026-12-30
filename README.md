<div align="center">

<img src="docs/assets/banner.svg" alt="Public Intelligence" width="100%">

<br>

**Every number traces back to its source.**<br>
Open tools that turn scattered public data into evidence that residents, journalists and researchers can check for themselves.

<br>

[![CI](https://github.com/ContinuityStudio/Public-Intelligence/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ContinuityStudio/Public-Intelligence/actions/workflows/ci.yml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-2dd4bf.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-38bdf8.svg?logo=python&logoColor=white)](https://www.python.org/)
[![uv](https://img.shields.io/badge/managed%20by-uv-de5fe9.svg)](https://github.com/astral-sh/uv)
[![dbt](https://img.shields.io/badge/dbt-duckdb-ff694b.svg?logo=dbt&logoColor=white)](https://github.com/duckdb/dbt-duckdb)
[![Dagster](https://img.shields.io/badge/orchestrated%20by-Dagster-4f43dd.svg)](https://dagster.io/)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

[**Quick start**](#quick-start) ·
[**Architecture**](#architecture) ·
[**How it works**](#how-it-works) ·
[**Topics**](#topics) ·
[**Contributing**](#contributing) ·
[**Docs**](docs/README.md)

</div>

---

## Why this exists

Public data in South Africa is published, but it is scattered across portals, PDFs and map
services. Each source has its own codes, gaps and quirks. Turning it into a fair answer to a plain
question, such as *"is water in my ward less reliable than elsewhere?"*, takes skills and time most
people do not have.

Public Intelligence does that work in the open:

- **Traceable.** Every row carries lineage back to the exact bytes downloaded, named by SHA-256.
- **Gated.** Nothing is released until it passes five gates: data, method, value, safety and sustainability.
- **Careful.** No individual points, small counts suppressed, and wards shown against an expected
  range. Never a league table.
- **Reproducible.** One command rebuilds everything from raw files. The tests run on fixtures, with
  no network access.

**Search first.** People start with a question, such as *"water in Khayelitsha"*, not with a
dataset or a dashboard. The platform resolves the question to a place, a topic and a time range,
then assembles verified evidence from one connected information layer. Every claim shows whether
it is known, estimated or reported, and gaps are shown as gaps. Sources found along the way that
we have not checked yet are listed separately as *found, not yet verified*, then reviewed so the
next person gets them as verified evidence.

We start with the **City of Cape Town**: a few topics covered in depth, with **water** as the
anchor, then more topics on the same platform. See
[`00-system-architecture.md` §1.1](docs/architecture/00-system-architecture.md#11-search-first-entry-point).

## Quick start

> **Needs:** Python 3.12 and [uv](https://github.com/astral-sh/uv).

```bash
git clone https://github.com/ContinuityStudio/Public-Intelligence.git
cd Public-Intelligence
uv sync

uv run pi registry-check          # validate every registered source
uv run pi run cct_wards_2026      # fetch and stage 2026 ward boundaries
uv run pytest -q                  # full raw -> harmonised run on fixtures
```

<details>
<summary><b>Run the full pipeline against live City of Cape Town data</b></summary>

<br>

```bash
# Bounded backfill (one day). Bounded fetches never move the incremental watermark.
uv run pi run cct_service_requests \
  --where "CreatedOnDT >= TIMESTAMP '2026-09-01 00:00:00' AND CreatedOnDT < TIMESTAMP '2026-09-02 00:00:00'"

# Harmonise with dbt
cd transform && uv run dbt build --profiles-dir . && cd ..

# Report the feasibility gates (add --require-pass to block a release)
uv run pi gates-check

# Open the Dagster UI: asset graph and daily schedule
uv run dagster dev
```

</details>

<details>
<summary><b>Configuration</b></summary>

<br>

All settings come from environment variables.

| Variable | Purpose |
|---|---|
| `PI_RAW_URL` | Where raw files go. Any fsspec URL, for example `s3://pi-raw` (install the `s3` extra). |
| `PI_LAKE_DIR` | Root of the staged Parquet lake. |
| `PI_WAREHOUSE` | Path to the DuckDB warehouse. |
| `PI_USER_AGENT` | User agent sent to source servers. |

</details>

<details>
<summary><b>Use local S3 storage for the raw zone</b></summary>

<br>

The raw zone is a local folder by default. To test against S3 storage, as in production, run
[MinIO](https://min.io) with Docker:

```bash
docker compose up -d --wait

export PI_RAW_URL=s3://pi-raw
export AWS_ENDPOINT_URL=http://localhost:9000
export AWS_ACCESS_KEY_ID=pi-local
export AWS_SECRET_ACCESS_KEY=pi-local-only

uv run --extra s3 pi run cct_wards_2026
```

Open the console at <http://localhost:9001> and sign in with the same key and secret to see the
files. `docker compose down` stops MinIO and keeps the files. Add `-v` to delete them too.

These credentials are for local use only. The ports are bound to your own machine.

</details>

<details>
<summary><b>Run the API</b></summary>

<br>

The API serves the warehouse read-only. Build the warehouse first, then:

```bash
PI_API_PREVIEW=1 uv run uvicorn serving.api.app:create_app --factory
```

Open <http://localhost:8000/docs>. `PI_API_PREVIEW=1` also shows drafts, which have not passed their
gates. Never set it on a public server.

</details>

## Architecture

The platform is built in layers. Each layer is rebuildable from the one before it, so any published
figure can be traced back to the raw bytes it came from. Solid boxes run today; dashed boxes are
planned in [`docs/architecture/00-system-architecture.md`](docs/architecture/00-system-architecture.md).

```mermaid
flowchart LR
    subgraph SRC["1. Public sources"]
        A1["ArcGIS REST<br>City of Cape Town"]
        A2["File drops<br>CSV, XLSX, PDF"]
        A3["Census, OSM,<br>GTFS, OpenAQ"]
    end

    subgraph PLAT["2. Shared platform"]
        REG["Source registry"]
        RAW[("Raw zone<br>write-once")]
        STG[("Staged zone<br>Parquet")]
        HRM[("Harmonised zone<br>DuckDB")]
        REG --> RAW --> STG --> HRM
    end

    subgraph DOM["3. Topic packs"]
        Q["question.yaml<br>question + five gates"]
        MART[("Domain marts<br>indicator contracts")]
    end

    subgraph OUT["4. Public understanding"]
        CLM[("Claims store")]
        KG[("Knowledge graph")]
        SRCH["Search<br>result pages, audience lenses"]
        API["API, tiles, exports"]
        CLM --> KG --> SRCH
        CLM --> API
    end

    SRC --> PLAT
    HRM --> MART
    MART --> GATE{"Gates<br>check"}
    Q --> GATE
    GATE --> CLM
    HRM --> KG

    classDef planned stroke-dasharray: 5 5,color:#64748b
    class A2,A3,MART,CLM,KG,SRCH,API planned
```

**The one rule:** the platform owns mechanics, and topic packs own meaning. Code in `pi_platform/`
never knows what a "water fault" is. That knowledge lives in `domains/` and in each topic pack's dbt
models.

## How it works

One source flows **raw → staged → harmonised**, with lineage on every row.

```mermaid
flowchart LR
    R["Registry<br>YAML per source"] --> F["Fetch<br>arcgis_rest, file_drop"]
    F --> RAW[("Raw<br>exact bytes + manifest")]
    RAW --> S["Stage<br>typed, Pandera-checked"]
    S --> L[("Staged lake<br>Parquet")]
    S -. fails .-> Q[("Quarantine")]
    L --> H["Harmonise<br>dbt-duckdb"]
    H --> W[("Warehouse<br>DuckDB, harm schema")]
    W --> G{"Five gates"}
    G --> P["Release"]
```

A fetch is idempotent. If the source has not changed, only a new manifest is written:

```mermaid
sequenceDiagram
    autonumber
    participant CLI as pi run
    participant Reg as Registry
    participant Src as Source server
    participant Raw as Raw zone
    participant Stg as Staging
    CLI->>Reg: load source spec
    Reg-->>CLI: connector, licence, cadence, watermark
    CLI->>Src: fetch (incremental or bounded --where)
    Src-->>CLI: response bytes
    CLI->>Raw: write bytes as {sha256} + manifest.json
    alt bytes unchanged
        Raw-->>CLI: manifest only, staging skipped
    else new bytes
        CLI->>Stg: rename, type, add lineage, validate
        Stg-->>CLI: staged Parquet or quarantine
    end
```

| Zone | What happens | Where |
|---|---|---|
| **Registry** | Every source is a YAML entry. Not on the list = not fetched. Unknown licence = rejected. | `pi_platform/registry/sources/` |
| **Raw** | Exact bytes as downloaded, named by SHA-256, plus a `manifest.json` receipt. An unchanged refetch writes a manifest only. | `data/raw/{source}/{fetch_ts}/` |
| **Staged** | Renamed, typed, tidied, lineage columns added, Pandera-checked. Failures go to quarantine. | `data/lake/staged/{source}/release={fetch_ts}/` |
| **Harmonised** | Deduplicated, ward codes normalised, 2026 ward from point, H3 res 8, service. | `transform/`, DuckDB schema `harm` |
| **Audit** | One `audit.transform_run` row per staging run and per dbt model. | `data/warehouse.duckdb` |

## Topics

Search covers topics, not separate products. Each topic has a **topic pack**: a plan, a research
brief and, once it is ready for code, a blueprint with work packages you can pick up. The folder
numbers come from when these were planned as products. See
[`docs/products/README.md`](docs/products/README.md).

| Topic pack | The question | Status |
|---|---|---|
| [05 Infrastructure](domains/infrastructure/BLUEPRINT.md) | Is water in my ward less reliable than elsewhere in Cape Town, and how fast are reports closed? | **Building**: raw → harmonised runs. Phase 1 anchor topic |
| [04 Municipal spending](docs/products/04-civic-spending/plan.md) | Where does public money go, and what does it deliver? | Planned |
| [06 Housing](docs/products/06-housing/plan.md) | Where is housing becoming unaffordable, and who faces pressure to move? | Planned |
| [07 Healthcare access](docs/products/07-healthcare-access/plan.md) | Can people realistically reach appropriate healthcare? | Planned |
| [08 Economic opportunity](docs/products/08-economic-opportunity/plan.md) | Are jobs accessible to the people who need them? | Planned |
| [09 Education equity](docs/products/09-education-equity/plan.md) | Do school resources match learners' needs? | Planned |
| [10 Food access](docs/products/10-food-access/plan.md) | Can households reach affordable, nutritious food? | Planned |
| [11 Social vulnerability](docs/products/11-social-vulnerability/plan.md) | Where do disadvantages overlap and compound? | Planned |
| [12 ClearSkies](docs/products/12-clearskies/plan.md) | Who is exposed to environmental harm, and where? | Planned |
| [18 Curriculum and labour market](docs/products/18-curriculum-labour-market/plan.md) | Where does the curriculum meet, or miss, what jobs require? | Planned |

**Registered sources today:** `cct_service_requests` (C3 service requests, daily) and
`cct_wards_2026` (2026 ward boundaries).

Topic packs share their results through **indicator contracts**. Social vulnerability (11) owns no
raw connectors of its own; it reads the contracts the other topic packs publish:

```mermaid
flowchart LR
    P05["05 Infrastructure"] -- service_reliability_index --> P11
    P06["06 Housing"] -- affordability_pressure --> P11
    P07["07 Healthcare"] -- travel_time_to_care --> P11
    P08["08 Economic"] -- job_access_index --> P11
    P09["09 Education"] -- education_resource_index --> P11
    P10["10 Food"] -- food_basket_affordability --> P11
    P12["12 ClearSkies"] -- exposure_indicators --> P11
    P09 --- P18["18 Curriculum and<br>labour market"]
    P11["11 Social vulnerability"]
```

### The five gates

Every topic pack declares its gates in `domains/<topic>/question.yaml`. CI reports them on every
push. Publishing a GitHub release, which deploys to production, is blocked unless all five are
passed and signed.

```mermaid
flowchart LR
    D["Data<br>coverage, licence,<br>denominator"] --> M["Method<br>signed by a<br>domain reviewer"]
    M --> V["Value<br>confirmed with<br>real users"]
    V --> S["Safety<br>suppression,<br>aggregation"]
    S --> U["Sustainability<br>upkeep, schema-change<br>alerts"]
    U --> R(["Release"])
```

## Repository layout

```text
pi_platform/   Shared platform: registry, connectors, storage, staging, validation,
               provenance, gates, orchestration (Dagster), CLI
transform/     dbt project: harmonised models, tests, lineage hooks
domains/       One folder per topic pack. question.yaml holds the question and the five gates
tests/         Fixtures are small real extracts of City of Cape Town open data
docs/
  architecture/  System design, governance, pipeline and roadmap
  products/      Topic packs (formerly products): plan.md and research.md
  research/      Cross-topic research: data sources, source profiles
  tasks/         Project board and one document per board task
  templates/     Templates for new blueprints
```

> [!NOTE]
> The plans call the platform folder `platform/`. In code it is `pi_platform/`, because a package
> named `platform` hides Python's standard-library `platform` module.

## Contributing

Contributions are welcome, whether you write code, know a dataset well, or work in water services
and can review a method.

1. Read the **[contributor guide](CONTRIBUTING.md)**. It takes you from first visit to first merged PR.
2. Pick a card in **Ready** on the **[project board](https://github.com/orgs/ContinuityStudio/projects/1)**.
   Cards labelled `good first issue` are small and well defined. Create your branch from the issue.
3. New topic packs start from the **[blueprint template](docs/templates/blueprint.md)**.

**Most wanted right now:** a maintainer for the infrastructure topic pack, and a water-services expert
to sign the method gate.

## Licence

Code is licensed under the **[Apache License 2.0](LICENSE)**.
Data keeps the licence of its source. See each entry in
[`pi_platform/registry/sources/`](pi_platform/registry/sources).

<div align="center">
<br>
<sub>Built in the open, in South Africa.</sub>
</div>
