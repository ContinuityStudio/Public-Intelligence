"""Keyword interpretation, used when the model is off, unreachable or declines.

It proposes only words it finds in the gazetteer and the taxonomy, so it misses misspellings and most
phrasing the lists do not hold. It is also the baseline the model has to beat in the evals.
"""

from __future__ import annotations

import calendar
import re

import duckdb

from ai.query.resolve import topic_terms
from ai.query.schema import Proposal, ProposedPeriod, ProposedTerm
from pi_platform.gazetteer.store import ALIAS_TABLE, PLACE_TABLE, GazetteerError, normalise
from pi_platform.taxonomy.schema import Taxonomy

MONTHS = {name.casefold(): i for i, name in enumerate(calendar.month_name) if name} | {
    "januarie": 1, "februarie": 2, "maart": 3, "mei": 5, "junie": 6, "julie": 7, "augustus": 8,
    "oktober": 10, "desember": 12,
}  # fmt: skip
QUARTERS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "last": 4}
INTENTS = (
    ("sources", r"\bsources?\b|\bdatasets?\b|\bevidence\b|\bcome from\b|\bbased on\b"),
    ("money", r"\bspen[dt]\w*|\bbudget\w*|\bcosts?\b|\btariffs?\b|\bbegroting\b|\buitgawes\b"),
    ("comparison", r"\bcompare\w*|\bversus\b|\bvs\b|\bthan\b|\brank\b|\bhigher\b|\bwhich (?:ward|suburb|area|had)\b"),
    ("trend", r"\btrend\b|\brising\b|\bfalling\b|\bincreased?\b|\bmonthly\b|\bby month\b|\bover time\b|\bchanged?\b"
              r"|\bgoing up\b|\bmore common\b|\bbetween \d{4} and \d{4}\b"),
)  # fmt: skip
WORD = re.compile(r"[^\W_][\w'-]*")
MAX_WORDS = 7


def _singular(words: str) -> str:
    return " ".join(w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words.split())


def _spans(words: list[str], known: set[str], form) -> list[tuple[int, int]]:
    """Longest matches first, left to right, never overlapping."""
    found, i = [], 0
    while i < len(words):
        for n in range(min(MAX_WORDS, len(words) - i), 0, -1):
            if form(" ".join(words[i : i + n])) in known:
                found.append((i, i + n))
                i += n
                break
        else:
            i += 1
    return found


def _is_name(word: str) -> bool:
    return word[0].isupper() and word.casefold() not in MONTHS and not any(c.isdigit() for c in word)


def _places(con: duckdb.DuckDBPyConnection, words: list[str], topic_words: set[int]) -> list[str]:
    known = {normalise(r[0]) for r in con.execute(f"select canonical_name from {PLACE_TABLE}").fetchall()}
    try:
        known |= {r[0] for r in con.execute(f"select alias_norm from {ALIAS_TABLE}").fetchall()}
    except duckdb.CatalogException as exc:
        raise GazetteerError("alias table missing; run `pi gazetteer build` first") from exc
    # isiXhosa locative: eLanga is 'in Langa'.
    words = [w[1:] if len(w) > 2 and w[0] == "e" and w[1].isupper() else w for w in words]
    taken = {i for a, b in _spans(words, known, normalise) for i in range(a, b)}
    # A capitalised word that is no topic is part of a name, so 'Parow West' is not read as Parow
    # and 'Polokwane Ward 12' is not read as Ward 12. The first word is capitalised anyway.
    taken |= {i for i, w in enumerate(words) if i > 0 and i not in topic_words and _is_name(w)}
    # A ward number stays with its place even when we do not know that ward.
    taken |= {
        j for i in range(len(words) - 1) if words[i].casefold() in ("ward", "wyk") and words[i + 1].isdigit()
        for j in (i, i + 1)
    }  # fmt: skip
    out: list[list[str]] = []
    last = None
    starts = {a for a, _ in _spans(words, known, normalise)}
    for i in sorted(taken):
        touching = last == i - 1
        splits = i in starts and touching and normalise(" ".join(out[-1])) in known and words[i].casefold() != "ward"
        if touching and not splits:
            out[-1].append(words[i])
        else:
            out.append([words[i]])
        last = i
    return [" ".join(p) for p in out]


def _period(text: str) -> ProposedPeriod | None:
    month = "|".join(MONTHS)
    points = [
        (int(y), MONTHS.get(m) if m else None) for m, y in re.findall(rf"(?:\b({month}) )?\b(20\d\d)\b", text)
    ]
    if not points:
        return None
    (y1, m1), (y2, m2) = points[0], points[-1]
    if q := re.search(rf"\b({'|'.join(QUARTERS)}) quarter of 20\d\d", text):
        m2 = QUARTERS[q[1]] * 3
        m1 = m2 - 2
    last = m2 or 12
    return ProposedPeriod(
        start=f"{y1}-{m1 or 1:02d}-01", end=f"{y2}-{last:02d}-{calendar.monthrange(y2, last)[1]:02d}"
    )


def propose(con: duckdb.DuckDBPyConnection, query: str, taxonomy: Taxonomy) -> Proposal:
    words = WORD.findall(query)
    text = normalise(query)
    intent = next((name for name, pattern in INTENTS if re.search(pattern, text)), "overview")

    terms = {_singular(normalise(t)): topic for t, topic in topic_terms(taxonomy).items()}
    spans = _spans(words, set(terms), lambda s: _singular(normalise(s)))
    topics = [ProposedTerm(typed=" ".join(words[a:b]), proposed=None) for a, b in spans]
    for t, (a, b) in zip(topics, spans, strict=True):
        t.proposed = terms[_singular(normalise(" ".join(words[a:b])))]
    if (money := re.search(dict(INTENTS)["money"], text)) and all(t.proposed != "municipal_spending" for t in topics):
        topics.append(ProposedTerm(typed=money[0], proposed="municipal_spending"))

    topic_words = {i for a, b in spans for i in range(a, b)}
    places = [ProposedTerm(typed=p, proposed=None) for p in _places(con, words, topic_words)]
    return Proposal(places=places, topics=topics, period=_period(text), intent=intent)
