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

Per-total checks are not enough either: totals can be combined (rows 0+1 minus columns
0+1, say) to isolate a hidden cell that no single total reveals. So after each pass the
filter solves the published totals as one linear system and, while any hidden cell is
exactly determined, hides another published cell next to it.

The threshold comes from `min_cell` in domains/<product>/question.yaml (default 5).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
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


def _needs_more(values: np.ndarray, hidden: np.ndarray, min_cell: int) -> bool:
    n_hidden = int(hidden.sum())
    if n_hidden == 0:
        return False
    return n_hidden == 1 or int(values[hidden].sum()) < min_cell


def _determined_cells(groups: list[np.ndarray], hidden: np.ndarray) -> list[int]:
    """Hidden cells whose exact value follows from the published totals taken together.

    Each published total gives one equation: the sum of its hidden cells equals the total
    minus its published cells. A hidden cell is determined when its unit vector lies in
    the row space of that system, which is when every null-space vector is zero there.
    This catches combinations of totals (row totals minus column totals, and so on), not
    only totals with a single hidden cell.
    """
    cols = np.flatnonzero(hidden)
    if cols.size == 0:
        return []
    col_of = {c: k for k, c in enumerate(cols)}
    rows = []
    for pos in groups:
        h = pos[hidden[pos]]
        if h.size:
            row = np.zeros(cols.size)
            row[[col_of[c] for c in h]] = 1.0
            rows.append(row)
    if not rows:
        return []
    a = np.vstack(rows)
    _, sv, vt = np.linalg.svd(a)
    tol = max(a.shape) * np.finfo(float).eps * (sv[0] if sv.size else 0.0)
    rank = int((sv > tol).sum())
    null = vt[rank:]  # rows span the null space of a
    if null.shape[0] == 0:
        return [int(c) for c in cols]
    exposed = np.all(np.abs(null) < 1e-9, axis=0)
    return [int(cols[k]) for k in np.flatnonzero(exposed)]


def suppress(
    df: pd.DataFrame,
    value_col: str,
    margins: list[list[str]],
    min_cell: int = DEFAULT_MIN_CELL,
    null_is_no_total: bool = False,
) -> SuppressionResult:
    """Suppresses small cells in `value_col` and protects every published margin total.

    `margins` lists the column sets whose groups have a published total. For a table of
    ward x month x group counts where ward-month totals and group-month totals are shown:
    margins=[["ward", "month"], ["group", "month"]]. A grand total is margins=[[]].
    With `null_is_no_total`, rows with a null in a margin column belong to no published total of
    that margin. Otherwise the nulls form a group of their own.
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
    values = df[value_col].astype("int64").to_numpy()
    if (values < 0).any():
        raise ValueError(f"'{value_col}' has negative counts")

    # Work by row position, never by index label: a repeated label (say, after a concat
    # without ignore_index) would otherwise point lookups at the wrong rows.
    work = df.reset_index(drop=True)
    n = len(work)
    reason = np.full(n, None, dtype=object)
    reason[(values > 0) & (values < min_cell)] = PRIMARY

    groups: list[tuple[list[str], tuple, np.ndarray]] = []
    for margin in margins:
        if not margin:
            groups.append((list(margin), (), np.arange(n)))
            continue
        by = margin[0] if len(margin) == 1 else margin
        for key, idx in work.groupby(by, sort=True, dropna=null_is_no_total).indices.items():
            key_tuple = key if isinstance(key, tuple) else (key,)
            groups.append((list(margin), key_tuple, np.asarray(idx)))
    positions = [pos for _, _, pos in groups]

    unsafe: dict[tuple, dict[str, Any]] = {}

    def mark_unsafe(margin: list[str], key_tuple: tuple) -> None:
        unsafe[(tuple(margin), key_tuple)] = {
            "margin": list(margin),
            "key": dict(zip(margin, key_tuple, strict=True)) if margin else {},
        }

    def hide_smallest(candidates: np.ndarray) -> None:
        # Hide the smallest published cell: least information lost. Ties go to the
        # earliest row, so the result is stable for the same input.
        best = min(candidates, key=lambda i: (values[i], i))
        reason[best] = SECONDARY

    given_up: set[int] = set()
    while True:
        # Pass 1: each total on its own needs 0 hidden cells, or 2+ summing to min_cell.
        changed = True
        while changed:
            changed = False
            for margin, key_tuple, pos in groups:
                hidden = pd.notna(reason[pos])
                if not _needs_more(values[pos], hidden, min_cell):
                    continue
                candidates = pos[~hidden]
                if candidates.size == 0:
                    mark_unsafe(margin, key_tuple)
                    continue
                hide_smallest(candidates)
                changed = True

        # Pass 2: the totals together must not pin down any hidden cell.
        hidden_all = pd.notna(reason)
        exposed = [c for c in _determined_cells(positions, hidden_all) if c not in given_up]
        if not exposed:
            break
        cell = exposed[0]
        touching = [(m, k, pos) for m, k, pos in groups if cell in pos]
        candidates = np.unique(np.concatenate([pos[~hidden_all[pos]] for _, _, pos in touching]))
        if candidates.size == 0:
            given_up.add(cell)
            for m, k, _ in touching:
                mark_unsafe(m, k)
            continue
        hide_smallest(candidates)

    hidden_all = pd.notna(reason)
    out = df.copy()
    out[value_col] = pd.Series(values, index=df.index, dtype="Int64").mask(hidden_all)
    out[SUPPRESSED_COL] = hidden_all
    out[REASON_COL] = pd.Series(reason, index=df.index, dtype="string")
    return SuppressionResult(
        frame=out,
        primary=int((reason == PRIMARY).sum()),
        secondary=int((reason == SECONDARY).sum()),
        unsafe_totals=list(unsafe.values()),
    )
