"""API of module 140: the coverage of the modules reached by the AI (for administrators)."""

from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import PermissionDenied, ensure_perm

from . import catalog as c
from . import services as s

M = "ai_gateway"


@csrf_exempt
def coverage_view(request):
    """GET ?entity= → per module: resources, actions, routes, and whether the user can see it."""
    if denied := _auth(request):
        return denied
    try:
        entity_id = int(request.GET.get("entity") or 0)
        ensure_perm(request.user, f"{M}.view_coverage", entity_id=entity_id)
    except (ValueError, PermissionDenied) as e:
        return JsonResponse({"message": str(e)}, status=403)
    rows = [{"module": m, **d, "visible": s.visible(request.user, m, entity_id)}
            for m, d in c.coverage().items() if m not in c.SKIP_MODULES]
    return JsonResponse({"data": rows, "total": len(rows)})


urlpatterns = [path(f"{M}/coverage", coverage_view)]
