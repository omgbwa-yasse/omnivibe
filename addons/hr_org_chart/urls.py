from django.http import JsonResponse
from django.urls import path

from omni.api import _auth
from omni.core.permissions import accessible_entities, entity_members, has_perm
from omni.core.settings import get_setting

from . import services as s


def chart(request):
    if denied := _auth(request):
        return denied
    try:
        eid = int(request.GET.get("entity") or 0)
    except ValueError:
        eid = 0
    if not accessible_entities(request.user).filter(pk=eid).exists():
        return JsonResponse({"message": "Forbidden"}, status=403)
    staff = (
        get_setting(s.NAME, "open_to_staff", entity=eid) not in (False, "false", "0")
        and entity_members(eid).filter(pk=request.user.pk).exists()
    )
    manage = has_perm(request.user, "organizations.manage_structure", entity_id=eid)
    if not (staff or manage or has_perm(request.user, "organizations.view_structure", entity_id=eid)):
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse({**s.chart(eid, request.GET.get("q", "")), "can_manage": manage})


urlpatterns = [path("hr_org_chart/chart", chart)]
