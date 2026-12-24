from __future__ import annotations

import random
from pathlib import Path

import pandas as pd
import pytest

from pi_platform.privacy.suppression import (
    DEFAULT_MIN_CELL,
    PRIMARY,
    SECONDARY,
    min_cell_for,
    suppress,
)


def _reasons(frame: pd.DataFrame) -> list[str | None]:
    return [None if pd.isna(r) else r for r in frame["suppression"]]


def _one_row_table(counts: list[int]) -> pd.DataFrame:
    return pd.DataFrame({"ward": ["001"] * len(counts), "group": [f"g{i}" for i in range(len(counts))], "n": counts})


# --- threshold: at, below and above -------------------------------------------------


@pytest.mark.parametrize(
    ("count", "hidden"),
    [(0, False), (1, True), (4, True), (5, False), (6, False), (500, False)],
)
def test_primary_threshold_without_margins(count: int, hidden: bool):
    res = suppress(_one_row_table([count]), "n", margins=[], min_cell=5)
    row = res.frame.iloc[0]
    assert bool(row["suppressed"]) is hidden
    if hidden:
        assert pd.isna(row["n"]) and row["suppression"] == PRIMARY
    else:
        assert row["n"] == count and pd.isna(row["suppression"])


def test_custom_threshold_is_respected():
    res = suppress(_one_row_table([9, 10, 11]), "n", margins=[], min_cell=10)
    assert res.frame["suppressed"].tolist() == [True, False, False]


def test_suppressed_rows_are_kept_not_dropped():
    df = _one_row_table([3, 50, 60])
    res = suppress(df, "n", margins=[["ward"]])
    assert len(res.frame) == len(df)
    assert list(res.frame["group"]) == list(df["group"])


def test_input_frame_is_not_modified():
    df = _one_row_table([3, 50, 60])
    before = df.copy()
    suppress(df, "n", margins=[["ward"]])
    pd.testing.assert_frame_equal(df, before)


# --- complementary suppression ------------------------------------------------------


def test_single_hidden_cell_gets_a_complement():
    res = suppress(_one_row_table([3, 50, 40, 60]), "n", margins=[["ward"]])
    assert _reasons(res.frame) == [PRIMARY, None, SECONDARY, None]
    assert (res.primary, res.secondary) == (1, 1)


def test_two_hidden_cells_with_small_sum_get_another():
    # 1 + 2 = 3 < 5: the total would reveal that both are tiny, so hide one more.
    res = suppress(_one_row_table([1, 2, 30, 40]), "n", margins=[["ward"]])
    assert _reasons(res.frame) == [PRIMARY, PRIMARY, SECONDARY, None]


def test_two_hidden_cells_with_safe_sum_need_nothing_more():
    res = suppress(_one_row_table([3, 4, 30, 40]), "n", margins=[["ward"]])
    assert res.secondary == 0


def test_zero_counts_are_published():
    res = suppress(_one_row_table([0, 0, 30]), "n", margins=[["ward"]])
    assert res.frame["n"].tolist() == [0, 0, 30]


def test_group_with_nothing_left_to_hide_is_reported_unsafe():
    df = pd.DataFrame({"ward": ["001", "002", "002"], "group": ["a", "a", "b"], "n": [3, 30, 40]})
    res = suppress(df, "n", margins=[["ward"]])
    assert res.unsafe_totals == [{"margin": ["ward"], "key": {"ward": "001"}}]


def test_grand_total_margin():
    res = suppress(_one_row_table([3, 50, 60]), "n", margins=[[]])
    assert res.secondary == 1


@pytest.mark.parametrize(
    "bad",
    [
        pd.DataFrame({"ward": ["001"], "n": [None]}),
        pd.DataFrame({"ward": ["001"], "n": [-1]}),
    ],
)
def test_bad_counts_are_rejected(bad):
    with pytest.raises(ValueError):
        suppress(bad, "n", margins=[["ward"]])


def test_unknown_columns_are_rejected():
    with pytest.raises(KeyError):
        suppress(_one_row_table([3]), "missing", margins=[])
    with pytest.raises(KeyError):
        suppress(_one_row_table([3]), "n", margins=[["month"]])


# --- fixture case: totals are not back-calculable -----------------------------------


def _fixture() -> pd.DataFrame:
    """Ward x month x group counts shaped like the water-faults mart, with small cells."""
    wards = ["001", "002", "003", "004"]
    months = ["2026-01", "2026-02"]
    groups = ["supply_failure", "network_leak", "water_quality"]
    counts = [
        # 2026-01                2026-02
        12, 30, 2,               14, 28, 0,   # ward 001
        3, 41, 6,                9, 1, 7,     # ward 002
        25, 4, 11,               22, 35, 3,   # ward 003
        40, 52, 18,              2, 3, 19,    # ward 004
    ]
    rows = [
        {"ward": w, "month": m, "group": g}
        for w in wards
        for m in months
        for g in groups
    ]
    df = pd.DataFrame(rows)
    df["n"] = counts
    return df


MARGINS = [["ward", "month"], ["group", "month"], ["month"]]


def _published_totals(original: pd.DataFrame) -> dict[tuple, int]:
    """The totals a public page would show, computed from the true counts."""
    totals: dict[tuple, int] = {}
    for margin in MARGINS:
        if margin:
            for key, total in original.groupby(margin)["n"].sum().items():
                key = key if isinstance(key, tuple) else (key,)
                totals[(tuple(margin), key)] = int(total)
        else:
            totals[((), ())] = int(original["n"].sum())
    return totals


def _attack(published: pd.DataFrame, totals: dict[tuple, int]) -> dict[int, int]:
    """Repeatedly solve any margin group with exactly one unknown cell. Returns derived cells."""
    known = {i: int(v) for i, v in published["n"].items() if not pd.isna(v)}
    derived: dict[int, int] = {}
    progress = True
    while progress:
        progress = False
        for (margin, key), total in totals.items():
            if margin:
                mask = (published[list(margin)] == pd.Series(key, index=list(margin))).all(axis=1)
                idx = list(published.index[mask])
            else:
                idx = list(published.index)
            unknown = [i for i in idx if i not in known]
            if len(unknown) == 1:
                value = total - sum(known[i] for i in idx if i in known)
                known[unknown[0]] = value
                derived[unknown[0]] = value
                progress = True
    return derived


def test_fixture_has_small_cells_to_protect():
    df = _fixture()
    assert ((df["n"] > 0) & (df["n"] < DEFAULT_MIN_CELL)).sum() >= 5


def test_fixture_primary_suppression_alone_is_back_calculable():
    # Guards the test itself: without complementary suppression the attack works.
    df = _fixture()
    naive = df.copy()
    naive["n"] = naive["n"].astype("Int64").mask((df["n"] > 0) & (df["n"] < DEFAULT_MIN_CELL))
    assert _attack(naive, _published_totals(df))


def test_fixture_totals_are_not_back_calculable():
    df = _fixture()
    res = suppress(df, "n", margins=MARGINS)
    assert res.unsafe_totals == []
    assert _attack(res.frame, _published_totals(df)) == {}


def test_fixture_no_published_row_is_a_small_cell():
    res = suppress(_fixture(), "n", margins=MARGINS)
    published = res.frame["n"].dropna()
    assert not ((published > 0) & (published < DEFAULT_MIN_CELL)).any()


def test_fixture_every_hidden_group_sum_is_at_least_min_cell():
    df = _fixture()
    res = suppress(df, "n", margins=MARGINS)
    for margin in MARGINS:
        by = margin[0] if len(margin) == 1 else margin
        groups = df.groupby(by).groups.values() if margin else [df.index]
        for idx in groups:
            hidden = res.frame.loc[idx, "suppressed"]
            if hidden.any():
                assert hidden.sum() >= 2
                assert df.loc[idx][hidden]["n"].sum() >= DEFAULT_MIN_CELL


def test_result_is_stable():
    a = suppress(_fixture(), "n", margins=MARGINS).frame
    b = suppress(_fixture(), "n", margins=MARGINS).frame
    pd.testing.assert_frame_equal(a, b)


def test_attack_finds_nothing_on_random_tables():
    # Seeded sample of 3x3 tables with row, column and grand totals.
    rng = random.Random(20261224)
    values = [0, 1, 4, 5, 20]
    for _ in range(150):
        cells = [rng.choice(values) for _ in range(9)]
        df = pd.DataFrame(
            [{"r": r, "c": c} for r in range(3) for c in range(3)]
        )
        df["n"] = list(cells)
        margins = [["r"], ["c"], []]
        res = suppress(df, "n", margins=margins)
        if res.unsafe_totals:
            continue
        totals: dict[tuple, int] = {}
        for margin in margins:
            if margin:
                for key, total in df.groupby(margin)["n"].sum().items():
                    totals[(tuple(margin), (key,))] = int(total)
            else:
                totals[((), ())] = int(df["n"].sum())
        assert _attack(res.frame, totals) == {}, cells


# --- min_cell from question.yaml ----------------------------------------------------


def test_min_cell_defaults_to_5_for_the_real_product():
    assert min_cell_for("infrastructure") == 5


def test_min_cell_read_from_question_yaml(tmp_path: Path):
    (tmp_path / "p").mkdir()
    (tmp_path / "p" / "question.yaml").write_text("id: x\nmin_cell: 10\n")
    assert min_cell_for("p", root=tmp_path) == 10


@pytest.mark.parametrize("bad", ["1", "true", "'5'", "4.5"])
def test_min_cell_rejects_bad_values(tmp_path: Path, bad: str):
    (tmp_path / "p").mkdir()
    (tmp_path / "p" / "question.yaml").write_text(f"id: x\nmin_cell: {bad}\n")
    with pytest.raises(ValueError):
        min_cell_for("p", root=tmp_path)
