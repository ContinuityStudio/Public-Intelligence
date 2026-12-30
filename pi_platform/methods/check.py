"""methods-check: every methods.md explains the bias of each source its topic pack uses (PLT-10).

A topic pack lists its registry sources under `sources` in question.yaml. Its methods.md needs
one non-empty section per source, headed `## Source bias: <source_id>`. Topic packs without a
methods.md are skipped until they have one.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from pi_platform.config import domains_dir

HEADING = re.compile(r"^##[ \t]+Source bias:[ \t]*`?([a-z0-9_]+)`?[ \t]*$", re.IGNORECASE)
SECTION_END = re.compile(r"^#{1,2}[ \t]")


def bias_sections(text: str) -> dict[str, str]:
    """source_id -> body of its `## Source bias: <source_id>` section."""
    sections: dict[str, list[str]] = {}
    current: str | None = None
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        elif not in_fence:
            if m := HEADING.match(line):
                current = m.group(1).lower()
                sections.setdefault(current, [])
                continue
            if SECTION_END.match(line):
                current = None
        if current is not None:
            sections[current].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


def check_pack(pack: Path) -> list[str]:
    question = pack / "question.yaml"
    if not question.is_file():
        return [f"{pack.name}: methods.md exists but question.yaml does not"]
    sources = (yaml.safe_load(question.read_text(encoding="utf-8")) or {}).get("sources") or []
    if not sources:
        return [f"{pack.name}: question.yaml lists no `sources`, so source bias cannot be checked"]
    sections = bias_sections((pack / "methods.md").read_text(encoding="utf-8"))
    return [
        f"{pack.name}: methods.md needs a non-empty section '## Source bias: {sid}'"
        for sid in sources
        if not sections.get(sid)
    ]


def run(root: Path | None = None) -> int:
    root = root or domains_dir()
    code = 0
    for pack in sorted(p for p in root.iterdir() if p.is_dir()):
        if not (pack / "methods.md").is_file():
            print(f"skip  {pack.name}: no methods.md yet")
            continue
        errors = check_pack(pack)
        for e in errors:
            print(f"FAIL {e}")
            code = 1
        if not errors:
            print(f"ok  {pack.name}")
    return code
