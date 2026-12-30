"""Writes the sample files that the screens are built with (PLT-25).

    uv run python apps/web/fixtures/generate.py

Every figure here is made up. The wrapper marks each file as sample data, and `pi web-check` fails a
production build that contains the marker.
"""

from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path
from typing import Any

from pi_platform.web_check import SAMPLE_MARKER

HERE = Path(__file__).parent
WARD = {"place_id": "cct:ward:2026:087", "place_type": "ward", "name": "Ward 87"}
SOURCE = {"source_id": "cct_service_requests", "title": "Sample source", "publisher": "City of Cape Town",
          "url": "https://example.org/sample", "licence": "sample", "evidence_kind": "reported"}
CARE = [
    "Reports measure what people reported, not every fault.",
    "Low report counts may mean under-reporting, not good service.",
    "Last 3 months are provisional.",
    "Times are recorded as dates only.",
]
GROUPS = [("supply_failure", "No water or low pressure"), ("network_leak", "Leaks"),
          ("water_quality", "Water quality"), ("informal_settlement_water", "Shared taps")]
YEAR = {"start": "2025-07-01", "end": "2026-06-30"}
METHOD = "https://github.com/ContinuityStudio/Public-Intelligence/blob/main/domains/infrastructure/methods.md"


def shown(value: float, provisional: bool = False) -> dict[str, Any]:
    return {"state": "shown", "value": round(value, 2), "provisional": provisional}


HIDDEN = {"state": "hidden", "reason": "fewer than 5 reports"}


def missing(reason: str) -> dict[str, Any]:
    return {"state": "missing", "reason": reason}


def finding(note: str) -> dict[str, Any]:
    return {
        "sources": [SOURCE],
        "dates": {"start": "2024-10-01", "end": "2026-09-30", "fetched": "2026-10-05T00:00:00Z"},
        "coverage": {"place_id": WARD["place_id"], "boundary_vintage": "2026", "note": note},
        "definitions": ["Sample definition: reports about water faults. Reports are not outages."],
        "limitations": CARE, "confidence": "medium",
    }


def measure(i: int) -> dict[str, Any]:
    return {"measure_group": GROUPS[i][0], "label": GROUPS[i][1], "nature": "measure"}


def month(i: int) -> str:
    return date(2024 + (9 + i) // 12, (9 + i) % 12 + 1, 1).isoformat()


def ratio(group: int, i: int) -> float:
    wave = 0.06 * math.sin(i * 1.7 + group)
    rise = {0: max(0, i - 13) * 0.105, 1: min(max(0, i - 6), 5) * 0.13}.get(group, 0)
    return 1 + wave + rise


def point(group: int, i: int) -> dict[str, Any]:
    expected, provisional = [14, 22, 7, 8][group], i >= 21
    if group == 3 and i == 4:
        return {"month": month(i), "reports": missing("the City's file has no records for this month"),
                "ratio": missing("no reports to compare"), "range": None,
                "no_range_reason": "the month is missing", "band": None}
    if group >= 2 and i % 9 == 5:
        return {"month": month(i), "reports": HIDDEN, "ratio": HIDDEN, "range": None,
                "no_range_reason": "a range would give the hidden count away", "band": None}
    r = ratio(group, i)
    band = None if provisional else "above" if r > 1.25 else "below" if r < 0.75 else "within"
    return {"month": month(i), "reports": shown(round(r * expected), provisional), "ratio": shown(r, provisional),
            "range": {"low": expected * 0.75, "expected": expected, "high": expected * 1.25},
            "no_range_reason": None, "band": band}


def ward(n: int) -> dict[str, Any]:
    if n in (17, 64):
        return {"reports": HIDDEN, "expected": 6, "ratio": HIDDEN, "low": None, "high": None, "band": None}
    if n in (23, 74, 107):
        why = "This ward has too few reports for an expected range."
        return {"reports": shown(3 * (n % 2)), "expected": None, "ratio": missing(why), "low": None,
                "high": None, "band": None}
    r = 1.82 if n == 87 else 1 + 0.32 * math.sin(n * 2.3) * math.cos(n * 0.7)
    wide = 0.1 + 0.25 * (n % 7) / 7
    band = "above" if r - wide > 1.1 else "below" if r + wide < 0.9 else "within"
    return {"reports": shown(round(r * 20)), "expected": 20, "ratio": shown(r),
            "low": round(r - wide, 2), "high": round(r + wide, 2), "band": band}


def ward_line(n: int, group: int) -> dict[str, Any]:
    """One ward over 36 months. Ward 87 rises, ward 17 is often hidden and ward 23 has no expected number."""
    marks, reports, ratios = [], [], []
    for i in range(-12, 24):
        r = ratio(group, i) if n == 87 else 1 + 0.5 * math.sin(n * 2.3 + i / 5) * math.cos(n * 0.7 + group)
        count = round(20 * r)
        if n == 17 and i % 2:
            mark, count, value = "hidden", None, None
        elif n == 23:
            mark, count, value = "missing", 3, None
        else:
            value = round(count / 20, 2)
            mark = "provisional" if i >= 21 else "above" if value > 1.25 else "below" if value < 0.75 else "within"
        marks.append(mark)
        reports.append(count)
        ratios.append(value)
    return {"place": {"place_id": f"cct:ward:2026:{n:03d}", "place_type": "ward", "name": f"Ward {n}"},
            "marks": marks, "reports": reports, "ratios": ratios}


def suburb(number: int, name: str, *wards: int) -> dict[str, Any]:
    return {"place": {"place_id": f"cct:suburb:{number}", "place_type": "suburb", "name": name},
            "slug": name.lower().replace(" ", "-"),
            "wards": [{"place_id": f"cct:ward:2026:{n:03d}", "place_type": "ward", "name": f"Ward {n}"} for n in wards]}


def ward_shape(n: int) -> dict[str, Any]:
    """A made-up grid of squares. The real boundaries are not needed to test a map."""
    x, y = 18.36 + (n - 1) % 10 * 0.06, -33.52 - (n - 1) // 10 * 0.06
    ring = [[x, y], [x + 0.06, y], [x + 0.06, y - 0.06], [x, y - 0.06], [x, y]]
    return {"type": "Feature", "id": f"cct:ward:2026:{n:03d}",
            "properties": {"ward_code": f"{n:03d}", "name": f"Ward {n}", "boundary_vintage": 2026},
            "geometry": {"type": "MultiPolygon", "coordinates": [[[[round(a, 4), round(b, 4)] for a, b in ring]]]}}


def hexagon(q: int, r: int) -> list[list[float]]:
    size = 0.0052
    x, y = 18.66 + size * math.sqrt(3) * (q + r / 2), -34.03 + size * 1.25 * r
    return [[round(x + size * math.sin(math.pi / 3 * k), 5), round(y + size * 0.83 * math.cos(math.pi / 3 * k), 5)]
            for k in range(6)]


def cells() -> list[dict[str, Any]]:
    out = []
    for r in range(-4, 5):
        for q in range(-5 - r // 2, 6 - r // 2):
            away = math.hypot(q + r / 2, r)
            hide = (q * 7 + r * 3) % 19 == 4
            out.append({"cell": f"sample{q + 9:02d}{r + 9:02d}", "outline": hexagon(q, r),
                        "reports": HIDDEN if hide else shown(round(60 * math.exp(-away / 3)) + 5),
                        "crosses_ward_boundary": 1 < away < 2.4})
    return out


def line(group: int) -> list[dict[str, Any]]:
    return [shown(ratio(group, i)) for i in range(9, 21)]


FLAT = [shown(1 + 0.03 * math.sin(i)) for i in range(12)]


def check(cid: str, question: str, verdict: str, label: str, text: str, other: str | None, needed=None) -> dict:
    return {"check_id": cid, "question": question, "verdict": verdict, "verdict_label": label, "finding": text,
            "compared_with": other, "line": line(0) if other else [], "other_line": FLAT if other else [],
            "needed": needed}


CLAIM = {
    "claim_id": 1, "level": "observation", "epistemic": "reported",
    "text": "Ward 87 logged 1.82 times the expected number of no-water reports in June 2026.",
    "values": {"ward": "87", "ratio": 1.82}, "author_type": "machine", "release": "sample", "supersedes": None,
    "evidence": [{"evidence_kind": "reported", "table": "pub.water_fault_reports", "row_keys": {"ward_2026": "087"},
                  "source_ids": ["cct_service_requests"], "transform_run_id": "sample"}],
    **finding("One area and one period."),
}
WATER = {"topic_id": "water_and_sanitation", "label": "Water and sanitation"}
SPENDING = {"topic_id": "municipal_spending", "label": "Municipal spending"}


def node(nid: str, kind: str, label: str, note: str | None, column: str, state: str = "checked") -> dict[str, Any]:
    return {"node_id": nid, "node_type": kind, "label": label, "note": note, "column": column, "state": state}


def link(src: str, dst: str, kind: str, words: str, why: str, not_shown: str) -> dict[str, Any]:
    return {"link_id": f"{src}|{kind}|{dst}", "src_id": src, "dst_id": dst, "link_type": kind, "in_words": words,
            "why": why, "evidence": {"source_ids": ["cct_service_requests"]}, "sources": [SOURCE],
            "fetched": "2026-10-05T00:00:00Z", "does_not_show": not_shown, "origin": "generated"}


def event(n: int, start: str, end: str | None, headline: str) -> dict[str, Any]:
    return {"event_id": f"sample-{n}", "start": start, "end": end, "kind": "planned_work", "headline": headline,
            "publisher": "Sample publisher", "url": f"https://example.org/sample-event-{n}", "place": WARD,
            "topic": WATER}


def samples() -> dict[str, tuple[str, dict[str, Any]]]:
    place = {"typed": "Ward 87", "corrected_to": None, "options": [WARD]}
    row = {"topic_id": WATER["topic_id"], "topic": WATER["label"], "place_id": WARD["place_id"], "place": "Ward 87"}
    query = {"text": "water in Ward 87", "intent": "overview", "places": [place], "topics": [WATER], "period": None,
             "ambiguities": [], "unresolved_places": [], "unresolved_topics": [], "interpreted_by": "rules"}
    view = {"lens": "citizen", "label": "Concerned citizen", "wording": "plain", "open_sections": ["claims"],
            "section_order": ["summary", "claims", "limitations", "conflicts", "sources", "path", "candidates"],
            "always_open": ["limitations"]}
    candidate = {"candidate_id": 1, "url": "https://example.org/sample-article", "title": "Sample article",
                 "publisher": "Sample publisher",
                 "found_at": "2026-06-01T00:00:00Z", "status": "candidate", "label": "found, not yet verified"}
    empty = {"claims": [], "limitations": [], "conflicts": [], "path": {"nodes": [], "edges": []}, "steps": [],
             "summary": None, "presentation": view}
    result = {**empty, "query": query, "state": "covered", "coverage": [{**row, "covered": True, "missing": []}],
              "claims": [CLAIM], "limitations": CARE, "candidates": [candidate], "not_covered_yet": None}
    gap = {**empty, "query": {**query, "text": "spending in Ward 87", "topics": [SPENDING]}, "state": "not_covered",
           "coverage": [{**row, "topic_id": SPENDING["topic_id"], "topic": SPENDING["label"], "covered": False,
                         "missing": ["no published ward-level indicator"]}],
           "candidates": [candidate], "not_covered_yet": {"reason": "no published ward-level indicator",
                                                 "nearest": [{**row, "covered": True, "missing": []}], "requests": 3}}
    w, reports, source, city = "Place:cct:ward:2026:087", "Indicator:sample", "Source:sample", "Institution:cct"
    versions = [
        {"claim_id": 1, "text": CLAIM["text"], "release": "sample-2", "created_at": "2026-10-05T00:00:00Z",
         "reason": "The City added late records."},
        {"claim_id": 0, "text": "Ward 87 logged 1.75 times the expected number of no-water reports in June 2026.",
         "release": "sample-1", "created_at": "2026-09-05T00:00:00Z", "reason": None},
    ]
    steps = [("fetched", "All reports the City published", 482310), ("distinct", "Duplicates removed", 453900),
             ("ward", "Ward recorded", 412600), ("group", "No water or low pressure", 18420),
             ("place", "In Ward 87", 312)]

    def signal(p: dict, i: int, direction: str, words: str) -> dict[str, Any]:
        return {"place": p, "measure": measure(i), "direction": direction, "since": "2026-01-01", "in_words": words,
                "epistemic": "reported", "period": YEAR, "points": line(i), "query": f"{GROUPS[i][1]} in {p['name']}"}

    return {
        "search": ("SearchResponse", result),
        "search-not-covered": ("SearchResponse", gap),
        "search-outside": ("SearchResponse", {
            **gap, "coverage": [], "candidates": [],
            "query": {**query, "text": "water in Durban", "places": [], "topics": [WATER],
                      "unresolved_places": ["Durban"]},
            "not_covered_yet": {"reason": "We cover the City of Cape Town only.", "nearest": [], "requests": 0}}),
        "search-not-understood": ("SearchResponse", {
            **gap, "state": "needs_place", "coverage": [], "candidates": [],
            "query": {**query, "text": "why is everything broken here", "places": [], "topics": []},
            "not_covered_yet": {"reason": "Add a Cape Town ward or suburb to this search.", "nearest": [],
                                "requests": 0}}),
        "series": ("SeriesResponse", {**finding("One ward."), "place": WARD, "method_url": METHOD, "series": [
            {"measure": measure(g), "epistemic": "reported", "months": [point(g, i) for i in range(24)]}
            for g in range(4)]}),
        "intensity": ("IndicatorResponse", {
            **finding("One ward."), "contract": "reporting_intensity.v1", "status": "sample", "nature": "proxy",
            "licence": "sample", "columns": {"per_1000": "Reports per 1,000 residents."}, "total": 24,
            "rows": [{"ward_2026": "087", "month": month(i), "reports": 210, "per_1000": 5.2, "suppressed": False,
                      "is_provisional": i >= 21} for i in range(24)]}),
        "comparison": ("ComparisonResponse", {
            **finding("All 118 wards."), "measure": measure(0), "period": YEAR,
            "wards": [{"place": {"place_id": f"cct:ward:2026:{n:03d}", "place_type": "ward", "name": f"Ward {n}"},
                       **ward(n)} for n in range(1, 119)]}),
        **{f"months-{GROUPS[g][0]}": ("WardMonthsResponse", {
            **finding("All 118 wards."), "measure": measure(g), "months": [month(i) for i in range(-12, 24)],
            "provisional": [i >= 21 for i in range(-12, 24)], "wards": [ward_line(n, g) for n in range(1, 119)]})
           for g in range(2)},
        "wards": ("WardMap", {
            "type": "FeatureCollection", "note": "A made-up grid, not the wards of Cape Town.",
            "source": {"source_id": "cct_wards_2026", "title": "Sample boundaries", "publisher": "City of Cape Town",
                       "url": "https://example.org/sample", "licence": "sample"},
            "features": [ward_shape(n) for n in range(1, 119)]}),
        "area": ("AreaResponse", {**finding("In and around one ward."), "place": WARD, "measure": measure(0),
                                  "period": YEAR, "located_share": 0.91, "cells": cells()}),
        "events": ("EventsResponse", {
            "place": WARD, "note": "Sample note: close in time does not mean related.",
            "limitations": ["Sample limitation: this list is not a full record."],
            "events": [event(1, "2026-03-10", None, "Sample notice: planned water shut-off")
                       | {"epistemic": "reported", "checked_on": "2026-10-05"},
                       event(2, "2025-08-04", "2025-08-06", "Sample notice: pipe replacement")
                       | {"epistemic": "reported", "checked_on": "2026-10-05"}],
            "candidates": [event(3, "2026-02-02", None, "Sample report that nobody has checked")
                           | {"label": "found, not yet verified"}]}),
        "explanations": ("ExplanationResponse", {
            **finding("One ward."), "place": WARD, "measure": measure(0), "period": YEAR, "reviewed_by": None,
            "record_request": {"text": "To the City\n\nI would like to see sample records for Ward 87, for the period "
                               "January 2026 to June 2026.\n\n[Your name]",
                               "send_url": "https://example.org/sample-request", "reviewed": False},
            "checks": [
                check("general_reporting", "More reporting in general?", "not_supported", "Unlikely",
                      "Other kinds of reports in Ward 87 stayed at their usual level.", "Other reports"),
                check("citywide", "The whole city?", "not_supported", "No",
                      "City-wide reports stayed flat over the same months.", "Whole city"),
                check("season", "The season?", "cannot_tell", "Cannot tell",
                      "There is less than two years of history.", "Year before"),
                check("spending", "Pipe work in the ward?", "missing", "Not known", "We hold no project records yet.",
                      None, "the City's project completion records"),
            ]}),
        "connections": ("ConnectionsResponse", {
            "title": "What connects to water in Ward 87",
            "nodes": [node(reports, "Indicator", "No-water reports", "1.82x expected", "reports"),
                      node(w, "Place", "Ward 87", "Khayelitsha", "place"),
                      node(source, "Source", "Service requests", None, "records"),
                      node(city, "Institution", "Water and Sanitation", "Responsible department", "records"),
                      node("Missing:completion", "Record", "Completion record", "Not found", "records", "missing")],
            "links": [link(reports, source, "DERIVED_FROM", "No-water reports come from the service requests.",
                           "The measure is counted from this source.", "Faults that nobody reported."),
                      link(source, w, "REPORTS_ON", "The service requests cover Ward 87.",
                           "The records carry a ward number.", "That every record has the right ward."),
                      link(source, city, "PUBLISHED_BY", "The City publishes the service requests.",
                           "The City's data portal lists it.", "That the department checked each record.")],
            "left_out": 0, "limitations": CARE, "candidates": [candidate]}),
        "figure": ("FigureProof", {
            "place": WARD, "measure": measure(0), "epistemic": "estimated", "review": "not_reviewed",
            "steps": [{"step": s, "label": label, "records": shown(n)} for s, label, n in steps],
            "steps_period": YEAR, "method_url": METHOD,
            "parts": [{"part": "figure", "title": "Sample figure", "note": "Calculated by code, not by AI"},
                      {"part": "missing", "title": "The last 3 months", "note": "The City still adds records"}],
            "rows": [{"month": p["month"], "reports": p["reports"], "ratio": p["ratio"],
                      **{f"range_{k}": p["range"][k] if p["range"] else None for k in ("low", "high")},
                      "expected": p["range"]["expected"] if p["range"] else None}
                     for p in (point(0, i) for i in range(24))],
            **finding("One ward, month by month.")}),
        "proof": ("ProofResponse", {
            "claim": CLAIM, "review": "reviewed",
            "steps": [{"step": s, "label": label, "records": shown(n)} for s, label, n in steps],
            "steps_period": YEAR, "versions": versions, "method_url": METHOD,
            "parts": [
                {"part": "figure", "title": "1.82 times expected", "note": "Calculated by code, not by AI"},
                {"part": "measure", "title": "No-water reports by ward and month", "note": "Method version sample"},
                {"part": "records", "title": "City of Cape Town service requests", "note": "91% carry a ward number"},
                {"part": "missing", "title": "Last three months", "note": "Still being filled in by the City"}],
            "rows": [{"ward_2026": "087", "month": "2026-06-01", "measure_group": "supply_failure", "reports": 25}]}),
        "corrections": ("CorrectionsResponse", {"total": 1, "corrections": [
            {"corrected_at": versions[0]["created_at"], "claim_id": 1, "was": versions[1]["text"],
             "now": versions[0]["text"], "reason": versions[0]["reason"]}]}),
        "sources": ("SourcesResponse", {"sources": [
            {**SOURCE, "licence_status": "allowed", "licence_note": "Sample note.", "legal_basis": "sample",
             "updated": "daily", "geography": "ward", "time_detail": "day", "personal_data": "indirect",
             "fields": ["SampleField", "Ward"], "notes": "Sample note: dates only.",
             "fetched": "2026-10-05T00:00:00Z"},
            {**SOURCE, "source_id": "cct_official_suburbs", "title": "Sample source of names", "licence":
             "sample terms", "licence_status": "permission_pending", "licence_note": "", "legal_basis": "sample",
             "updated": "not stated", "geography": "suburb", "time_detail": "none", "personal_data": "none",
             "fields": [], "notes": "", "fetched": None}]}),
        "methods": ("MethodsResponse", {"methods": [
            {"pack": "infrastructure", "version": "0.0.0-sample", "updated": "2026-10-05", "status": "draft",
             "reviewed_by": None, "sources": ["cct_service_requests"]}]}),
        "signals": ("SignalsResponse", {
            "rule": "Sample rule: three settled months in a row outside the expected range.", "note": None,
            "sources": ["City of Cape Town service requests"], "limitations": CARE, "signals": [
                signal({"place_id": "cct:municipality:cape_town", "place_type": "municipality",
                        "name": "City of Cape Town"}, 2, "below", "Fewer reports than expected since January"),
                signal(WARD, 0, "above", "Above the expected range since January")]}),
        "signals-none": ("SignalsResponse", {
            "rule": "Sample rule.", "signals": [], "note": "Nothing is outside its expected range.",
            "sources": ["City of Cape Town service requests"], "limitations": CARE}),
        "suggestions": ("SuggestionsResponse", {
            "places": [{"place": {"place_id": "cct:suburb:1", "place_type": "suburb", "name": "Khayelitsha"},
                        "wards": ["Ward 87", "Ward 88"], "path": "/suburb/khayelitsha/"},
                       {"place": WARD, "wards": [], "path": "/water/ward-87/"}],
            "topics": [{"topic": WATER, "covered": True, "path": "/explore/"},
                       {"topic": SPENDING, "covered": False, "path": "/ask/municipal-spending/"}]}),
        "places": ("PlacesResponse", {
            "suburbs": [suburb(1, "Khayelitsha", 87, 88), suburb(2, "Sample North", 12), suburb(3, "Sample South", 22)],
            "shared_names": [{"name": "sample", "slug": "sample",
                              "places": [suburb(2, "Sample North")["place"], suburb(3, "Sample South")["place"]]}]}),
        "coverage": ("CoverageResponse", {"rows": [], "topics": [
            {"topic": WATER, "covered_places": 118, "places": 118, "missing": [], "requests": 0},
            {"topic": SPENDING, "covered_places": 0, "places": 118, "requests": 3,
             "missing": ["no published ward-level indicator"]}]}),
    }


def render(model: str, data: dict[str, Any]) -> str:
    # The map over time has thousands of values. One line keeps the file small.
    space = {"separators": (",", ":")} if model == "WardMonthsResponse" else {"indent": 1}
    return json.dumps({"sample": SAMPLE_MARKER, "model": model, "data": data}, ensure_ascii=False, **space) + "\n"


if __name__ == "__main__":
    for name, (model, data) in samples().items():
        (HERE / f"{name}.json").write_text(render(model, data), encoding="utf-8")
        print(name)
