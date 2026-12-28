"""REST API of module 28."""
from django.http import HttpResponse, JsonResponse
from django.urls import path

from omni.vertical import VResource

from . import services as s
from .models import Payment, PaymentAllocation, PaymentBatch, PaymentMethod
from .workflows import batch_flow, payment_flow

M = "payments"

methods = VResource(model=PaymentMethod, endpoint="payments/methods", module=M, label="Moyens de paiement",
                    fields=["id", "entity_id", "code", "name", "kind", "account_id", "fee_rate", "fee_fixed",
                            "requires_reference", "min_amount", "max_amount", "order", "is_active"],
                    writable=["code", "name", "kind", "account_id", "fee_rate", "fee_fixed", "requires_reference",
                              "min_amount", "max_amount", "order", "is_active"],
                    filters={"code", "kind", "is_active"}, ordering="order")
payments = VResource(model=Payment, endpoint="payments/payments", module=M, label="Paiements",
                     fields=["id", "entity_id", "number", "receipt_number", "direction", "date", "method_id",
                             "amount", "currency", "fee", "party_id", "reference", "source", "source_ref", "label",
                             "status", "status_reason", "confirmed_at", "refunded_amount", "movement_ref",
                             "batch_id"],
                     writable=["direction", "date", "method_id", "amount", "currency", "party_id", "reference",
                               "source", "source_ref", "label"],
                     filters={"status", "direction", "date", "method_id", "source", "source_ref", "party_id",
                              "number", "reference", "batch_id", "receipt_number"},
                     ordering="-date", workflow=payment_flow, validate=s.validate_payment,
                     numbering={"setting": "numbering.payment_pattern", "name": "payment", "date_field": "date"},
                     actions={"refund": s.refund_action, "allocate": s.allocate_action,
                              "unallocate": s.unallocate_action},
                     action_perms=("refund_payment",),
                     extra={"refundable": lambda p: str(p.refundable), "allocated": lambda p: str(p.allocated)})
allocations = VResource(model=PaymentAllocation, endpoint="payments/allocations", module=M, label="Rattachements",
                        fields=["id", "entity_id", "payment_id", "source", "source_ref", "label", "amount"],
                        writable=[], filters={"payment_id", "source", "source_ref"}, ordering="id")
batches = VResource(model=PaymentBatch, endpoint="payments/batches", module=M, label="Lots de paiements",
                    fields=["id", "entity_id", "number", "label", "date", "status", "status_reason", "confirmed_at"],
                    writable=["label", "date"], filters={"status"}, ordering="-date", workflow=batch_flow,
                    numbering={"setting": "numbering.batch_pattern", "name": "batch", "date_field": "date"},
                    actions={"add": s.batch_add_action, "remove": s.batch_remove_action},
                    extra={"count": lambda b: b.payments.count(),
                           "total": lambda b: str(sum((p.amount for p in b.payments.all()), 0))})


def receipt(request, pk: int):
    """F08 — receipt PDF of a confirmed payment received."""
    from django.core.exceptions import ValidationError

    from omni.api import _auth
    from omni.core.permissions import PermissionDenied
    if denied := _auth(request):
        return denied
    p = Payment.objects.filter(pk=pk).select_related("method", "party").first()
    if p is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        pdf = s.receipt_pdf(payment=p, actor=request.user)
    except PermissionDenied:
        return JsonResponse({"message": "Forbidden"}, status=403)
    except ValidationError as e:
        return JsonResponse({"message": " ".join(e.messages)}, status=422)
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{p.receipt_number}.pdf"'
    response["X-Content-Type-Options"] = "nosniff"
    return response


urlpatterns = ([path("payments/payments/<int:pk>/receipt", receipt)] + methods.urls() + payments.urls()
               + allocations.urls() + batches.urls())

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("payments", "payments", "batches")
