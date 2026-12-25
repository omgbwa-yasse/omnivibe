import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from . import services as s
from .models import Tender

VIEW, MANAGE = "purchases.view", "purchases.manage"


def _eid(request, perm, raw):
    try:
        eid = int(raw or 0)
    except (TypeError, ValueError):
        return None
    ok = accessible_entities(request.user).filter(pk=eid).exists() and has_perm(request.user, perm, entity_id=eid)
    return eid if ok else None


def _tender(request, pk, perm):
    t = Tender.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if t is None:
        return None, JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, perm, entity_id=t.entity_id):
        return None, JsonResponse({"message": "Forbidden"}, status=403)
    return t, None


def _body(request):
    try:
        return json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return None


@csrf_exempt
def tenders(request):
    if denied := _auth(request):
        return denied
    if request.method == "GET":
        if (eid := _eid(request, VIEW, request.GET.get("entity"))) is None:
            return JsonResponse({"message": "Forbidden"}, status=403)
        return JsonResponse({"items": s.rows(eid), "can_manage": has_perm(request.user, MANAGE, entity_id=eid)})
    if request.method != "POST" or (body := _body(request)) is None:
        return JsonResponse({"message": "Bad request"}, status=400)
    if (eid := _eid(request, MANAGE, body.get("entity"))) is None:
        return JsonResponse({"message": "Forbidden"}, status=403)
    try:
        t = s.create(entity_id=eid, actor=request.user, title=body.get("title", ""), deadline=body.get("deadline"))
    except ValidationError as e:
        return JsonResponse({"message": "Invalid", "errors": e.message_dict}, status=422)
    return JsonResponse({"id": t.pk, "number": t.number}, status=201)


def detail(request, pk):
    if denied := _auth(request):
        return denied
    t, err = _tender(request, pk, VIEW)
    if err:
        return err
    manage = has_perm(request.user, MANAGE, entity_id=t.entity_id)
    return JsonResponse({**s.detail(t), "can_manage": manage, "suppliers": s.suppliers(t.entity_id) if manage else []})


ACTIONS = {
    "lines": lambda t, b, u: {"id": s.add_line(t, b).pk},
    "suppliers": lambda t, b, u: {"id": s.invite(t, b.get("supplier")).pk},
    "open": lambda t, b, u: {"state": s.open_tender(t, u).state},
    "bids": lambda t, b, u: {"total": str(s.record_bid(t, b).total)},
    "award": lambda t, b, u: {"order": str(s.award(t, b.get("bid"), u).pk)},
    "cancel": lambda t, b, u: {"state": s.cancel(t, u).state},
}


@csrf_exempt
def act(request, pk, action):
    if denied := _auth(request):
        return denied
    if request.method != "POST" or action not in ACTIONS or (body := _body(request)) is None:
        return JsonResponse({"message": "Bad request"}, status=400)
    t, err = _tender(request, pk, MANAGE)
    if err:
        return err
    try:
        return JsonResponse(ACTIONS[action](t, body, request.user))
    except ValidationError as e:
        return JsonResponse({"message": "Invalid", "errors": e.message_dict}, status=422)


urlpatterns = [
    path("purchases_tender/tenders", tenders),
    path("purchases_tender/tenders/<int:pk>", detail),
    path("purchases_tender/tenders/<int:pk>/<str:action>", act),
]
