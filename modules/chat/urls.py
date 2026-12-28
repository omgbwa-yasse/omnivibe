"""API of module 15: generic resources (/apps/chat) limited to the channels one may read (RG02), and the routes of
the chat screen (/chat): feed (polling), post, open a discussion, presence, directory."""

import json
from dataclasses import dataclass

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.core.permissions import PermissionDenied, accessible_entities, ensure_perm
from omni.vertical import REGISTRY, VResource, _error

from . import (
    dashboard,  # noqa: F401  (indicators)
    i18n,  # noqa: F401  (French labels)
)
from . import services as s
from .models import Attachment, Channel, ChannelMember, Message, ModerationLog, Presence, Reaction, SavedMessage
from .workflows import channel_flow

M = "chat"
BASE = ["id", "entity_id"]
R = []


@dataclass(kw_only=True)
class ChatResource(VResource):
    """`scope` = lookup from the model to its channel ("" = the channel itself, "own" = rows of the user)."""
    scope: str | None = "channel"

    def queryset(self, request):
        qs = super().queryset(request)
        user = request.user
        if self.scope is None:
            return qs
        if self.scope == "own":
            return qs.filter(user=user)
        ids = list(accessible_entities(user).values_list("id", flat=True))
        readable = s.readable_channels(user, ids)
        qs = qs.filter(pk__in=readable) if self.scope == "" else qs.filter(**{f"{self.scope}__in": readable})
        if self.model is Message and not s.has_perm(user, f"{M}.moderate", entity_id=ids[0] if ids else 0):
            qs = qs.filter(hidden_at__isnull=True, deleted_at__isnull=True)
        return qs


def res(model, slug, label, group, fields, writable=(), scope="channel", **kw):
    kw.setdefault("filters", set())
    R.append(ChatResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, group=group,
                          fields=[*BASE, *fields], writable=list(writable), scope=scope, **kw))


TALK, ADMIN = "Discussions", "Administration"
CH_W = ["kind", "name", "topic", "description"]
res(Channel, "channels", "Canaux", TALK,
    [*CH_W, "unit_id", "last_message_at", "message_count", "status", "status_reason"], CH_W, scope="",
    workflow=channel_flow, validate=s.validate_channel, before_save=s.channel_rules, ordering="name",
    filters={"kind", "status", "unit_id"},
    actions={"join": s.join, "leave": s.leave, "mute": s.set_muted, "mark_read": s.mark_read,
             "export": s.export_channel}, action_perms=("manage_channels", "moderate"))
res(Message, "messages", "Messages", TALK,
    ["channel_id", "parent_id", "author_id", "body", "mentions", "mention_all", "reply_count", "is_pinned",
     "edited_at", "deleted_at", "hidden_at", "hidden_reason", "created_at"], ["channel_id", "parent_id", "body"],
    before_save=s.message_rules, ordering="-id", filters={"channel_id", "parent_id", "author_id", "is_pinned"},
    actions={"delete_message": s.delete_message, "hide": s.hide, "unhide": s.unhide, "pin": s.pin,
             "react": s.react, "save_message": s.save_message})
res(ChannelMember, "members", "Membres des canaux", TALK,
    ["channel_id", "user_id", "role", "muted", "last_read_at", "unread", "mentions_unread", "from_unit"],
    ["channel_id", "user_id", "role"], before_save=s.member_rules, filters={"channel_id", "user_id", "role"})
res(Attachment, "files", "Fichiers", TALK, ["message_id", "file", "filename", "content_type", "size", "sha256"],
    ["message_id", "file"], scope="message__channel", before_save=s.attachment_rules, filters={"message_id"})
res(Reaction, "reactions", "Réactions", TALK, ["message_id", "user_id", "emoji"], [], scope="message__channel",
    filters={"message_id"})
res(SavedMessage, "saved", "Messages enregistrés", TALK, ["message_id", "user_id", "note"], ["message_id", "note"],
    scope="own", before_save=s.saved_rules)
res(Presence, "presence", "Statuts", ADMIN, ["user_id", "state", "message", "until", "last_seen_at"],
    ["state", "message", "until"], scope=None, before_save=s.presence_rules, filters={"user_id", "state"})
res(ModerationLog, "moderation", "Journal de modération", ADMIN,
    ["message_id", "channel_id", "action", "reason", "excerpt", "created_by_id", "at"], [], scope=None,
    ordering="-id", filters={"channel_id", "action"}, action_perms=("moderate",))


# ── Routes of the chat screen ────────────────────────────────────────────────────────────────
def _ctx(request):
    from omni.api import _auth
    if denied := _auth(request):
        return denied, None
    try:
        entity_id = int(request.GET.get("entity") or json.loads(request.body or b"{}").get("entity_id"))
    except (TypeError, ValueError):
        return JsonResponse({"message": "entity is required"}, status=400), None
    try:
        ensure_perm(request.user, f"{M}.view_channel", entity_id=entity_id)
    except PermissionDenied as e:
        return _error(e), None
    return None, entity_id


def _int(v):
    return int(v) if v not in (None, "", "null") else None


@csrf_exempt
def feed_view(request):
    denied, entity_id = _ctx(request)
    if denied:
        return denied
    g = request.GET
    try:
        data = s.feed(request.user, entity_id, channel_id=_int(g.get("channel")), since=_int(g.get("since")) or 0,
                      before=_int(g.get("before")), parent_id=_int(g.get("parent")))
    except (PermissionDenied, ValidationError) as e:
        return _error(e)
    return JsonResponse(data)


@csrf_exempt
def post_view(request):
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    denied, entity_id = _ctx(request)
    if denied:
        return denied
    body = json.loads(request.body or b"{}")
    c = Channel.objects.filter(pk=_int(body.get("channel_id")), entity_id=entity_id).first()
    if c is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        m = s.post(user=request.user, channel=c, body=str(body.get("body", "")), parent_id=_int(body.get("parent_id")))
        if body.get("mark_read", True):
            s.mark_read(c, request.user)
    except (PermissionDenied, ValidationError) as e:
        return _error(e)
    return JsonResponse(s.serialize_message(m, request.user), status=201)


@csrf_exempt
def open_view(request):
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    denied, entity_id = _ctx(request)
    if denied:
        return denied
    body = json.loads(request.body or b"{}")
    try:
        c = s.open_discussion(actor=request.user, entity_id=entity_id, user_ids=list(body.get("user_ids") or []),
                              name=str(body.get("name", "")))
    except (PermissionDenied, ValidationError) as e:
        return _error(e)
    return JsonResponse({"id": c.pk, "kind": c.kind}, status=201)


@csrf_exempt
def presence_view(request):
    denied, entity_id = _ctx(request)
    if denied:
        return denied
    if request.method == "POST":
        body = json.loads(request.body or b"{}")
        try:
            p = s.set_presence(actor=request.user, entity_id=entity_id, state=str(body.get("state", "available")),
                               message=str(body.get("message", "")))
        except ValidationError as e:
            return _error(e)
        return JsonResponse({"state": p.state, "message": p.message})
    ids = [int(x) for x in request.GET.get("users", "").split(",") if x.strip().isdigit()][:200]
    rows = {p.user_id: {"state": s.visible_state(p), "message": p.message}
            for p in Presence.objects.filter(entity_id=entity_id, user_id__in=ids)}
    return JsonResponse({"presence": {str(i): rows.get(i, {"state": "offline", "message": ""}) for i in ids}})


@csrf_exempt
def people_view(request):
    """Directory of colleagues to start a discussion with (same entity), filtered by `q`."""
    denied, entity_id = _ctx(request)
    if denied:
        return denied
    from django.db.models import Q

    from omni.core.models import Assignment
    q = request.GET.get("q", "").strip()
    users = get_user_model().objects.filter(is_active=True, pk__in=Assignment.objects.filter(
        position__unit__entity_id=entity_id).values("user_id")).exclude(pk=request.user.pk)
    if q:
        users = users.filter(Q(username__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q))
    return JsonResponse({"people": [{"id": u.pk, "username": u.username, "name": u.get_full_name() or u.username}
                                    for u in users.order_by("first_name", "username")[:30]]})


@csrf_exempt
def browse_view(request):
    """Public and announcement channels one may join."""
    denied, entity_id = _ctx(request)
    if denied:
        return denied
    mine = ChannelMember.objects.filter(user=request.user).values("channel_id")
    rows = Channel.objects.filter(entity_id=entity_id, kind__in=["public", "announce"], status="active").exclude(
        pk__in=mine).order_by("name")
    return JsonResponse({"channels": [{"id": c.pk, "name": c.name, "topic": c.topic, "kind": c.kind,
                                       "members": c.members.count()} for c in rows[:200]]})


urlpatterns = [
    path(f"{M}/feed", feed_view), path(f"{M}/post", post_view), path(f"{M}/open", open_view),
    path(f"{M}/me/presence", presence_view), path(f"{M}/people", people_view), path(f"{M}/browse", browse_view),
] + [u for r in R for u in r.urls()]
assert [r.endpoint for r in REGISTRY[M]] == [r.endpoint for r in R]

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("chat", "channels", "saved", "files")
