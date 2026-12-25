"""Permission codenames (omni_manifest.yaml → permissions.objects.Equipment.actions)."""
from __future__ import annotations

VIEW = "maintenance.view"
REQUEST = "maintenance.request"
MANAGE_ASSETS = "maintenance.manage_assets"
TRIAGE = "maintenance.triage_request"
PLAN = "maintenance.plan_work"
EXECUTE = "maintenance.execute_work"
VALIDATE = "maintenance.validate_work"
REPORT = "maintenance.report"
ADMIN = "maintenance.admin"

ALL = [VIEW, REQUEST, MANAGE_ASSETS, TRIAGE, PLAN, EXECUTE, VALIDATE, REPORT, ADMIN]
