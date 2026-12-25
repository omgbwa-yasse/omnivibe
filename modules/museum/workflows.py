from omni.vertical import T, Workflow

from . import services as s
from .models import Loan, MuseumObject

M = "museum"
object_flow = Workflow(MuseumObject, M, {
    "accession": T(("entered",), "accessioned", "accession_museumobject", "museum.object.accessioned"),
    "return_to_owner": T(("entered", "borrowed"), "returned", "change_museumobject", reason=True),
    "deaccession": T(("accessioned",), "deaccessioned", "deaccession_museumobject",
                     "museum.object.deaccessioned", reason=True),
}, guards={"accession": s.guard_accession, "deaccession": s.guard_deaccession})
loan_flow = Workflow(Loan, M, {
    "approve": T(("requested",), "approved", "approve_loan"),
    "refuse": T(("requested",), "refused", "approve_loan", reason=True),
    "start": T(("approved",), "active", "change_loan", "museum.loan.started"),
    "return": T(("active",), "returned", "change_loan", "museum.loan.returned"),
}, guards={"approve": s.guard_approve_loan, "start": s.guard_start_loan},
   effects={"start": s.effect_start_loan, "return": s.effect_return_loan})
