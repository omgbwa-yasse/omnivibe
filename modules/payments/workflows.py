"""State machines of module 28.
Payment: pending → confirmed → refunded | voided; pending → failed | cancelled.
Batch: draft → confirmed | cancelled."""
from omni.vertical import T, Workflow, declare

from . import services as s
from .models import Payment, PaymentBatch

M = "payments"
declare(M, ["payments.payment.refunded"])

payment_flow = Workflow(Payment, M, {
    "confirm": T(("pending",), "confirmed", "confirm_payment", "payments.payment.confirmed", "confirmed_at"),
    "fail": T(("pending",), "failed", "confirm_payment", "payments.payment.failed", reason=True),
    "cancel": T(("pending",), "cancelled", "cancel_payment", "payments.payment.cancelled", reason=True),
    "void": T(("confirmed",), "voided", "void_payment", "payments.payment.voided", reason=True),
}, guards={"confirm": s.guard_confirm, "void": s.guard_void},
   effects={"confirm": s.effect_confirm, "void": s.effect_void})

batch_flow = Workflow(PaymentBatch, M, {
    "confirm": T(("draft",), "confirmed", "confirm_paymentbatch", "payments.batch.confirmed", "confirmed_at"),
    "cancel": T(("draft",), "cancelled", "change_paymentbatch", "payments.batch.cancelled", reason=True),
}, guards={"confirm": s.guard_batch_confirm},
   effects={"confirm": s.effect_batch_confirm, "cancel": s.effect_batch_cancel})
