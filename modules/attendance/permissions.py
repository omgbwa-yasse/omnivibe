"""Permission codenames of module 33 (omni_manifest.yaml → permissions; docs/02 §7).

Unit-scoped grants follow the employee's unit in module 31, widened by its delegated HR scopes.
Everyone may punch and request leave for themselves: no grant is needed for one's own file.
"""
from __future__ import annotations

VIEW = "attendance.view"
MANAGE_PUNCHES = "attendance.manage_punches"
CORRECT = "attendance.correct"
APPROVE = "attendance.approve"
APPROVE_HR = "attendance.approve_hr"
REQUEST_FOR_OTHERS = "attendance.request_for_others"
VIEW_CONFIDENTIAL = "attendance.view_confidential"
ADJUST_BALANCE = "attendance.adjust_balance"
CLOSE_PERIOD = "attendance.close_period"
REOPEN_PERIOD = "attendance.reopen_period"
MANAGE_REFERENCE = "attendance.manage_reference"
REPORT = "attendance.report"
IMPORT = "attendance.import_data"
ADMIN = "attendance.admin"

ALL = [VIEW, MANAGE_PUNCHES, CORRECT, APPROVE, APPROVE_HR, REQUEST_FOR_OTHERS, VIEW_CONFIDENTIAL, ADJUST_BALANCE,
       CLOSE_PERIOD, REOPEN_PERIOD, MANAGE_REFERENCE, REPORT, IMPORT, ADMIN]

DEFAULT_POSITIONS: dict[str, list[str]] = {
    "line_manager": [VIEW, MANAGE_PUNCHES, CORRECT, APPROVE, REQUEST_FOR_OTHERS, REPORT],
    "hr_officer": [VIEW, MANAGE_PUNCHES, CORRECT, APPROVE, APPROVE_HR, REQUEST_FOR_OTHERS, VIEW_CONFIDENTIAL,
                   ADJUST_BALANCE, CLOSE_PERIOD, REPORT, IMPORT],
    "hr_manager": [p for p in ALL if p != ADMIN],
    "attendance_admin": [VIEW, MANAGE_REFERENCE, REPORT, IMPORT, ADMIN],
}
