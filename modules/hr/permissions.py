"""Permission codenames of module 31 (omni_manifest.yaml → permissions; docs/02 §7)."""
from __future__ import annotations

VIEW = "hr.view_employee"
VIEW_SENSITIVE = "hr.view_sensitive"
ADD = "hr.add_employee"
CHANGE = "hr.change_employee"
EXPORT_PERSONAL = "hr.export_personal_data"
ADD_CONTRACT = "hr.add_contract"
SIGN_CONTRACT = "hr.sign_contract"
APPROVE_AMENDMENT = "hr.approve_amendment"
ADD_MOVEMENT = "hr.add_movement"
APPROVE_MOVEMENT = "hr.approve_movement"
MANAGE_EXIT = "hr.manage_exit"
APPROVE_EXIT = "hr.approve_exit"
MANAGE_DOCUMENTS = "hr.manage_documents"
MANAGE_REFERENCE = "hr.manage_reference"
REPORT = "hr.report"
IMPORT = "hr.import_data"
EXPORT = "hr.export_data"
ADMIN = "hr.admin"

ALL = [VIEW, VIEW_SENSITIVE, ADD, CHANGE, EXPORT_PERSONAL, ADD_CONTRACT, SIGN_CONTRACT, APPROVE_AMENDMENT,
       ADD_MOVEMENT, APPROVE_MOVEMENT, MANAGE_EXIT, APPROVE_EXIT, MANAGE_DOCUMENTS, MANAGE_REFERENCE, REPORT, IMPORT,
       EXPORT, ADMIN]

# Default positions (docs/03 §3.5, matrix docs/02 §7). Scope is given when the grant is created.
DEFAULT_POSITIONS: dict[str, list[str]] = {
    "hr_officer": [VIEW, VIEW_SENSITIVE, ADD, CHANGE, ADD_CONTRACT, ADD_MOVEMENT, MANAGE_EXIT, MANAGE_DOCUMENTS,
                   REPORT, IMPORT, EXPORT],
    "hr_manager": [p for p in ALL if p != ADMIN],
    "line_manager": [VIEW, REPORT],
    "director": [VIEW, SIGN_CONTRACT, APPROVE_AMENDMENT, APPROVE_MOVEMENT, APPROVE_EXIT, REPORT],
    "hr_admin": [VIEW, MANAGE_REFERENCE, REPORT, IMPORT, EXPORT, ADMIN],
}
