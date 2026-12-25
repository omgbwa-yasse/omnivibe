import json

from django.core.exceptions import ValidationError
from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import accessible_entities

from . import archive, library
from .models import ArchiveFolder, GeneratedFile


def _entity(request) -> int | None:
    allowed = list(accessible_entities(request.user).values_list("pk", flat=True))
    eid = int(request.GET.get("entity") or 0) or (allowed[0] if allowed else 0)
    return eid if eid in allowed else None


def skills(request):
    if denied := _auth(request):
        return denied
    return JsonResponse({"data": library.catalog()})


def file(request, pk: int):
    if denied := _auth(request):
        return denied
    f = GeneratedFile.objects.filter(pk=pk, user=request.user).first()  # only the person it was made for
    if f is None:
        return JsonResponse({"message": "Introuvable."}, status=404)
    res = HttpResponse(bytes(f.data), content_type=f.mime)
    res["Content-Disposition"] = f'attachment; filename="{f.name}"'
    return res


def files(request):
    """The person's generated files (newest first), with where each was filed."""
    if denied := _auth(request):
        return denied
    rows = GeneratedFile.objects.filter(user=request.user).defer("data")[:100]
    return JsonResponse(
        {
            "data": [
                {
                    "id": f.pk,
                    "name": f.name,
                    "link": f"/assistant/files/{f.pk}",
                    "archived": f"/archives/{f.document_id}" if f.document_id else None,
                    "created_at": f.created_at.isoformat(),
                }
                for f in rows
            ]
        }
    )


@csrf_exempt
def folder(request):
    """GET: the heading chosen and the headings to choose from; PUT {node_id}: choose (null: stop filing)."""
    if denied := _auth(request):
        return denied
    eid = _entity(request)
    if eid is None:
        return JsonResponse({"message": "Entité inaccessible."}, status=403)
    if request.method == "PUT":
        body = json.loads(request.body or b"{}")
        try:
            archive.set_folder(user=request.user, entity_id=eid, node_id=int(body.get("node_id") or 0) or None)
        except ValidationError as exc:
            return JsonResponse({"errors": exc.message_dict}, status=400)
    current = ArchiveFolder.objects.filter(user=request.user, entity_id=eid).first()
    return JsonResponse(
        {"entity": eid, "node_id": current.node_id if current else None, "headings": archive.headings(eid)}
    )


urlpatterns = [
    path("ai_skills/skills", skills),
    path("ai_skills/files", files),
    path("ai_skills/files/<int:pk>", file),
    path("ai_skills/folder", folder),
]
