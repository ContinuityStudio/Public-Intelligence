from __future__ import annotations

from pathlib import Path

import yaml

from pi_platform.config import registry_dir
from pi_platform.registry.schema import SourceSpec


def load_registry(directory: Path | None = None) -> dict[str, SourceSpec]:
    directory = directory or registry_dir()
    specs: dict[str, SourceSpec] = {}
    for path in sorted(directory.glob("*.yaml")):
        spec = SourceSpec.model_validate(yaml.safe_load(path.read_text()))
        if spec.id != path.stem:
            raise ValueError(f"{path.name}: id '{spec.id}' must match file name")
        specs[spec.id] = spec
    return specs


def get_source(source_id: str, directory: Path | None = None) -> SourceSpec:
    registry = load_registry(directory)
    if source_id not in registry:
        raise KeyError(f"Source '{source_id}' is not in the registry. Not on the list = not fetched.")
    return registry[source_id]
