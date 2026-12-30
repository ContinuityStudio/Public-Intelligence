"""raw -> staged. Mechanical changes only: parse, rename, cast, tidy text, add lineage.

Output: {lake}/staged/{source_id}/release={fetch_ts}/part-0.parquet
Failures: {lake}/quarantine/{source_id}/release={fetch_ts}/report.json, and the step raises.
"""

from __future__ import annotations

import csv
import io
import json
import re
import unicodedata
from dataclasses import dataclass
from typing import Any

import fsspec
import pandas as pd
import pandera.errors as pa_errors

from pi_platform.config import lake_url
from pi_platform.connectors.ckan import decode_csv
from pi_platform.connectors.osm import osm_records
from pi_platform.provenance.runs import TransformRun
from pi_platform.registry.schema import SourceSpec
from pi_platform.validation.schemas import SCHEMAS

NULL_TOKENS = {"", "-", "N/A", "n/a", "#N/A", "NULL", "null", "None"}


class StagingFailed(RuntimeError):
    pass


@dataclass
class StageOutcome:
    path: str | None
    rows: int
    run_id: str
    skipped: bool = False
    report: dict[str, Any] | None = None


def snake(name: str) -> str:
    name = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name)
    return re.sub(r"[^0-9a-zA-Z]+", "_", name).strip("_").lower()


def _flat(value: Any) -> Any:
    """Nested values stay whole, as JSON text. Taking them apart is a later step."""
    return json.dumps(value, ensure_ascii=False) if isinstance(value, dict | list) else value


def _records(part_bytes: bytes, ext: str, keep_geometry: bool) -> list[dict[str, Any]]:
    if ext == "csv":
        rows = list(csv.DictReader(io.StringIO(decode_csv(part_bytes))))
        for n, row in enumerate(rows, 1):
            if None in row:
                raise StagingFailed(f"row {n} of the CSV has more values than the header")
        return rows
    if ext not in {"json", "geojson"}:
        raise StagingFailed(f"staging cannot read .{ext} files")
    payload = json.loads(part_bytes)
    if isinstance(payload.get("releases"), list):  # OCDS release package
        return [{k: _flat(v) for k, v in release.items()} for release in payload["releases"]]
    if isinstance(payload.get("result"), dict):  # CKAN datastore page
        return [{k: _flat(v) for k, v in rec.items()} for rec in payload["result"].get("records", [])]
    rows = []
    for feat in payload.get("features", []):
        row = dict(feat.get("attributes") or feat.get("properties") or {})
        if keep_geometry:
            geom = feat.get("geometry")
            row["geometry_geojson"] = json.dumps(geom) if geom is not None else None
        rows.append(row)
    return rows


def _tidy_text(series: pd.Series) -> tuple[pd.Series, int]:
    s = series.astype("string").str.strip()
    s = s.map(lambda v: unicodedata.normalize("NFC", v) if isinstance(v, str) else v)
    mask = s.isin(NULL_TOKENS)
    return s.mask(mask), int(mask.sum())


# Publishers that build a layer with pandas can leak its "no date" value (the smallest 64-bit
# integer, in nanoseconds) as a real date in 1677. It means "missing".
NAT_AS_MS = -9223372036855


def _cast(df: pd.DataFrame, types: dict[str, str]) -> pd.DataFrame:
    for col, typ in types.items():
        if col not in df:
            continue
        if typ == "datetime_ms":
            num = pd.to_numeric(df[col], errors="coerce")
            df[col] = pd.to_datetime(num.mask(num == NAT_AS_MS), unit="ms", utc=True)
            df[col] = df[col].astype("datetime64[ns, UTC]")
        elif typ == "int":
            num = pd.to_numeric(df[col], errors="coerce")
            lossy = num.isna() & df[col].notna()
            if lossy.any():
                df[f"_orig_{col}"] = df[col].astype("string")
            df[col] = num.astype("Int64")
        elif typ == "float":
            num = pd.to_numeric(df[col], errors="coerce").astype(float)
            # 0/0 coordinates mean "missing" in ArcGIS exports.
            if col in {"latitude", "longitude"}:
                num = num.mask(num == 0)
            df[col] = num
        elif typ == "bool":
            df[col] = df[col].astype("boolean")
        else:
            df[col] = df[col].astype("string")
    return df


def stage_manifest(source: SourceSpec, manifest: dict[str, Any], lake: str | None = None) -> StageOutcome:
    lake = lake or lake_url()
    fetch_ts = manifest["fetch_ts"]
    run = TransformRun("staging", source.id, {"fetch_ts": fetch_ts, "manifest_rows": manifest["rows"]})

    if manifest.get("unchanged"):
        run.finish("skipped_unchanged")
        return StageOutcome(None, 0, run.run_id, skipped=True)

    frames = []
    for f in manifest["files"]:
        with fsspec.open(f["path"], "rb") as fh:
            content, ext = fh.read(), f["path"].rsplit(".", 1)[-1]
        if ext == "pbf":
            recs = osm_records(content, source.staging.osm_tags)
        else:
            recs = _records(content, ext, source.staging.keep_geometry)
        part = pd.DataFrame.from_records(recs)
        part["_raw_path"] = f["path"]
        frames.append(part)
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

    rename = {c: source.staging.columns.get(c, snake(c)) for c in df.columns if not c.startswith("_")}
    df = df.rename(columns=rename)

    null_tokens = 0
    for col in df.columns:
        if col.startswith("_") or col == "geometry_geojson":
            continue
        if df[col].dtype == object or pd.api.types.is_string_dtype(df[col]):
            df[col], n = _tidy_text(df[col])
            null_tokens += n
    df = _cast(df, dict(source.staging.types))
    for col in df.columns:
        if (df[col].dtype == object or pd.api.types.is_string_dtype(df[col])) and not col.startswith("_"):
            df[col] = df[col].astype(object).where(df[col].notna(), None)

    df["_source_id"] = source.id
    df["_fetch_ts"] = fetch_ts
    df["_row_num"] = range(len(df))
    df["_staged_run_id"] = run.run_id
    df["_raw_path"] = df["_raw_path"].astype(str)

    report = {"rows": len(df), "null_tokens_normalised": null_tokens, "columns": list(df.columns)}
    schema = SCHEMAS.get(source.id)
    if schema is not None and len(df):
        try:
            schema.validate(df, lazy=True)
        except pa_errors.SchemaErrors as e:
            failures = e.failure_cases.head(50).astype(str).to_dict("records")
            report.update({"status": "quarantined", "failure_cases": failures})
            qpath = f"{lake}/quarantine/{source.id}/release={fetch_ts}/report.json"
            fs, p = fsspec.core.url_to_fs(qpath)
            fs.makedirs(p.rsplit("/", 1)[0], exist_ok=True)
            with fs.open(p, "w") as fh:
                json.dump(report, fh, indent=2)
            run.finish("quarantined", {"report": qpath, "failures": len(e.failure_cases)})
            raise StagingFailed(f"{source.id} release {fetch_ts} quarantined: {qpath}") from e

    out = f"{lake}/staged/{source.id}/release={fetch_ts}/part-0.parquet"
    fs, p = fsspec.core.url_to_fs(out)
    fs.makedirs(p.rsplit("/", 1)[0], exist_ok=True)
    with fs.open(p, "wb") as fh:
        df.to_parquet(fh, index=False)
    run.finish("success", {"rows": len(df), "path": out, "null_tokens": null_tokens})
    return StageOutcome(out, len(df), run.run_id, report=report)
