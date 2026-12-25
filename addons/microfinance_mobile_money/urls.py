from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.microfinance.models import Loan
from omni.api import _auth
from omni.core.permissions import PermissionDenied as OmniDenied
from omni.core.permissions import accessible_entities, has_perm

from . import services as s
from .models import RepaymentRequest


def _row(r: RepaymentRequest) -> dict:
    return {"id": r.pk, "loan_id": str(r.loan_id), "loan": r.loan.number, "member": str(r.loan.member.contact),
            "amount": str(r.amount), "due_date": r.due_date.isoformat() if r.due_date else None, "link": r.link,
            "sms_state": r.sms_state, "state": r.state, "state_label": str(r.get_state_display()), "error": r.error,
            "payment_status": r.payment.status, "created_at": r.created_at.isoformat()}


def _err(e: Exception) -> JsonResponse:
    if isinstance(e, (PermissionDenied, OmniDenied)):
        return JsonResponse({"message": "Forbidden"}, status=403)
    errors = getattr(e, "message_dict", None) or {"__all__": list(getattr(e, "messages", [str(e)]))}
    return JsonResponse({"message": " ".join(m for v in errors.values() for m in v), "errors": errors}, status=422)


def requests_(request):
    if denied := _auth(request):
        return denied
    try:
        eid = int(request.GET.get("entity") or 0)
    except ValueError:
        eid = 0
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(
            request.user, "microfinance.view_loan", entity_id=eid):
        return JsonResponse({"message": "Forbidden"}, status=403)
    qs = RepaymentRequest.objects.filter(entity_id=eid).select_related("loan__member__contact", "payment")
    open_ids = set(qs.filter(state="requested").values_list("loan_id", flat=True))
    loans = []
    for o in Loan.objects.filter(entity_id=eid, status="disbursed").select_related("member__contact")[:100]:
        amount, due = s.next_due(o)
        if amount > 0:
            loans.append({"id": str(o.pk), "number": o.number, "member": str(o.member.contact),
                          "amount": str(amount), "due_date": due.isoformat() if due else None,
                          "has_phone": bool(o.member.contact.phone), "open": o.pk in open_ids})
    loans.sort(key=lambda x: x["due_date"] or "")
    return JsonResponse({"items": [_row(r) for r in qs[:200]], "loans": loans,
                         "failed": qs.filter(state="failed").count(), "open": qs.filter(state="requested").count()})


@csrf_exempt
def link(request, pk):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    loan = Loan.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if loan is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        return JsonResponse(_row(s.request_link(loan, actor=request.user)))
    except (ValidationError, PermissionDenied, OmniDenied) as e:
        return _err(e)


@csrf_exempt
def retry(request, pk: int):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    r = RepaymentRequest.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if r is None:
        return JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, "microfinance.repay_loan", entity_id=r.entity_id):
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse(_row(s.settle(r)))


urlpatterns = [path("microfinance_mobile_money/requests", requests_),
               path("microfinance_mobile_money/loans/<str:pk>/link", link),
               path("microfinance_mobile_money/requests/<int:pk>/retry", retry)]
