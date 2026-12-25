"""Rights of module 32 (docs/02-fonctionnalites.md § 2.7)."""
VIEW = "payroll.view"
PREPARE = "payroll.prepare"
VALIDATE = "payroll.validate"
CLOSE = "payroll.close"
RECALL = "payroll.recall"
REPORT = "payroll.report"
MANAGE_REFERENCE = "payroll.manage_reference"
ADMIN = "payroll.admin"

ALL = [VIEW, PREPARE, VALIDATE, CLOSE, RECALL, REPORT, MANAGE_REFERENCE, ADMIN]

DEFAULT_POSITIONS: dict[str, list[str]] = {
    "payroll_clerk": [VIEW, PREPARE, RECALL, REPORT],
    "payroll_manager": [VIEW, PREPARE, VALIDATE, CLOSE, RECALL, REPORT],
    "cfo": [VIEW, REPORT],
    "payroll_admin": [MANAGE_REFERENCE, ADMIN],      # configuration only: sees no amount
}
