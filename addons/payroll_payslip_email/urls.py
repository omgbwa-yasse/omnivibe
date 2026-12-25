import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.payroll.models import PayPeriod
from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from . import services as s


def _period(request, pk, perm):
    p = PayPeriod.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if p is None:
        return None, JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, perm, entity_id=p.entity_id):
        return None, JsonResponse({"message": "Forbidden"}, status=403)
    return p, None


def detail(request, pk):
    if denied := _auth(request):
        return denied
    p, err = _period(request, pk, "payroll.view")
    if err:
        return err
    return JsonResponse(
        {
            "period": {"id": str(p.pk), "label": str(p), "status": p.status},
            "items": s.rows(p),
            "can_send": p.status == "closed" and has_perm(request.user, "payroll.close", entity_id=p.entity_id),
        }
    )


@csrf_exempt
def send(request, pk):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    p, err = _period(request, pk, "payroll.close")
    if err:
        return err
    try:
        body = json.loads(request.body or b"{}")
        return JsonResponse(s.send(p, actor=request.user, resend=body.get("resend") in (True, "true", "on")))
    except json.JSONDecodeError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    except ValidationError as e:
        return JsonResponse({"message": "Invalid", "errors": e.message_dict}, status=422)


urlpatterns = [
    path("payroll_payslip_email/periods/<str:pk>", detail),
    path("payroll_payslip_email/periods/<str:pk>/send", send),
]
