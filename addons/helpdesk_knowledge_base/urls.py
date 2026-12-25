import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import PermissionDenied, accessible_entities, has_perm

from . import services as s
from .models import Article


def _eid(request):
    allowed = list(accessible_entities(request.user).values_list("pk", flat=True))
    eid = int(request.GET.get("entity") or 0) or (allowed[0] if allowed else 0)
    ok = eid in allowed and any(has_perm(request.user, p, entity_id=eid) for p in ("helpdesk.view", "helpdesk.submit"))
    return eid if ok else None


def _err(e):
    if isinstance(e, PermissionDenied):
        return JsonResponse({"message": "Action non autorisée."}, status=403)
    return JsonResponse(
        {
            "message": "Corrigez les champs signalés.",
            "errors": e.message_dict if hasattr(e, "error_dict") else {"__all__": e.messages},
        },
        status=422,
    )


def _data(request) -> dict:
    d = json.loads(request.body or b"{}")
    out = {k: d[k] for k in ("title", "body", "is_public", "is_published", "category_id") if k in d}
    for k in ("is_public", "is_published"):
        if isinstance(out.get(k), str):
            out[k] = out[k] in ("1", "true", "on")
    return out


@csrf_exempt
def articles(request):
    if denied := _auth(request):
        return denied
    eid = _eid(request)
    if eid is None:
        return JsonResponse({"message": "Action non autorisée."}, status=403)
    if request.method == "POST":
        try:
            return JsonResponse(s.row(s.save(actor=request.user, entity_id=eid, **_data(request)), True), status=201)
        except (ValidationError, PermissionDenied) as e:
            return _err(e)
    qs = Article.objects.filter(entity_id=eid).select_related("category")
    rows = s.search(qs, request.GET.get("q", "")) if request.GET.get("q") else qs
    return JsonResponse(
        {"data": [s.row(a) for a in rows], "can_manage": has_perm(request.user, "helpdesk.handle", entity_id=eid)}
    )


@csrf_exempt
def article(request, pk: int):
    if denied := _auth(request):
        return denied
    a = Article.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if a is None:
        return JsonResponse({"message": "Introuvable."}, status=404)
    if request.method == "PATCH":
        try:
            a = s.save(actor=request.user, entity_id=a.entity_id, article=a, **_data(request))
        except (ValidationError, PermissionDenied) as e:
            return _err(e)
    if request.method == "DELETE":
        if not has_perm(request.user, "helpdesk.handle", entity_id=a.entity_id):
            return JsonResponse({"message": "Action non autorisée."}, status=403)
        a.delete()
        return JsonResponse({}, status=204)
    return JsonResponse(s.row(a, True))


@csrf_exempt
def remove(request, pk: int):
    if denied := _auth(request):
        return denied
    a = Article.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if a is None or not has_perm(request.user, "helpdesk.handle", entity_id=a.entity_id):
        return JsonResponse({"message": "Action non autorisée."}, status=403)
    a.delete()
    return JsonResponse({"ok": True})


@csrf_exempt
def publish(request, pk: int):
    if denied := _auth(request):
        return denied
    a = Article.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if a is None:
        return JsonResponse({"message": "Introuvable."}, status=404)
    try:
        a = s.save(actor=request.user, entity_id=a.entity_id, article=a, is_public=not a.is_public)
    except (ValidationError, PermissionDenied) as e:
        return _err(e)
    return JsonResponse(s.row(a))


def suggest(request):
    """Articles close to a ticket subject, for the person who writes the ticket."""
    if denied := _auth(request):
        return denied
    eid = _eid(request)
    if eid is None:
        return JsonResponse({"data": []})
    qs = Article.objects.filter(entity_id=eid, is_published=True)
    return JsonResponse(
        {"data": [s.row(a) for a in s.search(qs, request.GET.get("q", ""))[:5]] if request.GET.get("q") else []}
    )


def public_list(request, entity: int):
    from omni.core.models import Entity

    e = Entity.objects.filter(pk=entity).first()
    qs = s.public_qs(entity) if e else Article.objects.none()
    rows = s.search(qs, request.GET.get("q", "")) if request.GET.get("q") else qs.select_related("category")
    return JsonResponse(
        {
            "entity": e.name if e else "",
            "open": bool(e) and qs.exists() or bool(request.GET.get("q")),
            "data": [s.row(a) for a in rows][:100],
        }
    )


def public_article(request, entity: int, slug: str):
    a = s.public_qs(entity).filter(slug=slug).first()
    if a is None:
        return JsonResponse({"message": "Introuvable."}, status=404)
    s.view(a)
    return JsonResponse(s.row(a, True))


@csrf_exempt
def public_vote(request, entity: int, slug: str):
    if request.method != "POST":
        return JsonResponse({}, status=405)
    a = s.public_qs(entity).filter(slug=slug).first()
    if a is None:
        return JsonResponse({"message": "Introuvable."}, status=404)
    s.vote(a, bool(json.loads(request.body or b"{}").get("helpful")))
    return JsonResponse({"ok": True})


urlpatterns = [
    path("helpdesk_kb/articles", articles),
    path("helpdesk_kb/articles/<int:pk>", article),
    path("helpdesk_kb/articles/<int:pk>/delete", remove),
    path("helpdesk_kb/articles/<int:pk>/public", publish),
    path("helpdesk_kb/suggest", suggest),
    path("helpdesk_kb/public/<int:entity>", public_list),
    path("helpdesk_kb/public/<int:entity>/<slug:slug>", public_article),
    path("helpdesk_kb/public/<int:entity>/<slug:slug>/vote", public_vote),
]
