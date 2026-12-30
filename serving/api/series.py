"""One ward month by month, and what stands out now (INF-18, for the PLT-25 shapes)."""

from __future__ import annotations

from datetime import date

from serving.api import models as m
from serving.api import screens as s
from serving.api.proof import BY_CODE, METHOD_URL, cleaning_steps, gaps
from serving.api.store import CONFIDENCE, NotFound, Store, question

PACK = "infrastructure"  # the only topic pack with monthly counts so far
REPORTS, EXPECTED, SIGNALS = "water_fault_reports.v1", "water_fault_expected.v1", "water_fault_signals.v1"
HIDDEN = "fewer than 5 reports, or hidden to protect such a count"
NO_RANGE = {
    "too_few_reports": "This ward has too few reports for an expected range.",
    "not_enough_history": "There are too few settled months for an expected range.",
}
NOT_PUBLISHED = "The expected range is not published yet."
MONTHS = 24


def month_points(store: Store, ward: str, months: int = MONTHS) -> dict[str, list[s.MonthPoint]]:
    """The latest months of every measure group. A month without a row had no reports, so it is a real 0."""
    dates = store.con.execute(
        """select month, bool_or(is_provisional) from pub.water_fault_reports group by month
           order by month desc limit ?""", [months]).fetchall()[::-1]
    groups = [g for (g,) in store.con.execute(
        "select distinct measure_group from pub.water_fault_reports order by 1").fetchall()]
    counts = {(g, d): (n, hidden) for g, d, n, hidden in store.con.execute(
        "select measure_group, month, reports, suppressed from pub.water_fault_reports where ward_2026 = ?",
        [ward]).fetchall()}
    ranges = {} if EXPECTED not in store.contracts else {(g, d): rest for g, d, *rest in store.con.execute(
        """select measure_group, month, range_low, range_expected, range_high, band, no_band_reason
           from pub.water_fault_expected where ward_2026 = ?""", [ward]).fetchall()}
    return {g: [_point(d, prov, counts.get((g, d), (0, False)), ranges.get((g, d)),
                       EXPECTED in store.contracts) for d, prov in dates] for g in groups}


def _point(month: date, provisional: bool, count: tuple[int | None, bool], found, published: bool) -> s.MonthPoint:
    n, hidden = count
    reports: s.Shown | s.Hidden = s.Hidden(reason=HIDDEN) if hidden else s.Shown(value=n, provisional=provisional)
    low, expected, high, band, reason = found or (None,) * 5
    if expected is None:
        why = NO_RANGE.get(reason, NO_RANGE["too_few_reports"]) if published else NOT_PUBLISHED
        return s.MonthPoint(month=month, reports=reports, ratio=s.Missing(reason=why), range=None,
                            no_range_reason=why, band=None)
    ratio = s.Hidden(reason=HIDDEN) if hidden else s.Shown(value=round(n / expected, 2), provisional=provisional)
    return s.MonthPoint(month=month, reports=reports, ratio=ratio, no_range_reason=None, band=band,
                        range=s.ExpectedRange(low=low, expected=expected, high=high))


def measure(labels: dict[str, str], group: str, nature: str) -> s.Measure:
    return s.Measure(measure_group=group, label=labels[group], nature=nature)


def series(store: Store, place_id: str) -> s.SeriesResponse:
    kind, unit = store.unit(place_id)
    if kind != "ward":
        raise NotFound("monthly figures are per ward; choose one of the wards of this place")
    if REPORTS not in store.contracts:
        raise NotFound("no monthly counts are published yet")
    spec, base = question(), store.indicator(REPORTS, place_id, limit=1)
    name = store.place(place_id)[1]
    parts = [base] + ([store.indicator(EXPECTED, place_id, limit=1)] if EXPECTED in store.contracts else [])
    points = month_points(store, unit)
    return s.SeriesResponse(
        place=m.PlaceRef(place_id=place_id, place_type=kind, name=name),
        series=[s.MeasureSeries(measure=measure(spec["measure_group_labels"], g, base.nature), epistemic="reported",
                                months=points[g]) for g in spec["measure_group_labels"] if g in points],
        method_url=METHOD_URL.format(domain=PACK),
        sources=base.sources, coverage=base.coverage, limitations=base.limitations,
        dates=m.Dates(start=min(p[0].month for p in points.values()), end=max(p[-1].month for p in points.values()),
                      fetched=base.dates.fetched),
        definitions=list(dict.fromkeys(d for p in parts for d in p.definitions)),
        confidence=min((p.confidence for p in parts), key=CONFIDENCE.index),
    )


def figure_proof(store: Store, place_id: str, group: str) -> s.FigureProof:
    """The way from every record to the figures of one ward and one kind of report, for the settled year."""
    found = series(store, place_id)
    line = next((x for x in found.series if x.measure.measure_group == group), None)
    if line is None:
        raise NotFound(f"no monthly figures for the kind of report '{group}'")
    late = [p for p in line.months if p.month > _last_settled(store)]
    year = [p for p in line.months if p not in late][-12:]
    if not year:
        raise NotFound("there are no settled months yet")
    period = m.Period(start=year[0].month, end=year[-1].month)
    steps, totals = cleaning_steps(store, question(), period)
    counts = [p.reports.value for p in year if p.reports.state == "shown"]
    steps.append(s.CleaningStep(
        step="counted", label=f"Counted here: {line.measure.label}, {found.place.name}",
        records=s.Shown(value=sum(counts), provisional=False) if len(counts) == len(year)
        else s.Hidden(reason="a month with fewer than 5 reports is hidden, so there is no total")))

    keys = [k for k in (REPORTS, EXPECTED) if k in store.contracts]
    specs = [store.contracts[k][1] for k in keys]
    reviewed = all(x.status != "draft" for x in specs)
    [levels] = store.con.execute(
        f"""select list(distinct confidence) from {specs[-1].table}
            where ward_2026 = ? and measure_group = ? and month between ? and ?""",
        [store.unit(place_id)[1], group, period.start, period.end]).fetchone()
    title = f"{line.measure.label} in {found.place.name}, month by month"
    parts = [s.ProofPart(part="figure", title=title, note=BY_CODE)]
    parts += [s.ProofPart(part="measure", title=x.name.replace("_", " ").capitalize(),
                          note=f"Published as {k} ({x.nature}).") for k, x in zip(keys, specs, strict=True)]
    parts += [s.ProofPart(part="records", title=x.title, note=f"Published by {x.publisher}.") for x in found.sources]
    if late:
        parts.append(s.ProofPart(part="missing", title=f"The last {len(late)} months",
                                 note="The City still adds records to these months. We do not judge them yet."))
    if EXPECTED not in store.contracts:
        parts.append(s.ProofPart(part="missing", title="Expected range", note=NOT_PUBLISHED))
    fetched = f"{found.dates.fetched:%Y-%m-%d}" if found.dates.fetched else None
    parts += gaps(totals, fetched, reviewed)
    return s.FigureProof(
        place=found.place, measure=line.measure, epistemic="estimated" if EXPECTED in store.contracts else "reported",
        review="reviewed" if reviewed else "not_reviewed", steps=steps, steps_period=period, parts=parts,
        rows=[s.FigureRow(month=p.month, reports=p.reports, ratio=p.ratio, **(
            {"expected": p.range.expected, "range_low": p.range.low, "range_high": p.range.high} if p.range
            else {"expected": None, "range_low": None, "range_high": None})) for p in line.months],
        method_url=found.method_url, sources=found.sources, dates=found.dates, coverage=found.coverage,
        definitions=found.definitions, limitations=found.limitations,
        # Of the settled year. The provisional months are named as missing.
        confidence=min(levels or [found.confidence], key=CONFIDENCE.index),
    )


def _last_settled(store: Store) -> date:
    return store.con.execute(
        "select coalesce(max(month) filter (not is_provisional), date '1900-01-01') from pub.water_fault_reports"
    ).fetchone()[0]


def signals(store: Store) -> s.SignalsResponse:
    """What is outside the expected range now, in ward order. Falls count as much as rises."""
    spec = question()
    rule, labels, limitations = spec["signals"]["rule"], spec["measure_group_labels"], \
        spec["caveats_shown_with_every_view"]
    if SIGNALS not in store.contracts or REPORTS not in store.contracts:
        return s.SignalsResponse(rule=rule.strip(), signals=[], sources=[], limitations=limitations,
                                 note="These figures are not published yet, so nothing is listed.")
    rows = store.con.execute(
        """select s.ward_2026, s.measure_group, s.band, s.since, s.until, p.place_id, p.canonical_name
           from pub.water_fault_signals s
           join harm.harm_gazetteer_place p on p.place_type = 'ward' and p.unit_id = s.ward_2026
           order by s.ward_2026, s.measure_group""").fetchall()
    latest, sources = store.con.execute(
        """select max(month) filter (not is_provisional), flatten(list(distinct _source_ids))
           from pub.water_fault_reports""").fetchone()
    out, cache = [], {}
    for ward, group, band, since, until, place_id, name in rows:
        points = cache.setdefault(ward, month_points(store, ward))[group]
        shown = [p for p in points if p.month <= until]  # settled months only
        out.append(s.Signal(
            place=m.PlaceRef(place_id=place_id, place_type="ward", name=name),
            measure=measure(labels, group, "measure"), direction=band, since=since,
            in_words=f"{'More' if band == 'above' else 'Fewer'} reports than expected since {since:%B %Y}",
            epistemic="estimated", period=m.Period(start=shown[0].month, end=until),
            points=[p.reports for p in shown], query=f"water in {name}",
        ))
    note = None if out else f"Nothing is outside its expected range in the latest settled month, {latest:%B %Y}." \
        if latest else "There are no settled months yet."
    return s.SignalsResponse(rule=rule.strip(), signals=out, note=note, limitations=limitations,
                             sources=[x.title for x in store.sources(set(sources or []))])
