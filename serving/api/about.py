"""What the website says about its sources and methods (PLT-42). It comes from the registry and the topic
packs, so nobody copies it by hand. These are facts about the project, not findings, so no gate applies."""

from __future__ import annotations

from pi_platform.config import domains_dir
from pi_platform.registry.licences import load_licences
from serving.api import screens as s
from serving.api.store import Store, question


def sources(store: Store) -> s.SourcesResponse:
    licences, fetched = load_licences(), store.fetched_by_source()
    return s.SourcesResponse(sources=[
        s.SourcePage(
            **ref.model_dump(),
            licence_status=entry.status if (entry := licences.get(ref.licence)) else "not_reviewed",
            licence_note=entry.note.strip() if entry else "",
            legal_basis=spec.legal_basis, updated=spec.cadence, geography=spec.geography,
            time_detail=spec.temporal_grain, personal_data=spec.personal_data,
            fields=list(spec.staging.columns), notes=spec.quality_notes.strip(), fetched=fetched.get(ref.source_id),
        )
        for ref in store.sources(set(store.registry)) for spec in [store.registry[ref.source_id]]
    ])


def methods() -> s.MethodsResponse:
    """One entry for each topic pack that has a methods.md. The text itself is in that file."""
    found = []
    for page in sorted(domains_dir().glob("*/methods.md")):
        q = question(page.parent.name)
        gate = (q.get("gates") or {}).get("method") or {}
        found.append(s.MethodPage(
            pack=page.parent.name, version=str(q["version"]), updated=q["updated"], status=q["status"],
            reviewed_by=(gate.get("domain_reviewer") or None) if gate.get("status") == "pass" else None,
            sources=q.get("sources") or [],
        ))
    return s.MethodsResponse(methods=found)
