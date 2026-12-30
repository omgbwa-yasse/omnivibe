"""Discussion of a topic, for the members of the association (portal): read the replies, add one."""
from django.apps import apps
from django.db.models import Q
from django.utils.translation import gettext as _
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from modules.associations.addons import addon_on

from .models import ForumMessage, ForumTopic

LAST = 200
MAX_LENGTH = 5000


def _member(user, topic):
    """The active member behind this login, in the association of the topic; None closes the discussion."""
    if not apps.is_installed("addons.associations_portal"):
        return None
    from addons.associations_portal.models import PortalAccount

    if not all(addon_on(name, topic.association) for name in ("associations_portal", "associations_forum")):
        return None
    account = (PortalAccount.objects.filter(user=user, status="active", archived_at__isnull=True,
                                            member__association_id=topic.association_id, member__status="active")
               .select_related("member").order_by("pk").first())
    return account.member if account else None


def _row(message, member) -> dict:
    return {"id": message.pk, "author": message.member.contact.name, "mine": message.member_id == member.pk,
            "body": message.body, "created_at": message.created_at.isoformat()}


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def replies(request, topic_id: int):
    topic = (ForumTopic.objects.filter(pk=topic_id, archived_at__isnull=True)
             .filter(Q(status="open") | Q(status="closed")).select_related("association").first())
    member = _member(request.user, topic) if topic else None
    if member is None:
        return Response({"message": _("This discussion was not found.")}, status=404)
    if request.method == "GET":
        rows = list(ForumMessage.objects.filter(topic=topic, archived_at__isnull=True)
                    .select_related("member__contact").order_by("-created_at", "-pk")[:LAST])
        return Response({"open": topic.status == "open", "data": [_row(m, member) for m in reversed(rows)]})
    if topic.status != "open":
        return Response({"message": _("This discussion is closed.")}, status=409)
    body = str(request.data.get("body") or "").strip()
    if not body or len(body) > MAX_LENGTH:
        error = _("Write a message of at most %(n)s characters.") % {"n": MAX_LENGTH}
        return Response({"message": error, "errors": {"body": [error]}}, status=422)
    message = ForumMessage.objects.create(entity_id=topic.entity_id, topic=topic, member=member, body=body,
                                          created_by=request.user)
    return Response(_row(message, member), status=201)
