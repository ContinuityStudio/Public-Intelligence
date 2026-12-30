"""Checks every sentence a model writes from claims (02 §3 E).

- Each sentence cites exactly one claim that was given to the model, as [[c:12]]. One claim, not
  several, so a figure cannot drift from one ward to another inside a sentence.
- Every number appears in the text of that claim.
- The wording is no stronger than the level of that claim.

This is a word list, not a judge: it blocks known wordings and cannot prove that a sentence is fair.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

MARKER = re.compile(r"\[\[c:(\d+)\]\]")
SENTENCE = re.compile(r"(?<=[.!?])\s+(?!\[\[)|\n+")
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
NUMBER_WORDS = re.compile(
    r"\b(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|dozens?|hundreds?|thousands?|millions?|half|"
    r"quarter|twice|double[ds]?|triple[ds]?|most|least|majority|highest|lowest|average)\b",
    re.IGNORECASE,
)
# Wording that needs an explanation-level claim, approved by a named person.
EXPLANATION = re.compile(
    r"\b(?:caus\w+|because|led to|leads? to|due to|result(?:ed|s)? (?:in|from)|blam\w+|corrupt\w*|fraud\w*|"
    r"negligen\w+|neglect\w*|discriminat\w+|fail(?:ed|ure|ing)s? (?:to|of)|responsible for|thanks to)\b",
    re.IGNORECASE,
)
# Wording that needs at least an association.
ASSOCIATION = re.compile(
    r"\b(?:associated with|linked to|correlat\w+|related to|goes with|go with|worse than|better than|more than|"
    r"less than|fewer than|higher than|lower than|compared (?:with|to))\b",
    re.IGNORECASE,
)
# Reports measure reporting. No level of claim turns them into service quality.
NEVER = re.compile(r"\b(?:more|fewer|less|reliable|unreliable) (?:outages?|water supply|service)\b", re.IGNORECASE)


def sentences(text: str) -> list[str]:
    return [s.strip() for s in SENTENCE.split(text) if s.strip()]


def _numbers(text: str) -> set[str]:
    return {n.replace(",", "") for n in NUMBER.findall(text)}


def citation_rate(text: str, claim_ids: Iterable[int]) -> float:
    known, found = set(claim_ids), sentences(text)
    good = sum(bool(ids := {int(i) for i in MARKER.findall(s)}) and ids <= known for s in found)
    return good / len(found) if found else 0.0


def violations(text: str, claims: list[dict[str, Any]]) -> list[str]:
    """One line per broken rule, worded so the model can correct it. Empty means the text may be shown."""
    by_id = {c["claim_id"]: c for c in claims}
    problems = [] if sentences(text) else ["the text is empty"]
    for n, sentence in enumerate(sentences(text), 1):
        cited = {int(i) for i in MARKER.findall(sentence)}
        words = MARKER.sub("", sentence)
        if len(cited) != 1:
            problems.append(f"sentence {n}: cite exactly one claim, found {len(cited)}")
            continue
        [cid] = cited
        if cid not in by_id:
            problems.append(f"sentence {n}: claim {cid} was not provided")
            continue
        claim = by_id[cid]
        if extra := sorted(_numbers(words) - _numbers(claim["text"])):
            problems.append(f"sentence {n}: {', '.join(extra)} is not in claim {cid}")
        for word in NUMBER_WORDS.findall(words):
            if not re.search(rf"\b{word}\b", claim["text"], re.IGNORECASE):
                problems.append(f"sentence {n}: '{word}' is a quantity that is not in claim {cid}")
        for pattern, allowed in ((EXPLANATION, {"explanation"}), (ASSOCIATION, {"association", "explanation"}),
                                 (NEVER, set())):
            if (hit := pattern.search(words)) and claim["level"] not in allowed:
                problems.append(f"sentence {n}: '{hit[0]}' is stronger than claim {cid}, which is an {claim['level']}")
    return problems
