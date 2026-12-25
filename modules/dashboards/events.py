"""Events of module 37, published after commit. `recipient_ids`, `title`, `link` feed Notifications."""
from __future__ import annotations

from django.db import transaction

from omni.events import bus

DASHBOARD_CREATED = "dashboards.dashboard_created"
DASHBOARD_SHARED = "dashboards.dashboard_shared"
ALERT_TRIGGERED = "dashboards.alert_triggered"


def emit(event: str, **payload) -> None:
    transaction.on_commit(lambda: bus.publish(event, payload))
