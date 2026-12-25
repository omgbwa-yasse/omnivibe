"""GET /api/v1/search?q=…[&module=…&limit=…] — results grouped by module, filtered by each module's rights."""
from __future__ import annotations

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.decorators import api_view
from rest_framework.response import Response

from omni import search as registry


@extend_schema(parameters=[OpenApiParameter("q", str, required=True), OpenApiParameter("module", str),
                           OpenApiParameter("limit", int, description="1–50, default 5 per module")])
@api_view(["GET"])
def search(request):
    p = request.query_params
    try:
        limit = min(max(int(p.get("limit", 5)), 1), 50)
    except ValueError:
        limit = 5
    results = registry.search(user=request.user, query=p.get("q", ""), limit=limit, only=p.get("module") or None)
    return Response({"query": p.get("q", ""), "modules": registry.modules(), "results": results})
