"""Writes the data that the website is built from (PLT-34).

    uv run pi web-data             # released findings only
    uv run pi web-data --preview   # drafts too, for local review

The website is static, so its pages are made from the answers of the read-only API. This runs that API in
the same process and saves its answers. A page therefore never shows anything that the API would not.

An answer that does not exist (nothing published yet, for example) is listed in `build.json` under
`missing` with its reason, and the page says so.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from pi_platform.web_check import DRAFT_MARKER
from serving.api.app import create_app
from serving.api.places import WATER
from serving.api.store import question

MANIFEST = "build.json"


class Export:
    def __init__(self, client: TestClient, folder: Path):
        self.client, self.folder = client, folder
        self.missing: dict[str, str] = {}

    def save(self, name: str, path: str, **params: Any) -> Any:
        """Saves one answer as `<name>.json`. None when the API has no answer."""
        response = self.client.get(path, params=params)
        if response.status_code in (404, 503):
            self.missing[name] = response.json()["detail"]
            return None
        response.raise_for_status()
        (self.folder / f"{name}.json").write_text(response.text, encoding="utf-8")
        return response.json()


def export(warehouse: str, folder: Path, preview: bool) -> dict[str, Any]:
    if folder.exists():
        if any(folder.iterdir()) and not (folder / MANIFEST).exists():
            raise FileExistsError(f"{folder} holds files that this command did not write")
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    with TestClient(create_app(warehouse, preview=preview)) as client:
        out = Export(client, folder)
        wards = out.save("wards", "/wards")
        out.save("places", "/places")
        signals = out.save("signals", "/signals")
        covered = out.save("coverage", "/coverage")
        topics = [t["topic"] for t in covered["topics"] if t["topic"]["topic_id"] != WATER] if covered else []
        out.save("corrections", "/corrections", limit=5000)
        out.save("sources", "/sources")
        out.save("methods", "/methods")
        for group in question()["measure_group_labels"]:
            out.save(f"comparison-{group}", "/comparison", measure_group=group)
            out.save(f"months-{group}", "/ward-months", measure_group=group)
        for signal in signals["signals"] if signals else []:
            place, group = signal["place"], signal["measure"]["measure_group"]
            out.save(f"explanations-{place['place_id'].rsplit(':', 1)[-1]}-{group}", "/explanations",
                     place_id=place["place_id"], measure_group=group)
        claims: set[int] = set()
        for ward in wards["features"] if wards else []:
            code, name = ward["properties"]["ward_code"], ward["properties"]["name"]
            out.save(f"series-{code}", "/series", place_id=ward["id"])
            out.save(f"intensity-{code}", "/indicators/reporting_intensity.v1", place_id=ward["id"], limit=1000)
            for group in question()["measure_group_labels"]:
                out.save(f"areas-{code}-{group}", "/areas", place_id=ward["id"], measure_group=group)
                out.save(f"figure-{code}-{group}", "/series/proof", place_id=ward["id"], measure_group=group)
            out.save(f"events-{code}", "/events", place_id=ward["id"], topic_id=WATER)
            out.save(f"connections-{code}", "/connections", place_id=ward["id"], topic_id=WATER)
            found = out.save(f"search-{code}", "/search", q=f"water in {name}")
            for topic in topics:
                out.save(f"gap-{topic['topic_id']}-{code}", "/search", q=f"{topic['label']} in {name}")
            claims |= {c["claim_id"] for c in found["claims"]} if found else set()
        for claim in sorted(claims):
            out.save(f"proof-{claim}", f"/claims/{claim}/proof")
    manifest = {"mode": "preview" if preview else "public", "missing": out.missing,
                "groups": question()["measure_group_labels"], **({"marker": DRAFT_MARKER} if preview else {})}
    (folder / MANIFEST).write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")
    return manifest


def run(warehouse: str, out: str, preview: bool) -> int:
    folder = Path(out)
    try:
        manifest = export(warehouse, folder, preview)
    except FileExistsError as exc:
        print(f"FAIL {exc}")
        return 2
    print(f"ok  {len(list(folder.iterdir())) - 1} answers in {folder} ({manifest['mode']}), "
          f"{len(manifest['missing'])} not available")
    return 0
