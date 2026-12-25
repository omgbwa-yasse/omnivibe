"""Permission codenames (omni_manifest.yaml → permissions.objects.Intervention.actions)."""
from __future__ import annotations

REQUEST = "field_service.request"
EXECUTE = "field_service.execute"
VIEW = "field_service.view"
DISPATCH = "field_service.dispatch"
MANAGE = "field_service.manage"
REPORT = "field_service.report"
ADMIN = "field_service.admin"

ALL = [REQUEST, EXECUTE, VIEW, DISPATCH, MANAGE, REPORT, ADMIN]
