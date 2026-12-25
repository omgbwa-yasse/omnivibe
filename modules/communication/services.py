"""Rules of module 73 Communication (RG01–RG18, docs/02-fonctionnalites.md §2.4).

Interface for the channels (docs/03 §3.8): `receive(...)` — called by the public webhook, by 138 Messagerie or by
any connector — files an incoming message in the right conversation."""

from __future__ import annotations

import datetime as dt
import re

from django.apps import apps
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import assign_number, emit, payload, require

from .models import (
    Announcement,
    AnnouncementRead,
    CannedResponse,
    ChannelAgent,
    Conversation,
    InboxChannel,
    MediaContact,
    Message,
    PressDistribution,
    PressRelease,
)

M = "communication"
OPEN = ("open", "pending")
SMS_ADDON = "addons.notifications_sms_whatsapp"

# Extension points for the connectors (add-on communication_meta…):
# SEND_GUARDS: fn(conv, data) called before an answer is written, raises a ValidationError to refuse it;
# SENDERS: fn(conv, msg, data) -> bool, True when the connector delivered (or failed) the message itself.
SEND_GUARDS: list = []
SENDERS: list = []
VAR = re.compile(r"\{\{\s*(\w+)\s*\}\}")


def _p(key: str, entity_id: int):
    return get_setting(M, key, entity=entity_id)


def _digits(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def _same_address(a: str, b: str) -> bool:
    if "@" in a or "@" in b:
        return a.strip().lower() == b.strip().lower()
    da, db = _digits(a), _digits(b)
    return bool(da) and da[-9:] == db[-9:]


# ── Inbox (F01–F07) ───────────────────────────────────────────────────────────────────────────


def find_contact(entity_id: int, address: str, name: str = ""):
    """RG03 — The module-9 contact behind the sender (email, or last 9 digits of the phone)."""
    from modules.contacts.selectors import find_duplicates

    email, phone = (address, "") if "@" in address else ("", address)
    hits = [c for c in find_duplicates(entity_id=entity_id, email=email, phone=phone) if c.kind == "person"]
    return hits[0] if hits else None


def pick_agent(channel: InboxChannel):
    """RG04 — The active agent of the channel with the fewest open conversations, else the default agent."""
    agents = list(ChannelAgent.objects.filter(channel=channel, is_active=True).values_list("user_id", flat=True))
    if not agents:
        return channel.default_assignee
    load = dict(Conversation.objects.filter(entity_id=channel.entity_id, status__in=OPEN, assignee_id__in=agents)
                .values_list("assignee_id").annotate(n=Count("id")))
    from django.contrib.auth import get_user_model

    best = min(agents, key=lambda uid: (load.get(uid, 0), uid))
    return get_user_model().objects.get(pk=best)


def response_minutes(channel: InboxChannel) -> int:
    return channel.first_response_minutes or int(_p("sla.first_response_minutes", channel.entity_id))


@transaction.atomic
def receive(*, channel: InboxChannel, address: str, body: str, name: str = "", subject: str = "",
            external_id: str = "", attachment_url: str = "") -> Message:
    """F01 / RG02–RG05 — File an incoming message: same open conversation of the sender on the channel (a resolved
    one reopens within P03 days), else a new numbered conversation, linked to the contact, a CRM lead created for
    an unknown sender when the channel says so, an agent assigned and the first-response deadline set."""
    address = (address or "").strip()
    require(bool(address) and bool((body or "").strip() or attachment_url), "RG02",
            _("A sender and a message are required."))
    if external_id:
        done = Message.objects.filter(conversation__channel=channel, external_id=external_id[:120]).first()
        if done:
            return done
    now = timezone.now()
    reopen = now - dt.timedelta(days=int(_p("conversation.reopen_days", channel.entity_id)))
    conv = None
    for c in (Conversation.objects.select_for_update().filter(channel=channel, archived_at__isnull=True)
              .filter(Q(status__in=OPEN) | Q(status="resolved", resolved_at__gte=reopen)).order_by("-last_message_at")):
        if _same_address(c.customer_address, address):
            conv = c
            break
    if conv is None:
        conv = Conversation(entity_id=channel.entity_id, channel=channel, customer_address=address[:200],
                            customer_name=(name or "")[:150], subject=(subject or body or "")[:200].split("\n")[0])
        conv.contact = find_contact(channel.entity_id, address, name)
        if conv.contact is None and channel.auto_lead and apps.is_installed("modules.crm"):
            from modules.crm import services as crm

            email = address if "@" in address else ""
            conv.lead = crm.create_lead(
                entity_id=channel.entity_id, title=_("%(channel)s — %(who)s") % {"channel": channel.name,
                                                                                 "who": name or address},
                source_code="social" if channel.kind in ("facebook", "instagram") else
                ("web" if channel.kind == "webchat" else "phone"),
                contact_name=name, email=email, phone="" if email else address, description=body[:2000])
        elif conv.contact is not None and apps.is_installed("modules.crm"):
            from modules.crm.models import Opportunity

            conv.opportunity = Opportunity.objects.filter(entity_id=channel.entity_id, contact=conv.contact,
                                                          status="open").order_by("-created_at").first()
        conv.assignee = pick_agent(channel)
        conv.response_due_at = now + dt.timedelta(minutes=response_minutes(channel))
        assign_number(conv, module=M, setting="numbering.conversation_pattern", name="conversation")
        conv.save()
        emit("communication.conversation.created", payload(conv, None, assignee_id=conv.assignee_id,
                                                           lead_id=conv.lead_id))
    elif conv.status != "open":
        conv.status, conv.resolved_at = "open", None           # the customer wrote again: an answer is due
        conv.response_due_at, conv.is_overdue = now + dt.timedelta(minutes=response_minutes(channel)), False
    msg = Message.objects.create(entity_id=conv.entity_id, conversation=conv, direction="in", body=body or "",
                                 attachment_url=attachment_url[:500], external_id=(external_id or "")[:120])
    conv.last_message_at = conv.last_inbound_at = now
    conv.unread = (conv.unread or 0) + 1
    if name and not conv.customer_name:
        conv.customer_name = name[:150]
    conv.save()
    emit("communication.message.received", payload(conv, None, message_id=msg.pk, assignee_id=conv.assignee_id))
    return msg


def _render(text: str, conv: Conversation, actor) -> str:
    values = {"name": conv.customer_name or "", "agent": actor.get_full_name() or actor.get_username(),
              "entity": str(conv.channel.entity)}
    return VAR.sub(lambda m: values.get(m.group(1), ""), text or "")


def _send(conv: Conversation, msg: Message, data: dict | None = None) -> None:
    """RG06 — Out through the channel: email by mail, SMS / WhatsApp by the add-on; the other channels (social
    networks, phone) are recorded as « to send by hand » until their connector is installed."""
    kind, channel = conv.channel.kind, conv.channel
    try:
        for sender in SENDERS:
            if sender(conv, msg, data or {}):
                return
        if kind == "email":
            body = msg.body + (f"\n\n-- \n{channel.signature}" if channel.signature else "")
            send_mail(subject=f"Re: {conv.subject or conv.number}", message=body, from_email=channel.address or None,
                      recipient_list=[conv.customer_address])
            msg.delivery = "sent"
        elif kind in ("sms", "whatsapp") and apps.is_installed(SMS_ADDON):
            from addons.notifications_sms_whatsapp import services as sms

            out = sms.send(entity_id=conv.entity_id, phone=conv.customer_address, body=msg.body, channel=kind,
                           source=f"communication:{conv.number}")
            msg.delivery, msg.error = ("failed", out.error[:255]) if out.status == "failed" else ("sent", "")
        else:
            msg.delivery = "manual"
    except Exception as e:                                        # noqa: BLE001 — the reply stays in the thread
        msg.delivery, msg.error = "failed", str(e)[:255]
    msg.save(update_fields=["delivery", "error", "updated_at"])


def reply(conv: Conversation, actor, data) -> Message:
    """F03 — Answer the customer (text, or a canned response by its shortcut). The first answer stamps the
    response time; the conversation waits for the customer (RG07)."""
    require(conv.status in OPEN + ("resolved",), "RG07", _("A closed conversation is read only."))
    text = (data.get("text") or "").strip()
    if shortcut := (data.get("canned") or "").strip().lstrip("/"):
        canned = CannedResponse.objects.filter(entity_id=conv.entity_id, shortcut=shortcut, is_active=True).first()
        require(canned is not None, "RG08", _("Unknown canned response: /%s") % shortcut)
        text = (text + "\n\n" if text else "") + canned.body
    require(bool(text), "RG07", _("Write the answer."), "text")
    for guard_ in SEND_GUARDS:
        guard_(conv, data)
    now = timezone.now()
    msg = Message.objects.create(entity_id=conv.entity_id, conversation=conv, direction="out", author=actor,
                                 body=_render(text, conv, actor), created_by=actor)
    _send(conv, msg, data)
    if conv.first_response_at is None:
        conv.first_response_at = now
    conv.is_overdue, conv.unread, conv.last_message_at = False, 0, now
    conv.response_due_at = None
    if not conv.assignee_id:
        conv.assignee = actor
    if conv.status == "open" and data.get("wait", True) not in (False, "false", "0"):
        conv.status = "pending"
    elif conv.status == "resolved":
        conv.status, conv.resolved_at = "pending", None
    conv.save()
    emit("communication.message.sent", payload(conv, actor, message_id=msg.pk, delivery=msg.delivery))
    return msg


def add_note(conv: Conversation, actor, data) -> Message:
    """F04 — Internal note: never sent to the customer."""
    text = (data.get("text") or "").strip()
    require(bool(text), "RG07", _("Write the note."), "text")
    return Message.objects.create(entity_id=conv.entity_id, conversation=conv, direction="note", author=actor,
                                  body=text, created_by=actor)


def assign(conv: Conversation, actor, data) -> Conversation:
    """F05 — Give the conversation to another agent (assignee_id), or to the least busy agent of the channel."""
    from django.contrib.auth import get_user_model

    uid = data.get("assignee_id")
    conv.assignee = get_user_model().objects.get(pk=int(uid)) if uid else pick_agent(conv.channel)
    conv.save(update_fields=["assignee", "updated_at"])
    emit("communication.conversation.assigned", payload(conv, actor, assignee_id=conv.assignee_id))
    return conv


def mark_read(conv: Conversation, actor, data) -> Conversation:
    Conversation.objects.filter(pk=conv.pk).update(unread=0)
    conv.unread = 0
    return conv


def to_lead(conv: Conversation, actor, data) -> Conversation:
    """F06 — Create the CRM lead of this conversation now (when the channel did not do it)."""
    require(apps.is_installed("modules.crm"), "RG05", _("The CRM is not installed."))
    require(conv.lead_id is None, "RG05", _("This conversation already has a lead."))
    from modules.crm import services as crm

    email = conv.customer_address if "@" in conv.customer_address else ""
    first = conv.messages.filter(direction="in").order_by("created_at").first()
    conv.lead = crm.create_lead(entity_id=conv.entity_id, title=conv.subject or conv.customer_address, actor=actor,
                                contact_name=conv.customer_name or (conv.contact.name if conv.contact_id else ""),
                                email=email, phone="" if email else conv.customer_address,
                                description=first.body[:2000] if first else "")
    conv.save(update_fields=["lead", "updated_at"])
    return conv


def guard_resolve(conv: Conversation, actor, data) -> None:
    if data.get("satisfaction"):
        value = int(data["satisfaction"])
        require(1 <= value <= 5, "RG09", _("Satisfaction is between 1 and 5."), "satisfaction")
        conv.satisfaction = value


def effect_resolve(conv: Conversation, actor, data) -> None:
    conv.resolved_at, conv.is_overdue, conv.response_due_at, conv.unread = timezone.now(), False, None, 0


def effect_reopen(conv: Conversation, actor, data) -> None:
    conv.resolved_at = None


def sweep(entity_id: int, now: dt.datetime | None = None) -> dict:
    """Scheduled task communication_sweep: late first responses (RG10) and resolved conversations closed after
    P04 days (RG11)."""
    now = now or timezone.now()
    late = Conversation.objects.filter(entity_id=entity_id, status="open", is_overdue=False,
                                       response_due_at__lt=now)
    flagged = 0
    for conv in late:
        Conversation.objects.filter(pk=conv.pk).update(is_overdue=True)
        emit("communication.conversation.overdue", payload(conv, None, assignee_id=conv.assignee_id))
        flagged += 1
    limit = now - dt.timedelta(days=int(_p("conversation.close_after_days", entity_id)))
    closed = Conversation.objects.filter(entity_id=entity_id, status="resolved", resolved_at__lt=limit).update(
        status="closed")
    return {"overdue": flagged, "closed": closed}


# ── Press relations (F08–F10) ─────────────────────────────────────────────────────────────────


def guard_press_approve(rel: PressRelease, actor, data) -> None:
    """RG12 — Four-eyes on what the organisation says publicly (P05)."""
    if _p("press.four_eyes", rel.entity_id):
        require(actor.id not in (rel.author_id, rel.created_by_id), "RG12",
                _("Someone else than the author approves the press release."))
    require(bool(rel.body.strip()), "RG12", _("Write the press release."))
    rel.approved_by = actor


def recipients(rel: PressRelease):
    qs = MediaContact.objects.filter(entity_id=rel.entity_id, is_active=True, archived_at__isnull=True)
    if rel.press_list:
        qs = qs.filter(lists__icontains=rel.press_list)
    return [m for m in qs.select_related("contact") if m.contact.email]


def guard_publish(rel: PressRelease, actor, data) -> None:
    """RG13 — Approved first (P06), never before its embargo."""
    if _p("press.approval_required", rel.entity_id):
        require(rel.status == "approved", "RG13", _("This press release must be approved first."))
    require(rel.embargo_until is None or rel.embargo_until <= timezone.now(), "RG13",
            _("Under embargo until %s.") % timezone.localtime(rel.embargo_until).strftime("%d/%m/%Y %H:%M")
            if rel.embargo_until else "")
    rel.link = (data.get("link") or rel.link or "")[:500]


def effect_publish(rel: PressRelease, actor, data) -> None:
    """F09 — Send the release to its press list (one email each, failures kept) and stamp the publication."""
    rel.published_at = timezone.now()
    sent = 0
    for mc in recipients(rel):
        dist, _created = PressDistribution.objects.get_or_create(
            entity_id=rel.entity_id, release=rel, media_contact=mc, defaults={"email": mc.contact.email})
        if dist.sent_at:
            continue
        try:
            send_mail(subject=f"[Communiqué] {rel.title}", message=f"{rel.summary}\n\n{rel.body}".strip(),
                      from_email=None, recipient_list=[dist.email])
            dist.sent_at = timezone.now()
            sent += 1
        except Exception as e:                                    # noqa: BLE001
            dist.error = str(e)[:255]
        dist.save(update_fields=["sent_at", "error", "updated_at"])
    rel.sent_count = PressDistribution.objects.filter(release_id=rel.pk).exclude(sent_at=None).count()


# ── Internal announcements (F11) ──────────────────────────────────────────────────────────────


def guard_announce(a: Announcement, actor, data) -> None:
    require(a.publish_until is None or a.publish_from is None or a.publish_until > a.publish_from, "RG14",
            _("The end of visibility is after its start."), "publish_until")


def effect_announce(a: Announcement, actor, data) -> None:
    a.published_at = timezone.now()
    a.author = a.author or actor


def visible_to(user, entity_id: int):
    """RG15 — Published announcements of the period, for the whole entity or for one of the user's units."""
    from omni.core.models import Assignment

    now, today = timezone.now(), timezone.localdate()
    units = set(Assignment.objects.filter(user=user, position__unit__entity_id=entity_id, starts_on__lte=today)
                .filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today)).values_list("position__unit_id", flat=True))
    qs = Announcement.objects.filter(entity_id=entity_id, status="published", archived_at__isnull=True).filter(
        Q(publish_from__isnull=True) | Q(publish_from__lte=now)).filter(
        Q(publish_until__isnull=True) | Q(publish_until__gte=now))
    return [a for a in qs if not a.audience_units or units & {int(u) for u in a.audience_units}]


def acknowledge(a: Announcement, actor, data) -> dict:
    """F11 / RG16 — The reader confirms he read it (counted for the announcements that require it)."""
    require(a.status == "published", "RG16", _("Only a published announcement can be acknowledged."))
    require(a in visible_to(actor, a.entity_id), "RG16", _("This announcement is not addressed to you."))
    read, _created = AnnouncementRead.objects.get_or_create(entity_id=a.entity_id, announcement=a, user=actor)
    if not read.acknowledged:
        read.acknowledged = True
        read.save(update_fields=["acknowledged", "updated_at"])
    return {"acknowledged": AnnouncementRead.objects.filter(announcement=a, acknowledged=True).count()}


def ack_rate(a: Announcement) -> dict:
    """R04 — Readers who acknowledged / people targeted."""
    from omni.core.models import Assignment

    today = timezone.localdate()
    people = Assignment.objects.filter(position__unit__entity_id=a.entity_id, starts_on__lte=today).filter(
        Q(ends_on__isnull=True) | Q(ends_on__gte=today))
    if a.audience_units:
        people = people.filter(position__unit_id__in=[int(u) for u in a.audience_units])
    target = people.values("user_id").distinct().count()
    done = AnnouncementRead.objects.filter(announcement=a, acknowledged=True).count()
    return {"target": target, "acknowledged": done, "rate": round(done * 100 / target, 1) if target else 0.0}


def ack_stats(a: Announcement, actor, data) -> dict:
    return ack_rate(a)


# ── Brand assets and plan (F12–F13) ───────────────────────────────────────────────────────────


def validate_asset(asset) -> None:
    """RG17 — A file or a value (a colour, a font)."""
    require(bool(asset.file_url or asset.value), "RG17", _("Give the file or the value."), "file_url")
    if asset.kind == "color" and asset.value:
        require(bool(re.fullmatch(r"#[0-9A-Fa-f]{6}", asset.value.strip())), "RG17",
                _("A colour is written #RRGGBB."), "value")


def validate_action(action) -> None:
    """RG18 — An action falls inside the plan's year."""
    require(action.due_on.year == action.plan.year, "RG18", _("The action is planned in the plan's year."), "due_on")


def plan_progress(plan, actor, data) -> dict:
    """R05 — Actions done, late and spent of a communication plan."""
    acts = plan.actions.filter(archived_at__isnull=True)
    today = timezone.localdate()
    done = acts.filter(state="done").count()
    total = acts.exclude(state="dropped").count()
    spent = sum((a.cost for a in acts.exclude(state="dropped")), start=plan.budget * 0)
    return {"actions": total, "done": done, "late": acts.filter(state__in=("todo", "doing"), due_on__lt=today).count(),
            "progress": round(done * 100 / total, 1) if total else 0.0, "spent": spent, "budget": plan.budget}


def counts_for(user, entity_id: int) -> dict:
    """Inbox counters of a user (menu badges)."""
    mine = Conversation.objects.filter(entity_id=entity_id, assignee=user, status__in=OPEN)
    return {"mine": mine.count(), "unread": mine.filter(unread__gt=0).count(),
            "unassigned": Conversation.objects.filter(entity_id=entity_id, status="open", assignee=None).count(),
            "late": mine.filter(is_overdue=True).count()}
