"""Did a count of reports change between two periods of equal length? (INF-06)

Each count is treated as a Poisson count. Its interval uses Byar's approximation, which stays
close to the exact Poisson interval even for small counts and needs no statistics library.
A change is marked only when the two intervals do not overlap. That is stricter than a test at the
same level, so small real changes are missed on purpose rather than noise being called a change.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from statistics import NormalDist
from typing import Literal

Direction = Literal["up", "down", "no_clear_change", "too_few_reports"]


@dataclass(frozen=True)
class Interval:
    low: float
    high: float

    def scaled(self, factor: float) -> Interval:
        return Interval(self.low * factor, self.high * factor)


def poisson_interval(count: int, level: float = 0.9) -> Interval:
    if count < 0:
        raise ValueError("count must not be negative")
    if not 0 < level < 1:
        raise ValueError("level must be between 0 and 1")
    z = NormalDist().inv_cdf(0.5 + level / 2)
    low = 0.0 if count == 0 else count * (1 - 1 / (9 * count) - z / (3 * sqrt(count))) ** 3
    n = count + 1
    return Interval(max(low, 0.0), n * (1 - 1 / (9 * n) + z / (3 * sqrt(n))) ** 3)


def _compare(before: Interval, after: Interval) -> Direction:
    if after.low > before.high:
        return "up"
    if after.high < before.low:
        return "down"
    return "no_clear_change"


def direction(
    before: int,
    after: int,
    *,
    level: float,
    min_reports: int,
    placed_before: float = 1.0,
    placed_after: float = 1.0,
) -> Direction:
    """`placed_*` is the share of all reports, citywide, that could be placed in an area.

    When that share changes, area counts change even if people report as before. So a change must
    show both in the counts as they are and after dividing them by the share.
    """
    if not (0 < placed_before <= 1 and 0 < placed_after <= 1):
        raise ValueError("placed shares must be above 0 and at most 1")
    if before < min_reports or after < min_reports:
        return "too_few_reports"
    a, b = poisson_interval(before, level), poisson_interval(after, level)
    plain = _compare(a, b)
    adjusted = _compare(a.scaled(1 / placed_before), b.scaled(1 / placed_after))
    return plain if plain == adjusted else "no_clear_change"
