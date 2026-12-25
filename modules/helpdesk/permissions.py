"""Permission codenames (omni_manifest.yaml → permissions.objects.Ticket.actions)."""
from __future__ import annotations

SUBMIT = "helpdesk.submit"
VIEW = "helpdesk.view"
HANDLE = "helpdesk.handle"
ASSIGN = "helpdesk.assign"
MANAGE_ASSETS = "helpdesk.manage_assets"
MANAGE_LICENSES = "helpdesk.manage_licenses"
REPORT = "helpdesk.report"
ADMIN = "helpdesk.admin"

ALL = [SUBMIT, VIEW, HANDLE, ASSIGN, MANAGE_ASSETS, MANAGE_LICENSES, REPORT, ADMIN]
