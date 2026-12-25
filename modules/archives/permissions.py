"""Permission codenames of the module (omni_manifest.yaml → permissions.objects.Document.actions)."""
from __future__ import annotations

VIEW = "archives.view_document"
ADD = "archives.add_document"
CHANGE = "archives.change_document"
DISPOSE = "archives.dispose_document"
MANAGE_PLAN = "archives.manage_plan"
VIEW_CONFIDENTIAL = "archives.view_confidential_document"
MANAGE_STORAGE = "archives.manage_storage"

ALL = [VIEW, ADD, CHANGE, DISPOSE, MANAGE_PLAN, VIEW_CONFIDENTIAL, MANAGE_STORAGE]
