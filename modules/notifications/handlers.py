"""Subscribe the rules to the bus. Events of modules that are not loaded simply never arrive."""
from __future__ import annotations

import logging

from omni.events import bus

from .rules import RULES, Rule

logger = logging.getLogger("omni.notifications")


def _handler(rule: Rule):
    def handle(event: str, payload: dict) -> None:
        from .services import deliver
        try:
            deliver(rule=rule, payload=payload)
        except Exception:  # noqa: BLE001 — the business action is already committed
            logger.exception("notification %s failed for %s", rule.code, event)
    handle.rule = rule  # type: ignore[attr-defined]
    return handle


def register() -> None:
    for rule in RULES:
        bus.subscribe(rule.event, _handler(rule))
