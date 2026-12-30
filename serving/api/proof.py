"""What a reader needs to check one claim, and the log of corrections (PLT-29).

Everything here comes from the claims store, the public tables and the topic pack. Published rows
only: no single request, no location and no hidden count can reach this module.
"""

from __future__ import annotations

from typing import Any

from pi_platform.claims.observations import Template, load_rules
from pi_platform.contracts.schema import ContractSpec
from serving.api import models as m
from serving.api import screens as s
from serving.api.store import NotFound, Store

METHOD_URL = "https://github.com/ContinuityStudio/Public-Intelligence/blob/main/domains/{domain}/methods.md"
BY_CODE = "Calculated by code from the published rows below. AI did not work it out."
BY_PERSON = "Written by a person from the published rows below."
NOT_PUBLIC = "this table is not published yet"
MOVED_ON = "the published table now covers a later period, or this row is no longer in it"


def _history(store: Store, claim_id: int) -> list[dict[str, Any]]:
    """The claim and every version before it, newest first."""
    by_id = {c["claim_id"]: c for c in store.every_claim()}
    out, at = [], claim_id
    while at is not None:
        out.append(by_id[at])
        at = by_id[at]["supersedes"]
    return out


def contract_of(store: Store, table: str | None) -> tuple[str, ContractSpec] | None:
    return next(((key, spec) for key, (_, spec) in store.contracts.items() if spec.table == table), None)


def _row(
    store: Store, spec: ContractSpec, template: Template, keys: dict[str, Any], period: dict[str, str],
) -> tuple[dict[str, Any], int | None] | None:
    """The published row behind the claim and its number of reports, if the table still has it."""
    columns = [c.name for c in spec.columns]
    where = " and ".join(f"{k} = ?" for k in keys)
    row = store.con.execute(
        f"""select {', '.join(columns)}, {template.counted or 'null'} from {spec.table}
            where {where} and cast({template.period[0]} as varchar) = ?
              and cast({template.period[1]} as varchar) = ?""",
        [*keys.values(), period["start"], period["end"]],
    ).fetchone()
    return (dict(zip(columns, row[:-1], strict=True)), row[-1]) if row else None


def cleaning_steps(
    store: Store, question: dict[str, Any], period: m.Period,
) -> tuple[list[s.CleaningStep], dict[str, int]]:
    """Records left after each step in this period, summed from the monthly table the pipeline made."""
    spec = question.get("proof_steps")
    if not spec:
        return [], {}
    names = list(spec["steps"])
    if contract_of(store, spec["table"]) is None:
        gap = s.Missing(reason=NOT_PUBLIC)
        return [s.CleaningStep(step=n, label=spec["steps"][n], records=gap) for n in names], {}
    *sums, provisional = store.con.execute(
        f"""select {', '.join(f'sum({n})::bigint' for n in names)}, bool_or(is_provisional)
            from {spec['table']} where month between ? and ?""", [period.start, period.end],
    ).fetchone()
    return [
        s.CleaningStep(step=n, label=spec["steps"][n],
                       records=s.Missing(reason="no records in this period") if total is None
                       else s.Shown(value=total, provisional=provisional))
        for n, total in zip(names, sums, strict=True)
    ], {n: total for n, total in zip(names, sums, strict=True) if total is not None}


def proof(store: Store, claim_id: int) -> s.ProofResponse:
    claim = store.claim(claim_id)
    history = _history(store, claim_id)
    stored = history[0]
    domain, question = stored["domain"], store.packs[stored["domain"]]
    period = m.Period(start=claim.dates.start, end=claim.dates.end)
    templates = {t.statement: t for t in load_rules(domain).templates}
    template = templates.get(stored["statement"])

    how = BY_PERSON if claim.author_type == "analyst" else BY_CODE
    parts = [s.ProofPart(part="figure", title=claim.text, note=how)]
    missing: list[s.ProofPart] = []
    rows: list[dict[str, Any]] = []
    steps, totals = cleaning_steps(store, question, period)
    for e in stored["evidence"]:
        found = contract_of(store, e["mart_table"])
        if e["mart_table"] is None:
            continue
        name = e["mart_table"].split(".")[-1].replace("_", " ").capitalize()
        if found is None:
            missing.append(s.ProofPart(part="missing", title=name, note=f"Not shown: {NOT_PUBLIC}."))
            continue
        key, spec = found
        parts.append(s.ProofPart(part="measure", title=name, note=f"Published as {key} ({spec.nature})."))
        hit = _row(store, spec, template, e["mart_row_keys"], stored["period"]) \
            if template and template.period and e["mart_row_keys"] else None
        if hit is None:
            missing.append(s.ProofPart(part="missing", title="Published row", note=f"Not shown: {MOVED_ON}."))
            continue
        rows.append(hit[0])
        if template.counted:
            steps.append(s.CleaningStep(
                step="counted", label="Counted in this finding",
                records=s.Hidden(reason="a count below 5 is hidden") if hit[1] is None
                else s.Shown(value=hit[1], provisional=False)))
    fetched = f"Newest file fetched on {claim.dates.fetched:%Y-%m-%d}." if claim.dates.fetched else None
    parts += [s.ProofPart(part="records", title=x.title, note=f"Published by {x.publisher}.") for x in claim.sources]
    missing += gaps(totals, fetched, bool(stored["reviewed_by"]))
    return s.ProofResponse(
        claim=claim,
        review="reviewed" if stored["reviewed_by"] else "not_reviewed",
        steps=steps, steps_period=period if steps else None,
        parts=parts + missing,
        versions=[s.ClaimVersion(claim_id=c["claim_id"], text=c["text"], release=c["release_tag"],
                                 created_at=c["created_at"], reason=c["change_reason"]) for c in history],
        rows=rows, method_url=METHOD_URL.format(domain=domain),
    )


def gaps(totals: dict[str, int], fetched: str | None, reviewed: bool) -> list[s.ProofPart]:
    """Records that we know are not there. A gap is never left for the reader to guess."""
    out = []
    faults, placed = totals.get("water_faults"), totals.get("with_known_ward")
    if faults and placed is not None and faults > placed:
        out.append(s.ProofPart(
            part="missing", title="Reports without a known ward",
            note=f"{round(100 * (faults - placed) / faults)}% of the water fault reports in this period have no known "
                 "ward. They are not in the count of any ward."))
    if fetched is None:
        out.append(s.ProofPart(part="missing", title="Source files", note="The date of the files is not known."))
    if not reviewed:
        out.append(s.ProofPart(part="missing", title="Review by a person", note="Nobody has reviewed this yet."))
    return out


def corrections(store: Store, limit: int, offset: int) -> s.CorrectionsResponse:
    """Every published claim that replaced another one, newest first."""
    everything = {c["claim_id"]: c for c in store.every_claim()}
    log = sorted((c for c in everything.values() if c["supersedes"] is not None and c["domain"] in store.packs),
                 key=lambda c: (c["created_at"], c["claim_id"]), reverse=True)
    return s.CorrectionsResponse(total=len(log), corrections=[
        s.CorrectionEntry(corrected_at=c["created_at"], claim_id=c["claim_id"], was=everything[c["supersedes"]]["text"],
                          now=c["text"], reason=c["change_reason"] or "No reason was recorded.")
        for c in log[offset : offset + limit]
    ])


def one_claim(store: Store, claim_id: int) -> m.ClaimOut:
    """The current claim. For a corrected one, says which claim replaced it."""
    try:
        return store.claim(claim_id)
    except NotFound:
        known = {c["claim_id"]: c for c in store.every_claim()}
        at = known.get(claim_id)
        if at is None or at["domain"] not in store.packs:
            raise
        while at["superseded_by"] is not None:
            at = known[at["superseded_by"]]
        raise NotFound(f"claim {claim_id} was corrected; see claim {at['claim_id']}") from None

