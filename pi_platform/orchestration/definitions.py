"""Dagster definitions. Assets are generated from the source registry; dbt models follow."""


from pathlib import Path

import dagster as dg
import duckdb
from dagster_dbt import DagsterDbtTranslator, DbtCliResource, DbtProject, dbt_assets, get_asset_key_for_model

from pi_platform.config import REPO_ROOT, warehouse_path
from pi_platform.graph.build import build as build_graph
from pi_platform.pipeline import fetch_source, stage_latest
from pi_platform.registry.loader import load_registry
from pi_platform.registry.schema import SourceSpec

DBT_DIR = REPO_ROOT / "transform"
dbt_project = DbtProject(project_dir=DBT_DIR, profiles_dir=DBT_DIR)
dbt_project.prepare_if_dev()


def _source_assets(spec: SourceSpec) -> list[dg.AssetsDefinition]:
    raw_key = dg.AssetKey(["raw", spec.id])
    staged_key = dg.AssetKey(["staged", spec.id])

    @dg.asset(key=raw_key, group_name="raw", description=f"Raw fetch: {spec.title}",
              metadata={"publisher": spec.publisher, "licence": spec.licence})
    def raw_asset(context: dg.AssetExecutionContext) -> dg.MaterializeResult:
        out = fetch_source(spec)
        m = out.manifest
        context.log.info(f"{spec.id}: {m['rows']} rows, unchanged={m['unchanged']}")
        return dg.MaterializeResult(metadata={
            "manifest": out.manifest_path, "rows": m["rows"], "unchanged": m["unchanged"],
            "mode": m["request"]["params"]["mode"], "content_sha256": m["content_sha256"],
        })

    @dg.asset(key=staged_key, deps=[raw_key], group_name="staged",
              description=f"Staged (typed, checked): {spec.title}")
    def staged_asset(context: dg.AssetExecutionContext) -> dg.MaterializeResult:
        res = stage_latest(spec)
        return dg.MaterializeResult(metadata={
            "path": res.path or "", "rows": res.rows, "run_id": res.run_id, "skipped": res.skipped,
        })

    return [raw_asset, staged_asset]


class Translator(DagsterDbtTranslator):
    def get_asset_key(self, dbt_resource_props):
        if dbt_resource_props["resource_type"] == "source":
            return dg.AssetKey(["staged", dbt_resource_props["name"]])
        return super().get_asset_key(dbt_resource_props)


@dbt_assets(manifest=dbt_project.manifest_path, dagster_dbt_translator=Translator())
def harmonised_dbt(context: dg.AssetExecutionContext, dbt: DbtCliResource):
    yield from dbt.cli(["build"], context=context).stream()


@dg.asset(deps=[get_asset_key_for_model([harmonised_dbt], "harm_gazetteer_place")], group_name="graph",
          description="Knowledge graph: nodes and edges with evidence (01 §5.8)")
def knowledge_graph() -> dg.MaterializeResult:
    with duckdb.connect(warehouse_path()) as con:
        nodes, edges = build_graph(con)
    return dg.MaterializeResult(metadata={"nodes": nodes, "edges": edges})


registry = load_registry()
# A file source with no staging columns feeds a script (e.g. pi_platform.geo.population), not the pipeline.
source_assets = [
    a
    for spec in registry.values()
    if spec.connector != "file_drop" or spec.staging.columns
    for a in _source_assets(spec)
]

schedules = []
for spec in registry.values():
    if spec.fetch.schedule:
        job = dg.define_asset_job(
            f"refresh_{spec.id}",
            selection=dg.AssetSelection.keys(dg.AssetKey(["raw", spec.id])).downstream(),
        )
        schedules.append(dg.ScheduleDefinition(job=job, cron_schedule=spec.fetch.schedule,
                                                execution_timezone="UTC"))

defs = dg.Definitions(
    assets=[*source_assets, harmonised_dbt, knowledge_graph],
    schedules=schedules,
    resources={"dbt": DbtCliResource(project_dir=str(DBT_DIR), profiles_dir=str(Path(DBT_DIR)))},
)
