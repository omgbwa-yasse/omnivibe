"""Rights of module 129 (docs/02-fonctionnalites.md § 2.7)."""
VIEW = "training.view"
REQUEST = "training.request"
ASSESS = "training.assess"
MANAGE = "training.manage"
ATTEND = "training.attend"
REPORT = "training.report"
MANAGE_REFERENCE = "training.manage_reference"
ADMIN = "training.admin"

ALL = [VIEW, REQUEST, ASSESS, MANAGE, ATTEND, REPORT, MANAGE_REFERENCE, ADMIN]

DEFAULT_POSITIONS: dict[str, list[str]] = {
    "training_officer": [VIEW, REQUEST, ASSESS, MANAGE, ATTEND, REPORT],
    "training_admin": [VIEW, MANAGE_REFERENCE, ADMIN],
    "line_manager": [VIEW, REQUEST, ASSESS, REPORT],
    "employee": [REQUEST],                            # own data needs no right; VIEW would open the unit
}
