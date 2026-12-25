"""Permission codenames of the module (omni_manifest.yaml → permissions.objects.Contact.actions)."""
from __future__ import annotations

VIEW = "contacts.view_contact"
ADD = "contacts.add_contact"
CHANGE = "contacts.change_contact"
ARCHIVE = "contacts.archive_contact"
MERGE = "contacts.merge_contact"
VIEW_PERSONAL = "contacts.view_personal_data"

ALL = [VIEW, ADD, CHANGE, ARCHIVE, MERGE, VIEW_PERSONAL]
