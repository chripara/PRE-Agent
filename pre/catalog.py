"""Catalog grounding (US-PRE-E07-S03): only resources from the versioned catalog reach IMG.

How it works:
1. ``load_catalog`` reads ``data/catalog.yaml`` (keys ``catalog_version``, ``loras`` as
   ``[{id}]``, ``controlnet_types``, ``style_presets``) and rejects a malformed file.
2. ``check_requested`` runs before generation: a resource the user asked for in
   ``controls`` that is not in the catalog fails the request with RESOURCE_NOT_FOUND, so no
   model call is spent on it.
3. ``ground`` runs after validation: every ``lora[].id``, ``controlnet[].type`` and
   ``style_presets[]`` the model suggested is checked; unknown ones are dropped and logged in
   one ``catalog grounded`` record. A user-requested unknown that reaches ``ground`` still
   raises RESOURCE_NOT_FOUND (the check stays authoritative).
The catalog is not put into the system prompt (A-12); validation is the only gate.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from pre.constants import INVALID_INPUT, RESOURCE_NOT_FOUND
from pre.decision_log import DecisionLog
from pre.errors import PreError
from pre.schema import Controls, PreOutput

KEYS = {"catalog_version", "loras", "controlnet_types", "style_presets"}


@dataclass(frozen=True)
class Catalog:
    """Valid resource ids per kind, plus the catalog version logged with every run."""

    version: str
    loras: frozenset[str]
    controlnet_types: frozenset[str]
    style_presets: frozenset[str]


def _names(data: dict[str, Any], key: str) -> frozenset[str]:
    values = data[key]
    if not isinstance(values, list) or not all(isinstance(v, str) and v for v in values):
        raise PreError(INVALID_INPUT, f"catalog '{key}' must be a list of non-empty strings")
    return frozenset(values)


def load_catalog(path: Path) -> Catalog:
    """Load the versioned catalog.

    Does: reads the YAML file and checks its shape.
    Takes: path to ``catalog.yaml``.
    Returns: a frozen ``Catalog``.
    Fails with: INVALID_INPUT when keys are missing or unknown, the version is empty, or a
    list holds anything but non-empty strings (``loras``: objects with a non-empty ``id``).
    """
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict) or set(data) != KEYS:
        raise PreError(INVALID_INPUT, f"catalog must have keys {sorted(KEYS)}")
    if not isinstance(data["catalog_version"], str) or not data["catalog_version"]:
        raise PreError(INVALID_INPUT, "catalog_version must be a non-empty string")
    loras = data["loras"]
    if not isinstance(loras, list) or not all(isinstance(item, dict) for item in loras):
        raise PreError(INVALID_INPUT, "catalog 'loras' must be a list of {id} objects")
    return Catalog(
        version=data["catalog_version"],
        loras=_names({"loras": [item.get("id") for item in loras]}, "loras"),
        controlnet_types=_names(data, "controlnet_types"),
        style_presets=_names(data, "style_presets"),
    )


def _unknown_requested(requested: Controls, catalog: Catalog) -> dict[str, list[str]]:
    unknown = {
        "lora": sorted(set(requested.lora) - catalog.loras),
        "controlnet": sorted(set(requested.controlnet) - catalog.controlnet_types),
        "style_presets": sorted(set(requested.style_presets) - catalog.style_presets),
    }
    return {kind: ids for kind, ids in unknown.items() if ids}


def check_requested(requested: Controls, catalog: Catalog, log: DecisionLog) -> None:
    """Refuse a request that names a resource the catalog does not have.

    Does: compares ``controls.lora``, ``controls.controlnet`` and ``controls.style_presets``
    with the catalog; logs ``catalog rejected`` before raising.
    Takes: the request controls, the catalog and the decision log.
    Returns: nothing.
    Fails with: RESOURCE_NOT_FOUND, ``details``: ``{"unknown": {kind: [ids]},
    "catalog_version"}``.
    """
    unknown = _unknown_requested(requested, catalog)
    if unknown:
        log.record("catalog", "rejected", unknown=unknown, catalog_version=catalog.version)
        raise PreError(
            RESOURCE_NOT_FOUND,
            "requested resource is not in the catalog",
            {"unknown": unknown, "catalog_version": catalog.version},
        )


def ground(output: PreOutput, catalog: Catalog, requested: Controls, log: DecisionLog) -> PreOutput:
    """Drop every model-suggested resource that is not in the catalog.

    Does: keeps catalog items in their original order, removes the rest and logs one
    ``catalog grounded`` record with ``dropped`` per kind (empty when nothing was dropped).
    Takes: the validated output, the catalog, the request controls and the decision log.
    Returns: a new ``PreOutput`` with only catalog resources.
    Fails with: RESOURCE_NOT_FOUND when the user explicitly requested an unknown resource.
    """
    check_requested(requested, catalog, log)
    lora = [ref for ref in output.lora if ref.id in catalog.loras]
    controlnet = [ref for ref in output.controlnet if ref.type in catalog.controlnet_types]
    presets = [name for name in output.style_presets if name in catalog.style_presets]
    dropped = {
        "lora": [ref.id for ref in output.lora if ref.id not in catalog.loras],
        "controlnet": [r.type for r in output.controlnet if r.type not in catalog.controlnet_types],
        "style_presets": [n for n in output.style_presets if n not in catalog.style_presets],
    }
    log.record(
        "catalog",
        "grounded",
        catalog_version=catalog.version,
        dropped={kind: ids for kind, ids in dropped.items() if ids},
    )
    return output.model_copy(
        update={"lora": lora, "controlnet": controlnet, "style_presets": presets}
    )
