import json

from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.core.permissions import has_perm
from omni.sector import RuleError, module_urls

from . import services as s
from .models import Badge


def print_view(request, pk):
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    b = Badge.objects.filter(pk=pk).select_related("visit__site", "visit__host").first()
    if b is None or not has_perm(request.user, "visitors.view",
                                                                      entity_id=b.entity_id):
        return JsonResponse({"detail": "not found"}, status=404)
    try:
        return HttpResponse(s.render(b))
    except RuleError as e:
        return JsonResponse({"detail": str(e)}, status=422)


@csrf_exempt
def scan_view(request):
    if request.method != "POST":
        return JsonResponse({"detail": "POST"}, status=405)
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    body = json.loads(request.body or b"{}")
    entity_id = int(body.get("entity") or 0)
    if not has_perm(request.user, "visitors.operate", entity_id=entity_id):
        return JsonResponse({"detail": "forbidden"}, status=403)
    try:
        b = s.scan(entity_id, str(body.get("token", "")), actor=request.user)
    except RuleError as e:
        return JsonResponse({"detail": str(e)}, status=422)
    return JsonResponse({"visit": str(b.visit_id), "visitor": b.visit.visitor_name, "status": b.visit.status})


urlpatterns = [path("visitors_badges/<int:pk>/print", print_view), path("visitors_badges/scan", scan_view)] + \
    module_urls("omni_visitors_badges", "visitors_badges", [])
