"""taxonomy-check: validate taxonomy/topics.yaml.

Fails on duplicate topic ids, duplicate synonyms (within or across topics, and
against another topic's id or label), unknown or cyclic parent topics, unknown
topic packs, and topic_indicator rows that name a missing topic or a contract
file that does not exist under domains/<product>/contracts/.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from pi_platform.config import domains_dir, products_dir, taxonomy_path
from pi_platform.taxonomy.schema import Taxonomy, load_taxonomy, normalise_term


@dataclass
class TaxonomyCheckResult:
    topics: int = 0
    indicators: int = 0
    errors: list[str] = field(default_factory=list)


def known_topic_packs(root: Path) -> set[str]:
    """Pack slugs from folders named <NN>-<pack>, e.g. 05-infrastructure -> infrastructure."""
    packs: set[str] = set()
    for d in root.iterdir():
        if d.is_dir():
            prefix, _, slug = d.name.partition("-")
            if prefix.isdigit() and slug:
                packs.add(slug)
    return packs


def _check_topics(tax: Taxonomy, packs: set[str] | None) -> list[str]:
    errors: list[str] = []
    ids: set[str] = set()
    for t in tax.topics:
        if t.topic_id in ids:
            errors.append(f"duplicate topic_id '{t.topic_id}'")
        ids.add(t.topic_id)
        if packs is not None and t.topic_pack not in packs:
            errors.append(f"{t.topic_id}: unknown topic_pack '{t.topic_pack}' (known: {', '.join(sorted(packs))})")

    # Every term a topic answers to: its id, its label and its synonyms.
    owner: dict[str, str] = {}
    for t in tax.topics:
        own_terms = {normalise_term(t.topic_id), normalise_term(t.label)}
        seen_here: set[str] = set()
        for raw in t.synonyms:
            term = normalise_term(raw)
            if term in seen_here:
                errors.append(f"{t.topic_id}: synonym '{raw}' is listed twice")
            seen_here.add(term)
        for term in sorted(own_terms | seen_here):
            other = owner.get(term)
            if other is not None and other != t.topic_id:
                errors.append(f"synonym '{term}' is used by both '{other}' and '{t.topic_id}'")
            else:
                owner[term] = t.topic_id

    by_id = tax.by_id()
    for t in tax.topics:
        if t.parent_id is None:
            continue
        if t.parent_id not in by_id:
            errors.append(f"{t.topic_id}: unknown parent topic '{t.parent_id}'")
            continue
        seen = {t.topic_id}
        cur = by_id[t.parent_id]
        while cur is not None:
            if cur.topic_id in seen:
                errors.append(f"{t.topic_id}: parent chain has a cycle through '{cur.topic_id}'")
                break
            seen.add(cur.topic_id)
            cur = by_id.get(cur.parent_id) if cur.parent_id else None
    return errors


def _check_indicators(tax: Taxonomy, domains_root: Path) -> list[str]:
    errors: list[str] = []
    ids = set(tax.by_id())
    seen: set[tuple[str, str, int]] = set()
    for row in tax.topic_indicators:
        ref = f"{row.topic_id} -> {row.indicator_contract} v{row.version}"
        key = (row.topic_id, row.indicator_contract, row.version)
        if key in seen:
            errors.append(f"topic_indicator {ref}: listed twice")
        seen.add(key)
        if row.topic_id not in ids:
            errors.append(f"topic_indicator {ref}: unknown topic '{row.topic_id}'")
        path = row.contract_path(domains_root)
        if not path.is_file():
            errors.append(f"topic_indicator {ref}: contract file not found at {path}")
    return errors


def check_taxonomy(
    path: Path | None = None,
    domains_root: Path | None = None,
    products_root: Path | None = None,
) -> TaxonomyCheckResult:
    path = path or taxonomy_path()
    domains_root = domains_root or domains_dir()
    products_root = products_root or products_dir()
    result = TaxonomyCheckResult()
    try:
        tax = load_taxonomy(path)
    except Exception as exc:
        result.errors.append(f"{path.name}: {exc}")
        return result
    result.topics = len(tax.topics)
    result.indicators = len(tax.topic_indicators)
    if not products_root.is_dir():
        # Fail rather than skip, so the pack check cannot switch itself off.
        result.errors.append(f"topic pack folder not found at {products_root}")
        packs = None
    else:
        packs = known_topic_packs(products_root)
    result.errors.extend(_check_topics(tax, packs))
    result.errors.extend(_check_indicators(tax, domains_root))
    return result


def run(path: Path | None = None) -> int:
    result = check_taxonomy(path)
    if result.errors:
        for err in result.errors:
            print(f"FAIL {err}")
        return 1
    print(f"ok  {result.topics} topic(s), {result.indicators} topic_indicator row(s)")
    return 0
