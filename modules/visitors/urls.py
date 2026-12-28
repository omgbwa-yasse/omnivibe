from django.http import JsonResponse
from django.urls import path

from omni.core.permissions import has_perm
from omni.sector import module_urls

from . import services as s
from .models import Visit, VisitorSite


def evacuation(request):
    """A14 — who is on site now (per entity, optionally one site)."""
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    try:
        entity_id = int(request.GET.get("entity") or 0)
    except ValueError:
        entity_id = 0
    if not entity_id or not has_perm(request.user, "visitors.view", entity_id=entity_id):
        return JsonResponse({"detail": "forbidden"}, status=403)
    rows = s.on_site(entity_id, site=request.GET.get("site") or None)
    return JsonResponse({"count": len(rows), "results": [
        {"id": str(v.pk), "visitor": v.visitor_name, "company": v.visitor_company, "host": str(v.host),
         "site": v.site.name, "badge": v.badge_number, "companions": v.companions,
         "arrived_at": v.arrived_at.isoformat()} for v in rows]})


urlpatterns = [path("visitors/evacuation", evacuation, name="visitors_evacuation")] + module_urls(
    "omni_visitors", "visitors", [
        (Visit, "checkout", s.checkout), (Visit, "deny", s.deny), (Visit, "cancel", s.cancel),
        (VisitorSite, "deactivate", s.deactivate), (VisitorSite, "reactivate", s.reactivate)])

