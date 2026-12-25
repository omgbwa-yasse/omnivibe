"""Rights of module 128 (docs/02-fonctionnalites.md § 2.7)."""
VIEW = "ohs.view"
DECLARE = "ohs.declare"
MANAGE = "ohs.manage"
VIEW_MEDICAL = "ohs.view_medical"
APPROVE_PERMIT = "ohs.approve_permit"
REPORT = "ohs.report"
MANAGE_REFERENCE = "ohs.manage_reference"
ADMIN = "ohs.admin"

ALL = [VIEW, DECLARE, MANAGE, VIEW_MEDICAL, APPROVE_PERMIT, REPORT, MANAGE_REFERENCE, ADMIN]

DEFAULT_POSITIONS: dict[str, list[str]] = {
    "hse_manager": [VIEW, DECLARE, MANAGE, VIEW_MEDICAL, REPORT],
    "site_manager": [VIEW, DECLARE, APPROVE_PERMIT, REPORT],
    "ohs_admin": [VIEW, MANAGE_REFERENCE, ADMIN],
    "employee": [DECLARE],
}
