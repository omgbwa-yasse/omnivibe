"""API of the payslip portal.

    GET payroll_portal/me/payslips?year=        own closed payslips
    GET payroll_portal/me/payslips/<id>/pdf      download (counted)
    GET payroll_portal/me/summary?year=          year-to-date figures
    GET payroll_portal/reads?period=             HR: acknowledgements of a period (payroll_portal.view)
"""
from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from . import services as s


def _year(request):
    try:
        return int(request.GET.get("year") or 0) or None
    except ValueError:
        return None


def _me(request):
    e = s.employee_of(request.user, int(request.GET.get("entity") or 0) or None)
    return e


@csrf_exempt
def my_payslips(request):
    if denied := _auth(request):
        return denied
    e = _me(request)
    if e is None:
        return JsonResponse({"employee": None, "data": []})
    return JsonResponse({"employee": e.full_name, "data": s.payslips(e, _year(request))})


@csrf_exempt
def my_pdf(request, pk):
    if denied := _auth(request):
        return denied
    e = _me(request)
    got = s.pdf_for(e, pk) if e else None
    if got is None:
        return JsonResponse({"message": "Not found"}, status=404)
    data, name = got
    resp = HttpResponse(data, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="{name}"'
    resp["X-Content-Type-Options"] = "nosniff"
    return resp


@csrf_exempt
def my_summary(request):
    if denied := _auth(request):
        return denied
    e = _me(request)
    if e is None:
        return JsonResponse({"employee": None})
    return JsonResponse(s.summary(e, _year(request) or timezone.localdate().year))


@csrf_exempt
def reads(request):
    if denied := _auth(request):
        return denied
    from modules.payroll.models import PayPeriod
    per = PayPeriod.objects.filter(pk=request.GET.get("period") or 0,
                                   entity__in=accessible_entities(request.user)).first()
    if per is None or not has_perm(request.user, "payroll_portal.view", entity_id=per.entity_id):
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse({"data": s.reads(per.pk)})


urlpatterns = [
    path("payroll_portal/me/payslips", my_payslips),
    path("payroll_portal/me/payslips/<uuid:pk>/pdf", my_pdf),
    path("payroll_portal/me/summary", my_summary),
    path("payroll_portal/reads", reads),
]
