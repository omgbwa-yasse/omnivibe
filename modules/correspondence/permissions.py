"""Permission codenames of the module (omni_manifest.yaml → permissions.objects.Mail.actions)."""
from __future__ import annotations

VIEW = "correspondence.view_mail"
ADD = "correspondence.add_mail"
CHANGE = "correspondence.change_mail"
ASSIGN = "correspondence.assign_mail"
PROCESS = "correspondence.process_mail"
CLOSE = "correspondence.close_mail"
DISMISS = "correspondence.dismiss_mail"
VIEW_CONFIDENTIAL = "correspondence.view_confidential_mail"
ADMIN = "correspondence.admin"

ALL = [VIEW, ADD, CHANGE, ASSIGN, PROCESS, CLOSE, DISMISS, VIEW_CONFIDENTIAL, ADMIN]
