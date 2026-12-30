"""Checks a production build of the website before it can be published.

Fails when the build holds sample data or unreleased drafts. The sample files in apps/web/fixtures/ carry a
marker, and so does every page of a build made from a preview export (`pi web-data --preview`).
"""

from __future__ import annotations

from pathlib import Path

SAMPLE_MARKER = "SAMPLE-DATA-NOT-A-FINDING"
DRAFT_MARKER = "DRAFT-DATA-NOT-RELEASED"


def find_marked(build: Path, marker: str) -> list[str]:
    return [str(p.relative_to(build)) for p in sorted(build.rglob("*"))
            if p.is_file() and marker.encode() in p.read_bytes()]


def run(build: str) -> int:
    folder = Path(build)
    if not folder.is_dir() or not any(folder.rglob("*.html")):
        print(f"FAIL {build}: no build found")
        return 2
    failed = False
    for marker, what in ((SAMPLE_MARKER, "sample data"), (DRAFT_MARKER, "drafts that are not released")):
        found = find_marked(folder, marker)
        failed = failed or bool(found)
        for name in found[:10]:
            print(f"FAIL {name}: contains {what}")
        if len(found) > 10:
            print(f"FAIL … and {len(found) - 10} more files")
        if not found:
            print(f"ok  no {what} in the build")
    return int(failed)
