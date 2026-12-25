"""Permission codenames (omni_manifest.yaml → permissions.objects.Dashboard.actions)."""
from __future__ import annotations

USE = "dashboards.use"
SHARE = "dashboards.share"
MANAGE_SHARED = "dashboards.manage_shared"
ALERTS = "dashboards.alerts"
ADMIN = "dashboards.admin"

ALL = [USE, SHARE, MANAGE_SHARED, ALERTS, ADMIN]
