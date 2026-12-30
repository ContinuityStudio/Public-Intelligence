"""GET /explanations: what the fixed checks say about a ward that stands out (INF-19).

The verdicts come from the pipeline and the texts from question.yaml. This module only fills in numbers.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from serving.api import models as m
from serving.api import screens as s
from serving.api.series import HIDDEN, REPORTS, measure, month_points, question
from serving.api.store import NotFound, Store

CHECKS, INTENSITY = "water_fault_checks.v1", "reporting_intensity.v1"
NOT_REVIEWED = "these checks have not been approved by an expert yet"


def _words(share: float | None, change: float | None) -> dict[str, str]:
    part = "" if share is None else str(round(100 * min(max(share, 0), 1)))
    moved = 0 if change is None else round(change)
    return {
        "share": part, "points": str(abs(moved)),
        "change": "about" if moved == 0 else f"{abs(moved)}% {'above' if moved > 0 else 'below'}",
    }


def _cells(rows: list[tuple[Any, float | None, bool]], months: list) -> list[s.Shown | s.Hidden | s.Missing]:
    found = {month: (value, provisional) for month, value, provisional in rows}
    return [
        s.Missing(reason="no record for this month") if month not in found
        else s.Hidden(reason=HIDDEN) if found[month][0] is None
        else s.Shown(value=found[month][0], provisional=found[month][1])
        for month in months
    ]


def _other_line(store: Store, check: str, ward: str, group: str, months: list) -> list:
    """The second line of the small chart. City totals count a hidden number as 2.5, never as it is."""
    table, value, by, params = {
        "general_reporting": ("reporting_intensity", "max(reports)", "ward_2026 = ?", [ward]),
        "citywide": ("water_fault_reports", "round(sum(coalesce(reports, 2.5)))",
                     "measure_group = ? and ward_2026 <> ?", [group, ward]),
        "repeats": ("water_fault_reports", "round(max(reports * repeat_share))", "ward_2026 = ? and measure_group = ?",
                    [ward, group]),
        "location_recording": (
            "water_fault_reports",
            "round(100 * sum(coalesce(reports, 2.5)) filter (ward_2026 <> 'unknown') / sum(coalesce(reports, 2.5)))",
            "measure_group = ?", [group]),
    }.get(check, (None,) * 4)
    if table is None or (table == "reporting_intensity" and INTENSITY not in store.contracts):
        return []
    rows = store.con.execute(
        f"select month, {value}, bool_or(is_provisional) from pub.{table} where {by} group by month", params).fetchall()
    return _cells(rows, months)


def _record_request(store: Store, spec: dict[str, Any], place: str, start: date, end: date) -> s.RecordRequest | None:
    rules = spec.get("record_request")
    if not rules:
        return None
    reviewed = bool((rules["reviewed_by"] or "").strip())
    if not reviewed and not store.preview:
        return None
    # The place in a request is a ward number and its year, because ward borders moved in 2026.
    record = rules["record"].format(place=f"{place} (2026 ward boundaries)")
    text = rules["text"].format(record=record, start=f"{start:%B %Y}", end=f"{end:%B %Y}")
    return s.RecordRequest(text=text.strip(), send_url=rules["send_url"], reviewed=reviewed)


def explanations(store: Store, place_id: str, group: str) -> s.ExplanationResponse:
    spec = question()
    rules, labels = spec["explanations"], spec["measure_group_labels"]
    kind, ward = store.unit(place_id)
    if group not in labels:
        raise NotFound(f"unknown measure_group '{group}'")
    if CHECKS not in store.contracts or REPORTS not in store.contracts:
        raise NotFound("these checks are not published yet")
    reviewer = (rules["reviewed_by"] or "").strip()
    if not reviewer and not store.preview:
        raise NotFound(NOT_REVIEWED)
    rows = {r[0]: r[1:] for r in store.con.execute(
        """select check_id, verdict, share, change_pct, since, until from pub.water_fault_checks
           where ward_2026 = ? and measure_group = ?""", [ward, group]).fetchall()} if kind == "ward" else {}
    if not rows:
        raise NotFound("nothing unusual to explain here: the latest settled months are not outside the expected range")
    points = month_points(store, ward)[group]
    months, line = [p.month for p in points], [p.reports for p in points]
    checks = []
    for c in rules["checks"]:
        verdict, share, change, since, until = rows[c["id"]]
        checks.append(s.Check(
            check_id=c["id"], question=c["question"], verdict=verdict,
            verdict_label=rules["verdict_labels"][verdict],
            finding=c[verdict].format(**_words(share, change)),
            compared_with=c.get("compared_with"), line=[] if verdict == "missing" else line,
            other_line=_other_line(store, c["id"], ward, group, months), needed=c.get("needed"),
        ))
    base = store.indicator(CHECKS, place_id, limit=1)
    name = store.place(place_id)[1]
    lacking = any(c.verdict == "missing" and c.needed for c in checks)
    return s.ExplanationResponse(
        place=m.PlaceRef(place_id=place_id, place_type=kind, name=name),
        record_request=_record_request(store, spec, name, since, until) if lacking else None,
        measure=measure(labels, group, base.nature), period=m.Period(start=since, end=until), checks=checks,
        reviewed_by="an expert reviewer" if reviewer else None,
        sources=base.sources, dates=base.dates, coverage=base.coverage, definitions=base.definitions,
        limitations=["These checks do not find causes. Things that move together can be unrelated.",
                     *base.limitations],
        confidence=base.confidence,
    )
