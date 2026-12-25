"""Permission codenames (omni_manifest.yaml → permissions.objects.Audit.actions)."""
from __future__ import annotations

VIEW = "internal_audit.view"
AUDIT = "internal_audit.audit"
MANAGE = "internal_audit.manage"
REPORT = "internal_audit.report"
ADMIN = "internal_audit.admin"

ALL = [VIEW, AUDIT, MANAGE, REPORT, ADMIN]
