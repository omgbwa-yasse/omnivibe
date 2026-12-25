"""Events consumed by module 128: RG13 — actions follow their task (module 12)."""
from __future__ import annotations

import logging

from omni.events import bus

from .actions import SOURCE, sync_from_task

logger = logging.getLogger("omni.ohs")


def on_task(_event, payload: dict) -> None:
    if payload.get("source_type") != SOURCE:
        return
    try:
        sync_from_task(payload.get("task_id"), payload.get("status", ""))
    except Exception:  # noqa: BLE001 — a subscriber never breaks the publisher
        logger.exception("ohs: task sync failed")


def subscribe() -> None:
    for event in ("task.completed", "task.cancelled", "task.reopened"):
        bus.subscribe(event, on_task)
