"""Small-cell suppression with complementary suppression, so totals cannot be back-calculated.

A cell with 0 < count < min_cell is suppressed ("primary"). Zero is published: it
discloses nothing about a person. Suppressed cells keep their row, with a null count
and a reason, so missingness stays visible instead of rows silently disappearing.

Primary suppression alone is not enough when totals are published. If a ward's total
is known and only one of its cells is hidden, the hidden value is the total minus the
others. So for every margin (a set of columns whose groups add up to a published
total) the filter hides extra cells ("secondary") until, in each group, either nothing
is hidden or at least two cells are hidden and their sum is at least min_cell. It
repeats until no margin changes, because a cell hidden for one margin can leave a
single hidden cell in another.

The threshold comes from `min_cell` in domains/<product>/question.yaml (default 5).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from pi_platform.config import domains_dir

DEFAULT_MIN_CELL = 5
SUPPRESSED_COL = "suppressed"
REASON_COL = "suppression"
PRIMARY = "primary"
SECONDARY = "secondary"


def min_cell_for(product: str, root: Path | None = None) -> int:
    """Reads `min_cell` from domains/<product>/question.yaml; DEFAULT_MIN_CELL when absent."""
    path = (root or domains_dir()) / product / "question.yaml"
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    value = doc.get("min_cell", DEFAULT_MIN_CELL)
    if isinstance(value, bool) or not isinstance(value, int) or value < 2:
        raise ValueError(f"{path}: min_cell must be an integer >= 2, got {value!r}")
    return value


@dataclass
class SuppressionResult:
    frame: pd.DataFrame
    primary: int = 0
    secondary: int = 0
    # Margin groups whose published total would still reveal a hidden cell, or a hidden
    # sum below min_cell, because no published cell was left to hide. The caller must
    # not publish those totals.
    unsafe_totals: list[dict[str, Any]] = field(default_factory=list)


def _needs_more(values: pd.Series, hidden: pd.Series, min_cell: int) -> bool:
    n_hidden = int(hidden.sum())
    if n_hidden == 0:
        return False
    return n_hidden == 1 or int(values[hidden].sum()) < min_cell


def suppress(
    df: pd.DataFrame,
    value_col: str,
    margins: list[list[str]],
    min_cell: int = DEFAULT_MIN_CELL,
) -> SuppressionResult:
    """Suppresses small cells in `value_col` and protects every published margin total.

    `margins` lists the column sets whose groups have a published total. For a table of
    ward x month x group counts where ward-month totals and group-month totals are shown:
    margins=[["ward", "month"], ["group", "month"]]. A grand total is margins=[[]].
    """
    if min_cell < 2:
        raise ValueError("min_cell must be >= 2")
    if value_col not in df.columns:
        raise KeyError(f"value column '{value_col}' not in frame")
    for margin in margins:
        missing = [c for c in margin if c not in df.columns]
        if missing:
            raise KeyError(f"margin columns not in frame: {missing}")
    if df[value_col].isna().any():
        raise ValueError(f"'{value_col}' has nulls; suppress counts before they are nulled")
    values = df[value_col].astype("int64")
    if (values < 0).any():
        raise ValueError(f"'{value_col}' has negative counts")

    reason = pd.Series(pd.NA, index=df.index, dtype="string")
    reason[(values > 0) & (values < min_cell)] = PRIMARY

    unsafe: dict[tuple, dict[str, Any]] = {}
    changed = True
    while changed:
        changed = False
        for margin in margins:
            if not margin:
                groups = [((), df.index)]
            else:
                by = margin[0] if len(margin) == 1 else margin
                groups = df.groupby(by, sort=True, dropna=False).groups.items()
            for key, idx in groups:
                idx = pd.Index(idx)
                hidden = reason[idx].notna()
                if not _needs_more(values[idx], hidden, min_cell):
                    continue
                candidates = values[idx][~hidden]
                if candidates.empty:
                    key_tuple = key if isinstance(key, tuple) else (key,)
                    unsafe[(tuple(margin), key_tuple)] = {
                        "margin": list(margin),
                        "key": dict(zip(margin, key_tuple, strict=True)) if margin else {},
                    }
                    continue
                # Hide the smallest published cell: least information lost. Ties go to
                # the earliest row, so the result is stable for the same input.
                order = sorted(candidates.index, key=lambda i: (candidates[i], df.index.get_loc(i)))
                reason[order[0]] = SECONDARY
                changed = True

    out = df.copy()
    hidden_all = reason.notna()
    out[value_col] = values.astype("Int64").mask(hidden_all)
    out[SUPPRESSED_COL] = hidden_all
    out[REASON_COL] = reason
    return SuppressionResult(
        frame=out,
        primary=int((reason == PRIMARY).sum()),
        secondary=int((reason == SECONDARY).sum()),
        unsafe_totals=list(unsafe.values()),
    )
