"""Life cycles of module 136 (docs/05-etats.md)."""

from omni.vertical import T, Workflow, declare

from . import services as s
from .models import (
    Accession,
    DescriptionUnit,
    ExhibitionLoan,
    PreservationAction,
    Reader,
    ReadingRequest,
    ReproductionOrder,
    TransferSlip,
    Treatment,
    Weeding,
)

M = "historical_archives"
P = "historical_archives."
declare(M, [P + "environment.alert", P + "carrier.extracted", P + "fixity.failed", P + "reading.overdue",
            P + "deposit.ending"])   # emitted by rules and the daily task, not by transitions

accession_flow = Workflow(Accession, M, {
    "receive": T(("draft",), "received", "change_accession", P + "accession.received", "received_at"),
    "process": T(("received",), "processed", "process_accession", P + "accession.processed", "processed_at"),
    "refuse": T(("draft", "received"), "refused", "process_accession", reason=True),
}, guards={"process": s.guard_process_accession})

slip_flow = Workflow(TransferSlip, M, {
    "receive": T(("proposed",), "received", "receive_transferslip", P + "transfer.received", "received_at"),
    "check": T(("received",), "checked", "receive_transferslip", P + "transfer.checked", "checked_at"),
    "accept": T(("checked",), "accepted", "accept_transferslip", P + "transfer.accepted", "accepted_at"),
    "integrate": T(("accepted",), "integrated", "accept_transferslip", P + "transfer.integrated", "integrated_at"),
    "refuse": T(("proposed", "received", "checked"), "refused", "accept_transferslip", P + "transfer.refused",
                reason=True),
}, guards={"receive": s.guard_receive_slip, "accept": s.guard_accept_slip, "integrate": s.guard_integrate_slip},
    effects={"check": s.effect_check_slip, "integrate": s.effect_integrate_slip})

unit_flow = Workflow(DescriptionUnit, M, {
    "validate": T(("draft",), "validated", "validate_descriptionunit"),
    "publish": T(("validated", "withdrawn"), "published", "publish_descriptionunit", P + "unit.published"),
    "withdraw": T(("published",), "withdrawn", "publish_descriptionunit", P + "unit.withdrawn", reason=True),
    "reopen": T(("validated", "withdrawn"), "draft", "validate_descriptionunit"),
}, guards={"validate": s.guard_validate_unit, "publish": s.guard_publish, "withdraw": s.guard_withdraw})

reader_flow = Workflow(Reader, M, {
    "suspend": T(("active",), "suspended", "change_reader", reason=True),
    "reactivate": T(("suspended",), "active", "change_reader"),
})

request_flow = Workflow(ReadingRequest, M, {
    "approve": T(("requested",), "approved", "serve_readingrequest"),
    "deliver": T(("approved",), "delivered", "serve_readingrequest", P + "reading.delivered"),
    "receive_back": T(("delivered",), "returned", "serve_readingrequest", P + "reading.returned"),
    "refuse": T(("requested",), "refused", "serve_readingrequest", reason=True),
    "cancel": T(("requested", "approved"), "cancelled", "change_readingrequest", reason=True),
}, guards={"approve": s.guard_approve_request},
    effects={"deliver": s.effect_deliver, "receive_back": s.effect_return})

reproduction_flow = Workflow(ReproductionOrder, M, {
    "deliver": T(("requested",), "done", "serve_reproductionorder"),
    "refuse": T(("requested",), "refused", "serve_reproductionorder", reason=True),
})

loan_flow = Workflow(ExhibitionLoan, M, {
    "approve": T(("requested",), "approved", "approve_exhibitionloan"),
    "send": T(("approved",), "out", "change_exhibitionloan", P + "loan.out"),
    "receive_back": T(("out",), "returned", "change_exhibitionloan", P + "loan.returned"),
    "refuse": T(("requested", "approved"), "refused", "approve_exhibitionloan", reason=True),
}, guards={"send": s.guard_send_loan}, effects={"receive_back": s.effect_return_loan})

treatment_flow = Workflow(Treatment, M, {
    "start": T(("planned",), "in_progress", "change_treatment"),
    "finish": T(("in_progress",), "done", "change_treatment", P + "treatment.done"),
    "cancel": T(("planned", "in_progress"), "cancelled", "change_treatment", reason=True),
}, effects={"start": s.effect_start_treatment, "finish": s.effect_finish_treatment})

preservation_flow = Workflow(PreservationAction, M, {
    "complete": T(("planned", "failed"), "done", "change_preservationaction", P + "preservation.done"),
    "fail": T(("planned",), "failed", "change_preservationaction", reason=True),
    "cancel": T(("planned", "failed"), "cancelled", "change_preservationaction", reason=True),
}, guards={"complete": s.guard_complete_preservation})

weeding_flow = Workflow(Weeding, M, {
    "approve": T(("proposed",), "approved", "approve_weeding"),
    "destroy": T(("approved",), "done", "change_weeding", P + "weeding.done", "done_at"),
    "reject": T(("proposed", "approved"), "rejected", "approve_weeding", reason=True),
}, guards={"approve": s.guard_approve_weeding})
