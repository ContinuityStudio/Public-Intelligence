"""PLT-13: the ckan and ocds connectors, on made-up responses in the shape the portals return."""

from __future__ import annotations

import json
from datetime import date

import httpx
import pandas as pd
import pytest

from pi_platform.connectors.ckan import CkanConnector
from pi_platform.connectors.ocds import OcdsConnector
from pi_platform.pipeline import fetch_source, stage_latest
from pi_platform.registry.schema import SourceSpec
from pi_platform.staging.stage import StagingFailed
from pi_platform.validation.fields import SchemaChanged

COMMON = {
    "title": "Test source",
    "publisher": "Test publisher",
    "licence": "CC-BY-4.0",
    "legal_basis": "test",
    "cadence": "daily",
    "geography": "none",
    "temporal_grain": "day",
    "personal_data": "none",
    "sensitivity": "public",
    "owner_domain": "civic_spending",
    "evidence_kind": "verified",
}
API = "https://portal.test/api/3/action"
OCDS = "https://ocds.test/api/releases"


def ckan_source(**kw) -> SourceSpec:
    return SourceSpec(id="test_ckan", connector="ckan", endpoint=API, item_id="res-1", **{**COMMON, **kw})


def ocds_source(**kw) -> SourceSpec:
    fetch = {"date_from": "2026-01-01", "page_size": 2}
    return SourceSpec(id="test_ocds", connector="ocds", endpoint=OCDS, **{**COMMON, "fetch": fetch, **kw})


class FakeCkan:
    def __init__(self, rows=None, file=b"", fmt="CSV", cap=None):
        self.rows, self.file, self.fmt, self.cap = rows, file, fmt, cap
        self.totals: list[int] = []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        q, action = req.url.params, req.url.path.rsplit("/", 1)[-1]
        if action == "resource_show":
            result = {
                "id": q["id"],
                "package_id": "pkg",
                "name": "Budget",
                "format": self.fmt,
                "url": "https://files.test/budget",
                "datastore_active": self.rows is not None,
            }
        elif action == "package_show":
            result = {"name": "budget", "license_id": "cc-by", "metadata_modified": "2026-12-01"}
        elif action == "datastore_search":
            size = min(int(q["limit"]), self.cap or 10**9)
            start = int(q["offset"])
            total = self.totals.pop(0) if self.totals else len(self.rows)
            result = {
                "fields": [{"id": k, "type": "text"} for k in self.rows[0]],
                "records": self.rows[start : start + size],
                "total": total,
            }
        else:
            return httpx.Response(200, content=self.file)
        return httpx.Response(200, json={"success": True, "result": result})


def ckan(fake) -> CkanConnector:
    return CkanConnector(client=httpx.Client(transport=httpx.MockTransport(fake)), backoff_s=0)


ROWS = [{"_id": i, "Ward No": f"{i:03}", "Amount": str(i * 10)} for i in range(1, 6)]


def test_ckan_reads_every_row_even_when_the_portal_caps_the_page(zones):
    src = ckan_source(fetch={"page_size": 4}, staging={"types": {"amount": "int"}})
    m = fetch_source(src, connector=ckan(FakeCkan(ROWS, cap=2))).manifest
    assert (m["rows"], [f["rows"] for f in m["files"]]) == (5, [2, 2, 1])
    assert m["metadata"]["layer_fields"] == ["Ward No", "Amount"]
    assert m["metadata"]["portal_licence"] == "cc-by"
    df = pd.read_parquet(stage_latest(src).path)
    assert df["ward_no"].tolist() == ["001", "002", "003", "004", "005"]
    assert df["amount"].tolist() == [10, 20, 30, 40, 50]


def test_ckan_stops_when_rows_change_or_are_missing(zones):
    moving = FakeCkan(ROWS, cap=2)
    moving.totals = [5, 6]
    with pytest.raises(RuntimeError, match="row count changed"):
        fetch_source(ckan_source(), connector=ckan(moving))
    short = FakeCkan(ROWS)
    short.totals = [9, 9]
    with pytest.raises(RuntimeError, match="5 of 9 rows"):
        fetch_source(ckan_source(), connector=ckan(short))
    assert not (zones["raw"] / "test_ckan").exists()


def test_ckan_downloads_a_file_and_stages_csv_as_text(zones):
    fake = FakeCkan(file="Name,Code\nCafé,007\n".encode("cp1252"))
    src = ckan_source()
    m = fetch_source(src, connector=ckan(fake)).manifest
    assert m["files"][0]["path"].endswith(".csv") and m["rows"] == 1
    df = pd.read_parquet(stage_latest(src).path)
    assert df[["name", "code"]].values.tolist() == [["Café", "007"]]


def test_ckan_mapped_column_that_disappears_stops_the_run(zones):
    src = ckan_source(staging={"columns": {"Code": "code"}})
    fetch_source(src, connector=ckan(FakeCkan(file=b"Name,Code\na,1\n")))
    with pytest.raises(SchemaChanged):
        fetch_source(src, connector=ckan(FakeCkan(file=b"Name,Kode\na,1\n")))


def test_staging_refuses_a_format_it_cannot_read(zones):
    src = ckan_source()
    fetch_source(src, connector=ckan(FakeCkan(file=b"PK..", fmt="XLSX")))
    with pytest.raises(StagingFailed, match="xlsx"):
        stage_latest(src)


def test_a_csv_row_with_too_many_values_stops_staging(zones):
    src = ckan_source()
    fetch_source(src, connector=ckan(FakeCkan(file=b"Name,Code\na,1,extra\n")))
    with pytest.raises(StagingFailed, match="row 1"):
        stage_latest(src)


def test_ckan_error_and_missing_resource_id():
    fail = ckan(lambda req: httpx.Response(200, json={"success": False, "error": {"message": "Not found"}}))
    src = ckan_source()
    with pytest.raises(RuntimeError, match="Not found"):
        fail.fetch(src, fail.discover(src, {})[0])
    with pytest.raises(ValueError, match="item_id"):
        fail.discover(ckan_source().model_copy(update={"item_id": None}), {})


class FakeOcds:
    def __init__(self, releases, next_host="https://ocds.test", loop=False):
        self.releases, self.next_host, self.loop = releases, next_host, loop
        self.calls: list[dict] = []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        q = dict(req.url.params)
        self.calls.append(q)
        page, size = int(q["PageNumber"]), int(q["PageSize"])
        rows = [r for r in self.releases if q["dateFrom"] <= r["date"][:10] <= q["dateTo"]]
        body = {"version": "1.1", "publisher": {"name": "Treasury"}, "releases": rows[(page - 1) * size : page * size]}
        if page * size < len(rows):
            q["PageNumber"] = str(page if self.loop else page + 1)
            body["links"] = {"next": f"{self.next_host}/api/releases?{httpx.QueryParams(q)}"}
        return httpx.Response(200, json=body)


def ocds(fake, today=date(2026, 3, 1)) -> OcdsConnector:
    return OcdsConnector(client=httpx.Client(transport=httpx.MockTransport(fake)), backoff_s=0, today=today)


def release(n: int, day: str) -> dict:
    return {"ocid": f"ocds-x-{n}", "id": f"r{n}", "date": f"{day}T00:00:00Z", "tender": {"title": f"T{n}"}}


def test_ocds_follows_pages_and_keeps_nested_values_as_json(zones):
    src = ocds_source()
    m = fetch_source(src, connector=ocds(FakeOcds([release(n, "2026-01-05") for n in range(5)]))).manifest
    assert (m["rows"], [f["rows"] for f in m["files"]]) == (5, [2, 2, 1])
    df = pd.read_parquet(stage_latest(src).path)
    assert df["ocid"].tolist() == [f"ocds-x-{n}" for n in range(5)]
    assert json.loads(df["tender"][0]) == {"title": "T0"}


def test_ocds_windows_move_forward_through_empty_months_and_overlap():
    src, conn, seen, mark = ocds_source(), ocds(FakeOcds([])), [], None
    for _ in range(5):
        res = conn.discover(src, {"watermark": mark})[0]
        seen.append((res.params["dateFrom"], res.params["dateTo"]))
        mark = conn.fetch(src, res).watermark
    assert seen[:3] == [("2026-01-01", "2026-02-01"), ("2026-01-25", "2026-02-25"), ("2026-02-18", "2026-03-01")]
    assert seen[4] == ("2026-02-22", "2026-03-01")


def test_ocds_bounded_fetch_and_bad_input():
    conn = ocds(FakeOcds([]))
    res = conn.discover(ocds_source(), {"where_override": "2026-01-03..2026-01-04"})[0]
    assert res.params == {"dateFrom": "2026-01-03", "dateTo": "2026-01-04"}
    for bad in ("last week", "2026-02-01..2026-01-01"):
        with pytest.raises(ValueError):
            conn.discover(ocds_source(), {"where_override": bad})
    with pytest.raises(ValueError, match="date_from"):
        conn.discover(ocds_source(fetch={}), {})


@pytest.mark.parametrize(
    ("fake", "message"),
    [
        (FakeOcds([release(n, "2026-01-05") for n in range(3)], next_host="https://other.test"), "another host"),
        (FakeOcds([release(n, "2026-01-05") for n in range(3)], loop=True), "already read"),
        (FakeOcds([{**release(1, "2026-01-05"), "ocid": ""}]), "no ocid"),
        (lambda req: httpx.Response(200, json={"message": "down"}), "not an OCDS release package"),
    ],
)
def test_ocds_stops_on_a_response_it_cannot_trust(fake, message):
    conn, src = ocds(fake), ocds_source()
    with pytest.raises(RuntimeError, match=message):
        conn.fetch(src, conn.discover(src, {})[0])
