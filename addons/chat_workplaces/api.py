"""API of the add-on chat_workplaces."""
from __future__ import annotations

from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response

from . import services as s


def _who(u) -> str | None:
    return (u.get_full_name() or u.get_username()) if u else None


def _msg(m, user) -> dict:
    return {"id": m.pk, "author": _who(m.author), "mine": m.author_id == user.pk, "body": m.body,
            "created_at": m.created_at, "edited": bool(m.edited_at)}


@api_view(["GET"])
def conversations(request):
    raw = request.query_params.get("entity")
    entity = int(raw) if raw and raw.isdigit() else None
    out = []
    for c in s.conversations(request.user, entity)[:100]:
        last = c.messages.order_by("-created_at").select_related("author").first()
        out.append({"id": c.pk, "name": c.name or c.get_kind_display(), "kind": c.kind,
                    "workplace": {"id": c.workplace_id, "name": c.workplace.name},
                    "last": {"author": _who(last.author), "body": last.body[:140], "at": last.created_at}
                    if last else None,
                    "unread": s.unread(request.user, c)})
    return Response(out)


@api_view(["GET", "POST"])
def conversation_messages(request, pk: int):
    c = s.readable(request.user, pk)
    if request.method == "POST":
        body = str(request.data.get("body", "")).strip()
        if not body:
            raise serializers.ValidationError({"body": ["Écrivez un message."]})
        m = s.post(request.user, c, body)
        return Response(_msg(m, request.user), status=201)
    from modules.workplaces import services as wp
    return Response({"conversation": {"id": c.pk, "name": c.name or c.get_kind_display(),
                                      "workplace": c.workplace.name, "can_post": wp.can_post(c, request.user)},
                     "messages": [_msg(m, request.user) for m in s.messages(request.user, c)]})
