"""Checks a production build of the website before it can be published.

Fails when the build holds sample data. The sample files in apps/web/fixtures/ carry a marker for this.
"""

from __future__ import annotations

from pathlib import Path

SAMPLE_MARKER = "SAMPLE-DATA-NOT-A-FINDING"


def find_samples(build: Path) -> list[str]:
    return [str(p.relative_to(build)) for p in sorted(build.rglob("*"))
            if p.is_file() and SAMPLE_MARKER.encode() in p.read_bytes()]


def run(build: str) -> int:
    folder = Path(build)
    if not folder.is_dir() or not any(folder.rglob("*.html")):
        print(f"FAIL {build}: no build found")
        return 2
    found = find_samples(folder)
    for name in found:
        print(f"FAIL {name}: contains sample data")
    if not found:
        print("ok  no sample data in the build")
    return 1 if found else 0
