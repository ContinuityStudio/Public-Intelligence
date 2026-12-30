"""Which small-area cells to hide when totals of other areas are also published (INF-17).

A small cell (H3) can lie in two wards, so cells and wards do not add up to each other in a simple
way. This filter works with pieces: the reports of one cell in one ward. It assumes the worst: the
reader knows the total of every ward, every published cell and how that cell splits over its wards.

What the reader then still does not know is, per ward, the sum of its hidden pieces. The filter hides
more cells until every ward with a hidden cell has at least two of them, and their pieces add up to
at least `min_cell`. No combination of ward totals can then isolate a hidden cell: each ward total
that contains one of its pieces also contains a piece of another hidden cell.

A ward where no cell is left to hide is safe too, when its own total stays unknown. Either that total
is below `min_cell`, or its single hidden cell is large and is hidden only to protect another cell.
A total below `min_cell` stays unknown only if no longer period minus another gives it away. So such
a ward goes in `protect` for the other periods: its total can then not be added up from the cells.
"""

from __future__ import annotations

from collections.abc import Collection

import pandas as pd

from pi_platform.privacy.suppression import DEFAULT_MIN_CELL, PRIMARY, SECONDARY


def hidden_cells(
    pieces: pd.DataFrame, min_cell: int = DEFAULT_MIN_CELL, protect: Collection[str] = (),
) -> dict[str, str]:
    """`pieces` has the columns cell, area and count (above 0). Returns {hidden cell: reason}.

    Every area in `protect` gets hidden cells even when none of its own cells is small.
    """
    if min_cell < 2:
        raise ValueError("min_cell must be >= 2")
    if pieces["count"].isna().any() or (pieces["count"] <= 0).any():
        raise ValueError("every piece needs a count above 0")
    if pieces.duplicated(["cell", "area"]).any():
        raise ValueError("a cell and area may appear only once")
    totals = pieces.groupby("cell")["count"].sum().to_dict()
    by_area = {area: dict(zip(part["cell"], part["count"], strict=True)) for area, part in pieces.groupby("area")}
    reasons = {cell: PRIMARY for cell, total in totals.items() if total < min_cell}
    changed = True
    while changed:
        changed = False
        for area, cells in by_area.items():
            while True:
                hidden = [n for cell, n in cells.items() if cell in reasons]
                if not hidden and area not in protect:
                    break
                if len(hidden) >= 2 and sum(hidden) >= min_cell:
                    break
                shown = [cell for cell in cells if cell not in reasons]
                if not shown:
                    break
                # The smallest cell: least information lost. Ties go by name, so the result is stable.
                reasons[min(shown, key=lambda cell: (totals[cell], cell))] = SECONDARY
                changed = True
    return reasons
