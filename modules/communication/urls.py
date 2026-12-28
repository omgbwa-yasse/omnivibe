"""API and generic screens of module 73 (/apps/communication), the public inbound webhook of the channels, the
inbox view (conversations with their thread) and the announcements feed."""

import functools
import json

from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.core.permissions import accessible_entities, ensure_perm, has_perm
from omni.vertical import REGISTRY, VResource

from . import services as s
from .models import (
    Announcement,
    BrandAsset,
    CannedResponse,
    ChannelAgent,
    CommunicationPlan,
    Conversation,
    InboxChannel,
    MediaContact,
    MediaCoverage,
    Message,
    PlanAction,
    PressDistribution,
    PressRelease,
)
from .workflows import announcement_flow, conversation_flow, plan_flow, press_flow

M = "communication"
BASE = ["id", "entity_id"]
REF = ["code", "name", "order", "is_active"]
R = []


def guard(perm: str, fn):
    @functools.wraps(fn)
    def run(obj, actor, data):
        ensure_perm(actor, f"{M}.{perm}", entity_id=obj.entity_id)
        return fn(obj, actor, data)

    return run


def res(model, slug, label, group, fields, writable=(), **kw):
    R.append(VResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, group=group,
                       fields=[*BASE, *fields], writable=list(writable), **kw))


INBOX, PRESS, INTERNAL, BRAND = "Boîte de réception", "Relations presse", "Communication interne", "Marque et plan"

res(Conversation, "conversations", "Conversations", INBOX,
    ["number", "channel_id", "subject", "customer_name", "customer_address", "contact_id", "lead_id",
     "opportunity_id", "assignee_id", "priority", "tags", "last_message_at", "last_inbound_at", "first_response_at",
     "response_due_at", "is_overdue", "unread", "resolved_at", "satisfaction", "status", "status_reason"],
    ["subject", "customer_name", "contact_id", "opportunity_id", "priority", "tags"],
    workflow=conversation_flow, ordering="-last_message_at",
    filters={"status", "channel_id", "assignee_id", "is_overdue", "contact_id", "lead_id", "priority", "number"},
    actions={"reply": guard("reply_conversation", s.reply), "note": guard("change_conversation", s.add_note),
             "assign": guard("assign_conversation", s.assign), "mark_read": guard("view_conversation", s.mark_read),
             "to_lead": guard("change_conversation", s.to_lead)},
    action_perms=("reply_conversation", "assign_conversation"), icon="inbox", short="Conversations")
res(Message, "messages", "Messages", INBOX,
    ["conversation_id", "direction", "author_id", "body", "attachment_url", "delivery", "error", "created_at"], [],
    ordering="created_at", filters={"conversation_id", "direction", "delivery"})
res(InboxChannel, "channels", "Canaux", INBOX,
    [*REF, "kind", "address", "token", "default_assignee_id", "auto_lead", "first_response_minutes", "signature"],
    [*REF, "kind", "address", "default_assignee_id", "auto_lead", "first_response_minutes", "signature"],
    filters={"is_active", "kind"})
res(ChannelAgent, "channel-agents", "Agents des canaux", INBOX, ["channel_id", "user_id", "is_active"],
    ["channel_id", "user_id", "is_active"], filters={"channel_id", "user_id"})
res(CannedResponse, "canned-responses", "Réponses types", INBOX, [*REF, "shortcut", "body", "channel_kind"],
    [*REF, "shortcut", "body", "channel_kind"], filters={"is_active", "shortcut"})

res(PressRelease, "press-releases", "Communiqués de presse", PRESS,
    ["number", "title", "summary", "body", "embargo_until", "press_list", "spokesperson_id", "author_id",
     "approved_by_id", "approved_at", "published_at", "link", "sent_count", "status", "status_reason"],
    ["title", "summary", "body", "embargo_until", "press_list", "spokesperson_id", "author_id"],
    workflow=press_flow, ordering="-created_at",
    numbering={"setting": "numbering.press_pattern", "name": "press"}, filters={"status", "press_list", "number"},
    icon="newspaper")
res(MediaContact, "media-contacts", "Journalistes et médias", PRESS,
    ["contact_id", "outlet", "media_type", "beat", "lists", "is_active"],
    ["contact_id", "outlet", "media_type", "beat", "lists", "is_active"], filters={"media_type", "is_active"})
res(PressDistribution, "press-distributions", "Envois aux médias", PRESS,
    ["release_id", "media_contact_id", "email", "sent_at", "error"], [], filters={"release_id"})
res(MediaCoverage, "coverage", "Retombées presse", PRESS,
    ["release_id", "outlet", "title", "url", "published_on", "tone", "reach", "ad_value"],
    ["release_id", "outlet", "title", "url", "published_on", "tone", "reach", "ad_value"], ordering="-published_on",
    filters={"release_id", "tone", "published_on"})

res(Announcement, "announcements", "Annonces internes", INTERNAL,
    ["title", "body", "audience_units", "publish_from", "publish_until", "pinned", "requires_ack", "author_id",
     "published_at", "status", "status_reason"],
    ["title", "body", "audience_units", "publish_from", "publish_until", "pinned", "requires_ack"],
    workflow=announcement_flow, ordering="-created_at", filters={"status", "pinned"},
    actions={"acknowledge": guard("view_announcement", s.acknowledge), "ack_stats": guard("view_announcement", s.ack_stats)}, icon="bell")

res(BrandAsset, "brand-assets", "Charte et banque de visuels", BRAND,
    [*REF, "kind", "file_url", "value", "tags", "rights", "credit", "rights_until"],
    [*REF, "kind", "file_url", "value", "tags", "rights", "credit", "rights_until"], validate=s.validate_asset,
    filters={"is_active", "kind"}, icon="palette")
res(CommunicationPlan, "plans", "Plans de communication", BRAND,
    ["name", "year", "objective", "audiences", "key_messages", "budget", "owner_id", "status", "status_reason"],
    ["name", "year", "objective", "audiences", "key_messages", "budget", "owner_id"], workflow=plan_flow,
    ordering="-year", filters={"year", "status"},
    actions={"progress": guard("view_communicationplan", s.plan_progress)})
res(PlanAction, "plan-actions", "Actions du plan", BRAND,
    ["plan_id", "title", "channel", "audience", "due_on", "owner_id", "cost", "indicator", "target_value",
     "actual_value", "state"],
    ["plan_id", "title", "channel", "audience", "due_on", "owner_id", "cost", "indicator", "target_value",
     "actual_value", "state"], validate=s.validate_action, ordering="due_on", filters={"plan_id", "state", "owner_id"})


# ── Non-CRUD views ────────────────────────────────────────────────────────────────────────────


def inbound_view(request, token: str):
    """Public webhook of a channel (RG02): {"from", "name", "body", "subject", "external_id", "attachment_url"}.
    The connector of WhatsApp, Messenger, the website chat or a mail gateway posts here with the channel key."""
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    try:
        channel = InboxChannel.objects.get(token=token, is_active=True, archived_at__isnull=True)
    except ObjectDoesNotExist:
        return JsonResponse({"message": "Unknown channel"}, status=404)
    try:
        data = json.loads(request.body or b"{}") if (request.content_type or "").startswith("application/json") \
            else request.POST.dict()
    except ValueError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    try:
        msg = s.receive(channel=channel, address=str(data.get("from", ""))[:200], body=str(data.get("body", "")),
                        name=str(data.get("name", ""))[:150], subject=str(data.get("subject", ""))[:200],
                        external_id=str(data.get("external_id", ""))[:120],
                        attachment_url=str(data.get("attachment_url", ""))[:500])
    except ValidationError as e:
        return JsonResponse({"message": "Invalid", "errors": e.message_dict}, status=400)
    return JsonResponse({"ok": True, "conversation": msg.conversation.number})


def _entity(request, perm: str):
    from omni.api import _auth

    if denied := _auth(request):
        return None, denied
    ids = list(accessible_entities(request.user).values_list("id", flat=True))
    try:
        eid = int(request.GET.get("entity") or 0)
    except ValueError:
        eid = 0
    eid = eid if eid in ids else (ids[0] if ids else 0)
    if not eid or not has_perm(request.user, f"{M}.{perm}", entity_id=eid):
        return None, JsonResponse({"message": "Forbidden"}, status=403)
    return eid, None


def inbox_view(request):
    """F02 — The inbox: conversations of a box (mine, unassigned, all, late, waiting) and the open thread."""
    eid, denied = _entity(request, "view_conversation")
    if denied:
        return denied
    box = request.GET.get("box", "mine")
    qs = Conversation.objects.filter(entity_id=eid, archived_at__isnull=True).select_related("channel", "assignee")
    qs = {"mine": qs.filter(assignee=request.user, status__in=s.OPEN),
          "unassigned": qs.filter(assignee=None, status="open"), "late": qs.filter(status="open", is_overdue=True),
          "waiting": qs.filter(status="pending"), "resolved": qs.filter(status__in=("resolved", "closed"))
          }.get(box, qs.filter(status__in=s.OPEN))
    if q := request.GET.get("q", "").strip():
        qs = qs.filter(customer_name__icontains=q) | qs.filter(customer_address__icontains=q) | qs.filter(
            subject__icontains=q)
    rows = [{"id": c.id, "number": c.number, "customer": c.customer_name or c.customer_address,
             "address": c.customer_address, "subject": c.subject, "channel": c.channel.name,
             "kind": c.channel.kind, "status": c.status, "unread": c.unread, "late": c.is_overdue,
             "assignee": (c.assignee.get_full_name() or c.assignee.get_username()) if c.assignee_id else "",
             "last": c.last_message_at.isoformat() if c.last_message_at else None}
            for c in qs.order_by("-last_message_at")[:200]]
    thread = None
    if (cid := request.GET.get("c", "")).isdigit():
        conv = Conversation.objects.filter(entity_id=eid, pk=int(cid)).select_related("contact", "lead").first()
        if conv:
            thread = {"id": conv.id, "number": conv.number, "status": conv.status,
                      "customer": conv.customer_name or conv.customer_address, "address": conv.customer_address,
                      "contact_id": str(conv.contact_id) if conv.contact_id else None, "lead_id": conv.lead_id,
                      "opportunity_id": conv.opportunity_id, "allowed": conversation_flow.allowed(conv, request.user),
                      "messages": [{"id": m.id, "direction": m.direction, "body": m.body, "delivery": m.delivery,
                                    "at": m.created_at.isoformat(),
                                    "author": (m.author.get_full_name() or m.author.get_username())
                                    if m.author_id else ""}
                                   for m in conv.messages.select_related("author").order_by("created_at")[:500]]}
    canned = list(CannedResponse.objects.filter(entity_id=eid, is_active=True).values("shortcut", "name"))
    return JsonResponse({"box": box, "conversations": rows, "thread": thread, "canned": canned,
                         "counts": s.counts_for(request.user, eid),
                         "can_reply": has_perm(request.user, f"{M}.reply_conversation", entity_id=eid)})


def feed_view(request):
    """F11 — Announcements addressed to the connected user, with his read receipts."""
    eid, denied = _entity(request, "view_announcement")
    if denied:
        return denied
    from .models import AnnouncementRead

    mine = set(AnnouncementRead.objects.filter(user=request.user, acknowledged=True).values_list(
        "announcement_id", flat=True))
    items = [{"id": a.id, "title": a.title, "body": a.body, "pinned": a.pinned, "requires_ack": a.requires_ack,
              "acknowledged": a.id in mine, "published_at": a.published_at.isoformat() if a.published_at else None}
             for a in s.visible_to(request.user, eid)]
    items.sort(key=lambda i: i["published_at"] or "", reverse=True)
    items.sort(key=lambda i: not i["pinned"])                      # pinned first, then the newest
    return JsonResponse({"items": items})


urlpatterns = [
    path(f"{M}/inbound/<str:token>", csrf_exempt(inbound_view)),
    path(f"{M}/inbox", inbox_view),
    path(f"{M}/feed", feed_view),
    *[u for r in R for u in r.urls()],
]

from . import dashboard  # noqa: E402,F401

assert [r.endpoint for r in REGISTRY[M]] == [r.endpoint for r in R]

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("communication", "conversations", "announcements", "press-releases")
