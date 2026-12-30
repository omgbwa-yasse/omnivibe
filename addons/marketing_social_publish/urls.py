"""API of the add-on: the generic resources and actions of the kit, and the two screens /marketing/social."""
import json

from django.core.exceptions import ValidationError
from django.db.models import Count, Q
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.core.permissions import PermissionDenied, accessible_entities, has_perm
from omni.sector import module_urls

from . import connect
from . import services as s
from .models import Comment, Publication, SocialAccount

M = s.M
BOXES = {"new": Q(state="new"), "mine": Q(state="new"), "answered": Q(state="answered"), "closed": Q(state="closed"),
         "all": Q()}


def _entity(request, right: str, value):
    """(entity id, None), or (None, refusal)."""
    from omni.api import _auth

    if denied := _auth(request):
        return None, denied
    try:
        eid = int(value or 0)
    except (TypeError, ValueError):
        eid = 0
    rights = ("view", "manage") if right == "view" else (right,)
    if not accessible_entities(request.user).filter(pk=eid).exists() \
            or not any(has_perm(request.user, f"{M}.{r}", entity_id=eid) for r in rights):
        return None, JsonResponse({"message": "Forbidden", "permission": f"{M}.{right}"}, status=403)
    return eid, None


def _post(request):
    if request.method != "POST":
        return None, JsonResponse({"message": "Method not allowed"}, status=405)
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        data = None
    if not isinstance(data, dict):
        return None, JsonResponse({"message": "Expected a JSON object"}, status=400)
    return data, None


def _pub(p: Publication) -> dict:
    c = p.content
    return {"id": p.pk, "content_id": c.pk, "title": c.title, "body": c.body, "image": c.asset_url,
            "date": c.publish_on, "time": c.publish_time, "content_status": c.status,
            "network": p.network, "account": p.via.name,
            "demo": p.via.provider == "demo", "state": p.state, "error": p.error, "url": p.url,
            "comments": getattr(p, "n_comments", 0), "to_handle": getattr(p, "n_new", 0)}


def board(request):
    """Publications waiting, failed and out; the networks one may write on."""
    from addons.communication_meta.models import MetaAccount
    from omni.core.settings import get_setting

    eid, denied = _entity(request, "view", request.GET.get("entity"))
    if denied:
        return denied
    public = Q(comments__ours=False)
    pubs = Publication.objects.filter(entity_id=eid).select_related("content", "account", "social_account").annotate(
        n_comments=Count("comments", filter=public), n_new=Count("comments", filter=public & Q(comments__state="new")))
    accounts = [*MetaAccount.objects.filter(entity_id=eid, kind="page", is_active=True),
                *SocialAccount.objects.filter(entity_id=eid, is_active=True)]
    can = has_perm(request.user, f"{M}.operate", entity_id=eid)
    return JsonResponse({
        "waiting": [_pub(p) for p in pubs.filter(state="scheduled").order_by("content__publish_on",
                                                                            "content__publish_time", "id")[:100]],
        "failed": [_pub(p) for p in pubs.filter(state="failed")[:50]],
        "published": [_pub(p) for p in pubs.filter(state="published").order_by("-published_at", "-id")[:50]],
        "targets": [{"value": f"{s.ref(a)}:{n}", "network": n, "account": a.name, "demo": a.provider == "demo"}
                    for a in accounts for n in s.networks_of(a)],
        "approval": bool(get_setting("marketing", "approval.content_required", entity=eid)),
        "to_handle": Comment.objects.filter(entity_id=eid, parent=None, state="new").count(),
        "can_compose": can and has_perm(request.user, "marketing.add_contentitem", entity_id=eid),
        "can_operate": can})


@csrf_exempt
def compose(request):
    data, denied = _post(request)
    if denied:
        return denied
    eid, denied = _entity(request, "operate", data.get("entity"))
    if denied:
        return denied
    try:
        item, pubs, to_approve = s.compose(entity_id=eid, actor=request.user, data=data)
        # The content is saved: a refusal of the network stays on its publication, which is tried again.
        if data.get("now") is True and not to_approve:
            pubs = [s.publish_now(p, actor=request.user) for p in pubs]
    except (PermissionDenied, ValidationError) as e:
        return _refused(e)
    return JsonResponse({"id": item.pk, "to_approve": to_approve, "publications": [
        {"id": p.pk, "network": p.network, "state": p.state, "error": p.error} for p in pubs]}, status=201)


def _comment(c: Comment) -> dict:
    return {"id": c.pk, "author": c.author_name, "text": c.text, "at": c.posted_at, "ours": c.ours, "hidden": c.hidden}


def inbox(request):
    """Threads of comments (?box=new|mine|answered|closed|all) and the open one (?c=<id>)."""
    from omni.core.activation import is_enabled

    eid, denied = _entity(request, "view", request.GET.get("entity"))
    if denied:
        return denied
    box = request.GET.get("box") if request.GET.get("box") in BOXES else "new"
    base = Comment.objects.filter(entity_id=eid, parent=None)
    qs = base.filter(BOXES[box])
    if box == "mine":
        qs = qs.filter(assignee=request.user)
    if (network := request.GET.get("network")) in s.LABEL:
        qs = qs.filter(network=network)
    rows = qs.select_related("publication__content", "assignee").annotate(n=Count("replies"))[:100]
    ref = request.GET.get("c") or ""
    top = base.select_related("publication__content", "account", "social_account", "assignee") \
        .filter(pk=int(ref)).first() if ref.isdecimal() else None
    can = has_perm(request.user, f"{M}.operate", entity_id=eid)
    thread = None
    if top:
        thread = {**_comment(top), "network": top.network, "account": top.via.name, "state": top.state,
                  "post": top.publication.content.title if top.publication else "",
                  "post_text": top.publication.content.body if top.publication else "",
                  "post_url": top.publication.url if top.publication else "",
                  "assignee_id": top.assignee_id, "lead_id": top.lead_id, "reach": s.reach(top),
                  "replies": [_comment(r) for r in top.replies.order_by("posted_at", "id")]}
    return JsonResponse({
        "box": box, "threads": [{**_comment(c), "network": c.network, "state": c.state, "replies": c.n,
                                 "post": c.publication.content.title if c.publication else "",
                                 "assignee": (c.assignee.get_full_name() or c.assignee.get_username())
                                 if c.assignee else ""} for c in rows],
        "thread": thread, "canned": _canned(eid, request.user, top) if top and can else [],
        "agents": _agents(eid) if top and can else [],
        "counts": {"new": base.filter(state="new").count(),
                   "mine": base.filter(state="new", assignee=request.user).count()},
        "can_operate": can,
        "can_lead": can and is_enabled("crm", eid) and has_perm(request.user, "crm.add_lead", entity_id=eid)})


def _canned(eid: int, user, top: Comment) -> list[dict]:
    """The ready answers of the inbox (module 73), filled in for this visitor."""
    from modules.communication.models import CannedResponse
    from modules.communication.services import VAR

    values = {"name": top.author_name, "agent": user.get_full_name() or user.get_username(), "entity": str(top.entity)}
    rows = CannedResponse.objects.filter(entity_id=eid, is_active=True).filter(channel_kind__in=("", top.network))
    return [{"name": r.name, "text": VAR.sub(lambda m: values.get(m.group(1), ""), r.body)} for r in rows]


def _agents(eid: int) -> list[dict]:
    from django.contrib.auth import get_user_model

    users = get_user_model().objects.filter(is_active=True).order_by("last_name", "username")[:500]
    return [{"id": u.pk, "name": u.get_full_name() or u.get_username()} for u in users
            if has_perm(u, f"{M}.operate", entity_id=eid)]


@csrf_exempt
def refresh(request):
    data, denied = _post(request)
    if denied:
        return denied
    eid, denied = _entity(request, "operate", data.get("entity"))
    if denied:
        return denied
    n, errors = s.refresh(eid)
    return JsonResponse({"new": n, "errors": errors})


def _refused(e) -> JsonResponse:
    if isinstance(e, PermissionDenied):
        return JsonResponse({"message": "You do not have the right to do this.", "permission": e.permission},
                            status=403)
    errors = e.message_dict if hasattr(e, "error_dict") else {"__all__": e.messages}
    return JsonResponse({"message": "Invalid data", "errors": errors}, status=422)


def accounts(request):
    """The connected accounts, and the networks one may connect."""
    eid, denied = _entity(request, "view", request.GET.get("entity"))
    return denied or JsonResponse(connect.overview(eid, request.user))


@csrf_exempt
def account_op(request, op: str):
    """POST accounts/start {provider} → {url}; accounts/demo; accounts/disconnect {ref}."""
    data, denied = _post(request)
    if denied:
        return denied
    eid, denied = _entity(request, "manage", data.get("entity"))
    if denied:
        return denied
    try:
        if op == "start":
            return JsonResponse({"url": connect.start(entity_id=eid, actor=request.user,
                                                      provider=str(data.get("provider") or ""))})
        if op == "demo":
            return JsonResponse({"name": connect.demo(entity_id=eid, actor=request.user).name})
        if op == "disconnect":
            connect.disconnect(entity_id=eid, actor=request.user, ref=str(data.get("ref") or ""))
            return JsonResponse({"ok": True})
    except (PermissionDenied, ValidationError) as e:
        return _refused(e)
    return JsonResponse({"message": "Unknown action"}, status=404)


@csrf_exempt
def account_finish(request):
    """POST accounts/finish {code, state}: back from the network. The entity is the one the connection started in."""
    from omni.api import _auth

    if denied := _auth(request):
        return denied
    data, denied = _post(request)
    if denied:
        return denied
    try:
        eid, names = connect.finish(actor=request.user, code=str(data.get("code") or ""),
                                    state=str(data.get("state") or ""))
    except (PermissionDenied, ValidationError) as e:
        return _refused(e)
    return JsonResponse({"entity": eid, "names": names})


urlpatterns = [
    path(f"{M}/accounts", accounts),
    path(f"{M}/accounts/finish", account_finish),
    path(f"{M}/accounts/<slug:op>", account_op),
    path(f"{M}/board", board),
    path(f"{M}/compose", compose),
    path(f"{M}/inbox", inbox),
    path(f"{M}/refresh", refresh),
    *module_urls("omni_marketing_social_publish", M, [
        (Publication, "publish_now", s.publish_now), (Publication, "cancel", s.cancel),
        (Publication, "simulate_comment", s.simulate_comment),
        (Comment, "reply", s.reply), (Comment, "hide", s.hide), (Comment, "unhide", s.unhide),
        (Comment, "assign", s.assign), (Comment, "close", s.close), (Comment, "reopen", s.reopen),
        (Comment, "create_lead", s.create_lead)]),
]
