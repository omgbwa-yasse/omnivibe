from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.fleet.models import Service
from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from . import services as s


def jobs(request):
    if denied := _auth(request):
        return denied
    try:
        eid = int(request.GET.get("entity") or 0)
    except ValueError:
        eid = 0
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(
        request.user, "fleet.view", entity_id=eid
    ):
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse({**s.rows(eid), "can_order": has_perm(request.user, "maintenance.plan_work", entity_id=eid)})


@csrf_exempt
def order(request, pk):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    svc = Service.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).select_related("vehicle").first()
    if svc is None:
        return JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, "maintenance.plan_work", entity_id=svc.entity_id):
        return JsonResponse({"message": "Forbidden"}, status=403)
    try:
        job = s.order_for(svc, actor=request.user)
    except ValidationError as e:
        return JsonResponse({"message": "Invalid", "errors": e.message_dict}, status=422)
    return JsonResponse({"work_order": job.work_order.number, "id": str(job.work_order_id)})


urlpatterns = [
    path("fleet_maintenance/jobs", jobs),
    path("fleet_maintenance/services/<str:pk>/order", order),
]
