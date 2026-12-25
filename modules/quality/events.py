"""Events of module 38, published after commit. `recipient_ids`, `title`, `link` feed Notifications."""
from __future__ import annotations

from django.db import transaction

from omni.events import bus

NC_DECLARED = "quality.nc_declared"
NC_ANALYSIS_STARTED = "quality.nc_analysis_started"
NC_TO_VERIFY = "quality.nc_to_verify"
NC_CLOSED = "quality.nc_closed"
NC_CANCELLED = "quality.nc_cancelled"
ACTION_ASSIGNED = "quality.action_assigned"
ACTION_DONE = "quality.action_done"
ACTION_VERIFIED = "quality.action_verified"
ACTION_OVERDUE = "quality.action_overdue"
REVIEW_HELD = "quality.review_held"

NOTIFYING = (NC_DECLARED, NC_TO_VERIFY, NC_CLOSED, ACTION_ASSIGNED, ACTION_OVERDUE)


def emit(event: str, **payload) -> None:
    transaction.on_commit(lambda: bus.publish(event, payload))
