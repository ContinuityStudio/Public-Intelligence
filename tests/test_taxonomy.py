from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from pi_platform import cli
from pi_platform.config import taxonomy_path
from pi_platform.taxonomy.check import check_taxonomy, known_topic_packs
from pi_platform.taxonomy.schema import load_taxonomy, normalise_term

GOLD_SET = Path(__file__).parents[1] / "ai" / "evals" / "search" / "query_interpretation.yaml"


def _topic(topic_id: str, synonyms: list[str], parent_id: str | None = None, pack: str = "infrastructure") -> dict:
    return {
        "topic_id": topic_id,
        "label": topic_id.replace("_", " ").capitalize(),
        "parent_id": parent_id,
        "topic_pack": pack,
        "synonyms": synonyms,
    }


def _row(topic_id: str, version: int) -> dict:
    return {"topic_id": topic_id, "indicator_contract": "infrastructure/water_fault_reports", "version": version}


@pytest.fixture
def roots(tmp_path: Path) -> dict[str, Path]:
    products = tmp_path / "products"
    (products / "05-infrastructure").mkdir(parents=True)
    (products / "04-civic-spending").mkdir()
    domains = tmp_path / "domains"
    (domains / "infrastructure" / "contracts").mkdir(parents=True)
    return {"tmp": tmp_path, "products": products, "domains": domains}


def _check(roots: dict[str, Path], topics: list[dict], indicators: list[dict] | None = None):
    path = roots["tmp"] / "topics.yaml"
    path.write_text(
        yaml.safe_dump({"version": 1, "topics": topics, "topic_indicators": indicators or []}),
        encoding="utf-8",
    )
    return check_taxonomy(path, domains_root=roots["domains"], products_root=roots["products"])


def test_repo_taxonomy_passes():
    res = check_taxonomy()
    assert res.errors == []
    assert res.topics >= 4


def test_repo_taxonomy_seeds_phase_1_topics():
    ids = set(load_taxonomy(taxonomy_path()).by_id())
    assert {"water_and_sanitation", "service_requests", "municipal_spending", "electricity"} <= ids


def test_gold_set_topics_are_taxonomy_keys():
    # The AI-03 gold set labels topics with a closed list until the taxonomy
    # landed; the two must not drift apart.
    gold = yaml.safe_load(GOLD_SET.read_text(encoding="utf-8"))
    ids = set(load_taxonomy(taxonomy_path()).by_id())
    assert set(gold["closed_topics"]) <= ids


def test_valid_taxonomy_with_parent_and_indicator(roots):
    (roots["domains"] / "infrastructure" / "contracts" / "water_fault_reports.v1.yaml").write_text("name: x\n")
    res = _check(
        roots,
        [_topic("water_and_sanitation", ["water"]), _topic("sewerage", ["sewer"], parent_id="water_and_sanitation")],
        [_row("water_and_sanitation", 1)],
    )
    assert res.errors == []
    assert (res.topics, res.indicators) == (2, 1)


def test_duplicate_synonym_across_topics_fails(roots):
    res = _check(roots, [_topic("water_and_sanitation", ["Burst  Pipe"]), _topic("electricity", ["burst pipe"])])
    assert any("'burst pipe' is used by both" in e for e in res.errors)


def test_synonym_matching_another_topics_id_or_label_fails(roots):
    res = _check(roots, [_topic("water_and_sanitation", ["electricity"]), _topic("electricity", ["power"])])
    assert any("'electricity' is used by both" in e for e in res.errors)


def test_synonym_listed_twice_in_one_topic_fails(roots):
    res = _check(roots, [_topic("electricity", ["power", "POWER"])])
    assert any("listed twice" in e for e in res.errors)


def test_duplicate_topic_id_fails(roots):
    res = _check(roots, [_topic("electricity", ["power"]), _topic("electricity", ["krag"])])
    assert any("duplicate topic_id 'electricity'" in e for e in res.errors)


def test_unknown_parent_fails(roots):
    res = _check(roots, [_topic("sewerage", ["sewer"], parent_id="water_and_sanitation")])
    assert any("unknown parent topic 'water_and_sanitation'" in e for e in res.errors)


def test_parent_cycle_fails(roots):
    res = _check(roots, [_topic("a_topic", ["a"], parent_id="b_topic"), _topic("b_topic", ["b"], parent_id="a_topic")])
    assert any("cycle" in e for e in res.errors)


def test_unknown_topic_pack_fails(roots):
    res = _check(roots, [_topic("electricity", ["power"], pack="energy")])
    assert any("unknown topic_pack 'energy'" in e for e in res.errors)


def test_missing_products_folder_fails_instead_of_skipping(roots):
    path = roots["tmp"] / "topics.yaml"
    path.write_text(yaml.safe_dump({"version": 1, "topics": [_topic("electricity", ["power"])]}), encoding="utf-8")
    res = check_taxonomy(path, domains_root=roots["domains"], products_root=roots["tmp"] / "nope")
    assert any("topic pack folder not found" in e for e in res.errors)


def test_topic_indicator_with_missing_contract_fails(roots):
    res = _check(
        roots,
        [_topic("water_and_sanitation", ["water"])],
        [_row("water_and_sanitation", 2)],
    )
    assert any("contract file not found" in e and "water_fault_reports.v2.yaml" in e for e in res.errors)


def test_topic_indicator_with_unknown_topic_or_duplicate_row_fails(roots):
    (roots["domains"] / "infrastructure" / "contracts" / "water_fault_reports.v1.yaml").write_text("name: x\n")
    row = {"topic_id": "roads", "indicator_contract": "infrastructure/water_fault_reports", "version": 1}
    res = _check(roots, [_topic("water_and_sanitation", ["water"])], [row, row])
    assert any("unknown topic 'roads'" in e for e in res.errors)
    assert any("listed twice" in e for e in res.errors)


def test_schema_errors_are_reported_not_raised(roots):
    path = roots["tmp"] / "topics.yaml"
    path.write_text("version: 1\ntopics:\n  - topic_id: Bad-Id\n    label: x\n    topic_pack: infrastructure\n")
    res = check_taxonomy(path, domains_root=roots["domains"], products_root=roots["products"])
    assert len(res.errors) == 1 and "snake_case" in res.errors[0]


def test_known_topic_packs_strips_number_prefix(roots):
    (roots["products"] / "README.md").write_text("x")
    assert known_topic_packs(roots["products"]) == {"infrastructure", "civic-spending"}


def test_normalise_term():
    assert normalise_term("  Water_and   SANITATION ") == "water and sanitation"
    assert normalise_term("Load-Shedding") == normalise_term("load shedding") == "load shedding"
    assert normalise_term("stage 4 / load–shedding") == "stage 4 load shedding"


def test_hyphen_variant_counts_as_overlap(tmp_path, roots):
    path = tmp_path / "topics.yaml"
    path.write_text(
        "version: 1\ntopics:\n"
        "  - topic_id: a\n    label: A\n    topic_pack: infrastructure\n    synonyms: [load-shedding]\n"
        "  - topic_id: b\n    label: B\n    topic_pack: infrastructure\n    synonyms: [load shedding]\n"
    )
    res = check_taxonomy(path, domains_root=roots["domains"], products_root=roots["products"])
    assert res.errors == ["synonym 'load shedding' is used by both 'a' and 'b'"]


def test_cli_taxonomy_check(capsys):
    assert cli.main(["taxonomy-check"]) == 0
    assert capsys.readouterr().out.startswith("ok  ")
