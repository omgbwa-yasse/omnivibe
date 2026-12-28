from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm
from omni.sector import module_urls

from . import services as s
from .models import Loan


@csrf_exempt
def post(request):
    """POST payroll_loans/post?entity= — put the installments on the open periods."""
    if denied := _auth(request):
        return denied
    try:
        eid = int(request.GET.get("entity") or 0)
    except ValueError:
        eid = 0
    if request.method != "POST" or not accessible_entities(request.user).filter(pk=eid).exists() \
            or not has_perm(request.user, "payroll_loans.operate", entity_id=eid):
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse({"posted": s.post_open_periods(eid)})


urlpatterns = [path("payroll_loans/post", post)] + module_urls(
    "omni_payroll_loans", "payroll_loans",
    [(Loan, "approve", s.approve), (Loan, "cancel", s.cancel),
     (Loan, "schedule", lambda loan, actor=None, **_: s.schedule(loan))])
