"""Rights of module 34 (docs/02-fonctionnalites.md § 2.7, docs/03-configuration.md § 3.5)."""
VIEW = "recruitment.view"
REQUEST = "recruitment.request"
MANAGE = "recruitment.manage"
EVALUATE = "recruitment.evaluate"
APPROVE_REQUISITION = "recruitment.approve_requisition"
APPROVE_OFFER = "recruitment.approve_offer"
HIRE = "recruitment.hire"
REPORT = "recruitment.report"
MANAGE_REFERENCE = "recruitment.manage_reference"
ADMIN = "recruitment.admin"

ALL = [VIEW, REQUEST, MANAGE, EVALUATE, APPROVE_REQUISITION, APPROVE_OFFER, HIRE, REPORT, MANAGE_REFERENCE, ADMIN]

DEFAULT_POSITIONS: dict[str, list[str]] = {
    "recruiter": [VIEW, REQUEST, MANAGE, EVALUATE, HIRE, REPORT, APPROVE_REQUISITION],
    "recruitment_director": [VIEW, APPROVE_REQUISITION, APPROVE_OFFER, REPORT],
    "recruitment_admin": [VIEW, MANAGE_REFERENCE, ADMIN],
    "line_manager": [REQUEST, EVALUATE],                 # unit scope: own unit's requisitions and openings
}
