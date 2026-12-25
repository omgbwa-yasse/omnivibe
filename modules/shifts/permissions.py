"""Permission codenames of module 78 (docs/02 §2.7). Everyone sees their own published shifts and may ask for a swap
without any grant."""
from __future__ import annotations

VIEW = "shifts.view"
PLAN = "shifts.plan"
PUBLISH = "shifts.publish"
APPROVE = "shifts.approve"
LOCK = "shifts.lock"
MANAGE_REFERENCE = "shifts.manage_reference"
REPORT = "shifts.report"
ADMIN = "shifts.admin"

ALL = [VIEW, PLAN, PUBLISH, APPROVE, LOCK, MANAGE_REFERENCE, REPORT, ADMIN]

DEFAULT_POSITIONS: dict[str, list[str]] = {
    "team_leader": [VIEW, APPROVE, REPORT],
    "planner": [VIEW, PLAN, PUBLISH, APPROVE, REPORT],
    "hr_manager": [VIEW, PLAN, PUBLISH, APPROVE, LOCK, REPORT],
    "shifts_admin": [VIEW, MANAGE_REFERENCE, REPORT, ADMIN],
}
