"""Reactions to the events of module 25 (declared in omni_manifest.yaml: events.consumes)."""
from __future__ import annotations

import logging

from . import interop, services

log = logging.getLogger("omni.analytic")


def on_entry_posted(event: str, payload: dict) -> None:
    """A01 — distribute the new entry; a reversal entry is handled by on_entry_reversed (RG05)."""
    entry_id, entity_id = payload.get("entry_id"), payload.get("entity_id")
    if not entry_id or not entity_id or interop.reversed_from(entry_id):
        return
    services.distribute_entry(entity_id=entity_id, entry_id=entry_id)


def on_entry_reversed(event: str, payload: dict) -> None:
    """A02 — RG05."""
    if payload.get("entry_id") and payload.get("reversal_id") and payload.get("entity_id"):
        services.mirror_reversal(entity_id=payload["entity_id"], entry_id=payload["entry_id"],
                                 reversal_id=payload["reversal_id"])
