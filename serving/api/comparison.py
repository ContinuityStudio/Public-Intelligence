"""All wards beside each other, and the small areas inside one ward (PLT-34, for the PLT-25 shapes)."""

from __future__ import annotations

from datetime import date

from pi_platform.stats.expected_range import ratio_interval
from serving.api import models as m
from serving.api import screens as s
from serving.api.series import EXPECTED, HIDDEN, NO_RANGE, NOT_PUBLISHED, REPORTS, measure, question
from serving.api.store import CONFIDENCE, NotFound, Store

AREAS = "water_fault_small_areas.v1"
LEVEL = 0.90  # of the interval around each ward's own ratio
BY_LOCATION = "Areas are counted by the location of the report, and ward figures by the ward it was filed under."


def _known(group: str) -> dict:
    spec = question()
    if group not in spec["measure_group_labels"]:
        raise NotFound(f"unknown measure_group '{group}'")
    return spec


def comparison(store: Store, measure_group: str, month: date | None = None) -> s.ComparisonResponse:
    """Every ward against its own expected level in one month. In ward order: this is not a ranking."""
    spec = _known(measure_group)
    if REPORTS not in store.contracts:
        raise NotFound("no monthly counts are published yet")
    if month is None:
        month = store.con.execute(
            "select max(month) filter (not is_provisional) from pub.water_fault_reports").fetchone()[0]
    loaded = store.con.execute(
        "select bool_or(is_provisional) from pub.water_fault_reports where month = ?", [month]).fetchone()[0]
    if month is None or loaded is None:
        raise NotFound(f"no figures for {month:%B %Y}" if month else "there are no settled months yet")
    published = EXPECTED in store.contracts
    counts = {w: (n, hidden) for w, n, hidden in store.con.execute(
        "select ward_2026, reports, suppressed from pub.water_fault_reports where month = ? and measure_group = ?",
        [month, measure_group]).fetchall()}
    ranges = {} if not published else {w: rest for w, *rest in store.con.execute(
        """select ward_2026, range_expected, range_high, band, no_band_reason from pub.water_fault_expected
           where month = ? and measure_group = ?""", [month, measure_group]).fetchall()}
    wards = store.con.execute(
        """select p.unit_id, p.place_id, p.canonical_name from harm.harm_gazetteer_place p
           where p.place_type = 'ward' order by p.place_id""").fetchall()
    rule_level = next(i["interval_level"] for i in spec["measures"] if i["id"] == "expected_range")
    points = []
    for unit, place_id, name in wards:
        n, hidden = counts.get(unit, (0, False))
        expected, high, band, reason = ranges.get(unit) or (None, None, None, None)
        reports: s.Shown | s.Hidden = s.Hidden(reason=HIDDEN) if hidden else s.Shown(value=n, provisional=loaded)
        ends: tuple[float | None, float | None] = (None, None)
        if expected is None:
            ratio = s.Missing(reason=NO_RANGE.get(reason, NO_RANGE["too_few_reports"]) if published
                              else NOT_PUBLISHED)
        elif hidden:
            ratio = s.Hidden(reason=HIDDEN)
        else:
            ratio = s.Shown(value=round(n / expected, 2), provisional=loaded)
            ends = tuple(round(x, 2) for x in ratio_interval(n, expected, high, rule_level, LEVEL))
        points.append(s.WardPoint(
            place=m.PlaceRef(place_id=place_id, place_type="ward", name=name), reports=reports,
            expected=expected, ratio=ratio, low=ends[0], high=ends[1], band=band))
    parts = [store.indicator(c, start=month, end=month, limit=1) for c in (REPORTS, EXPECTED) if c in store.contracts]
    return s.ComparisonResponse(
        measure=measure(spec["measure_group_labels"], measure_group, parts[0].nature),
        period=m.Period(start=month, end=month), wards=points, sources=parts[0].sources, dates=parts[0].dates,
        coverage=parts[0].coverage, limitations=parts[0].limitations,
        definitions=list(dict.fromkeys(d for p in parts for d in p.definitions)),
        confidence=min((p.confidence for p in parts), key=CONFIDENCE.index),
    )


def ward_months(store: Store, measure_group: str, months: int) -> s.WardMonthsResponse:
    """The newest months of every ward, for a map that moves through time. In ward order."""
    spec = _known(measure_group)
    if REPORTS not in store.contracts:
        raise NotFound("no monthly counts are published yet")
    newest = store.con.execute(
        "select month, bool_or(is_provisional) from pub.water_fault_reports group by month order by month desc limit ?",
        [months]).fetchall()[::-1]
    if not newest:
        raise NotFound("there are no figures yet")
    times = [month for month, _ in newest]
    counts = {(w, month): (n, hidden) for w, month, n, hidden in store.con.execute(
        """select ward_2026, month, reports, suppressed from pub.water_fault_reports
           where month >= ? and measure_group = ?""", [times[0], measure_group]).fetchall()}
    ranges = {} if EXPECTED not in store.contracts else {(w, month): rest for w, month, *rest in store.con.execute(
        """select ward_2026, month, range_expected, band from pub.water_fault_expected
           where month >= ? and measure_group = ?""", [times[0], measure_group]).fetchall()}

    def point(unit: str, month: date, provisional: bool) -> tuple[s.Mark, int | None, float | None]:
        n, hidden = counts.get((unit, month), (0, False))
        expected, band = ranges.get((unit, month)) or (None, None)
        if hidden:
            return "hidden", None, None
        if expected is None:
            return "missing", n, None
        return "provisional" if provisional else band or "missing", n, round(n / expected, 2)

    wards = []
    for unit, place_id, name in store.con.execute(
        """select unit_id, place_id, canonical_name from harm.harm_gazetteer_place
           where place_type = 'ward' order by place_id""").fetchall():
        marks, reports, ratios = zip(*(point(unit, *time) for time in newest), strict=True)
        wards.append(s.WardLine(place=m.PlaceRef(place_id=place_id, place_type="ward", name=name),
                                marks=marks, reports=reports, ratios=ratios))
    parts = [store.indicator(c, start=times[0], limit=1) for c in (REPORTS, EXPECTED) if c in store.contracts]
    return s.WardMonthsResponse(
        measure=measure(spec["measure_group_labels"], measure_group, parts[0].nature),
        months=times, provisional=[p for _, p in newest], wards=wards,
        sources=parts[0].sources, dates=parts[0].dates, coverage=parts[0].coverage, limitations=parts[0].limitations,
        definitions=list(dict.fromkeys(d for p in parts for d in p.definitions)),
        confidence=min((p.confidence for p in parts), key=CONFIDENCE.index),
    )


def area(store: Store, place_id: str, measure_group: str) -> s.AreaResponse:
    """Small areas in and around one ward, for the newest half year. An area without reports is left out."""
    spec = _known(measure_group)
    kind, unit = store.unit(place_id)
    if kind != "ward":
        raise NotFound("small areas are shown per ward; choose one of the wards of this place")
    if AREAS not in store.contracts:
        raise NotFound("small areas are not published yet")
    start, end = store.con.execute(
        "select period_start, period_end from pub.water_fault_small_areas order by period_start desc limit 1"
    ).fetchone() or (None, None)
    if start is None:
        raise NotFound("there are no small areas yet")
    base = store.indicator(AREAS, start=start, end=end, limit=1)
    share = store.con.execute(
        "select max(located_share) from pub.water_fault_small_areas where period_start = ? and measure_group = ?",
        [start, measure_group]).fetchone()[0]
    store.con.execute("load h3")
    rows = store.con.execute(
        """select h3_r8, reports, suppressed, crosses_ward_boundary, h3_cell_to_boundary_wkt(h3_string_to_h3(h3_r8))
           from pub.water_fault_small_areas
           where period_start = ? and measure_group = ? and list_contains(string_split(wards_2026, ','), ?)
           order by h3_r8""", [start, measure_group, unit]).fetchall()
    if share is None:
        raise NotFound("nobody made such a report in this period")
    return s.AreaResponse(
        place=m.PlaceRef(place_id=place_id, place_type=kind, name=store.place(place_id)[1]),
        measure=measure(spec["measure_group_labels"], measure_group, base.nature),
        period=m.Period(start=start, end=end), located_share=share,
        cells=[s.AreaCell(cell=c, outline=_corners(wkt), crosses_ward_boundary=crosses,
                          reports=s.Hidden(reason=HIDDEN) if hidden else s.Shown(value=n, provisional=False))
               for c, n, hidden, crosses, wkt in rows],
        sources=base.sources, dates=base.dates, coverage=base.coverage, definitions=base.definitions,
        limitations=[*base.limitations, BY_LOCATION], confidence=base.confidence,
    )


def _corners(wkt: str) -> list[tuple[float, float]]:
    """POLYGON ((x y, x y, …)) to corners of about 1 metre, without the repeated last one."""
    pairs = [p.split() for p in wkt[wkt.index("((") + 2:wkt.index("))")].split(",")]
    return [(round(float(x), 5), round(float(y), 5)) for x, y in pairs[:-1]]
