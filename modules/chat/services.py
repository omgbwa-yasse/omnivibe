"""Business rules of module 15 Internal chat (docs/02-fonctionnalites.md, RG01–RG12)."""

from __future__ import annotations

import datetime as dt
import hashlib
import re

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import PermissionDenied, has_perm
from omni.core.settings import get_setting
from omni.vertical import emit, require

from .models import Attachment, Channel, ChannelMember, Message, ModerationLog, Presence, Reaction, SavedMessage

M = "chat"
P = "chat."
NAME = re.compile(r"^[^\W_][\w-]{1,79}$")
MENTION = re.compile(r"(?<![\w@])@([\w.\-]+)")
BROADCAST = {"channel", "here", "all", "canal", "tous"}
NAMED = ("public", "private", "announce", "unit")
CONVERSATIONS = ("direct", "group")


def setting(key: str, entity_id: int):
    return get_setting(M, key, entity=entity_id)


def actor_of(obj):
    return obj.updated_by or obj.created_by


def membership(channel: Channel, user) -> ChannelMember | None:
    if user is None:
        return None
    return ChannelMember.objects.filter(channel=channel, user=user, archived_at__isnull=True).first()


def is_admin(channel: Channel, user) -> bool:
    m = membership(channel, user)
    return bool(m and m.role == "admin") or has_perm(user, f"{M}.manage_channels", entity_id=channel.entity_id) \
        and channel.kind in ("public", "announce", "unit")


def can_read(channel: Channel, user) -> bool:
    """RG02: a public, announcement or unit channel is readable by the entity; the others by their members only
    (no exception for administrators)."""
    if channel.kind in ("public", "announce"):
        return True
    return membership(channel, user) is not None


def need_read(channel: Channel, user) -> None:
    if not can_read(channel, user):
        raise PermissionDenied(f"{M}.read_channel")


def readable_channels(user, entity_ids):
    mine = ChannelMember.objects.filter(user=user, archived_at__isnull=True).values("channel_id")
    return Channel.objects.filter(entity_id__in=entity_ids).filter(
        Q(kind__in=["public", "announce"]) | Q(pk__in=mine)).values("pk")


def need_active(channel: Channel) -> None:
    require(channel.status == "active", "RG11", _("This channel is archived (read only)."))


# ── SD01 Channels ─────────────────────────────────────────────────────────────────────────────
def validate_channel(c: Channel) -> None:
    if c.kind in NAMED:
        c.name = (c.name or "").strip().lower().replace(" ", "-")
        require(bool(NAME.match(c.name)), "RG01",
                _("A channel name has 2 to 80 letters, digits, - or _, without spaces or punctuation."), "name")


def channel_rules(c: Channel, created: bool) -> None:
    actor = actor_of(c)
    if created:
        require(c.kind not in ("unit",), "RG07", _("Unit channels follow the organisation chart."), "kind")
        require(c.kind not in CONVERSATIONS, "RG08", _("Start a discussion with « open discussion »."), "kind")
        if c.kind == "announce" and not has_perm(actor, f"{M}.manage_channels", entity_id=c.entity_id):
            raise PermissionDenied(f"{M}.manage_channels")
    else:
        need_active(Channel.objects.get(pk=c.pk))
        old = Channel.objects.get(pk=c.pk)
        require(old.kind == c.kind, "RG01", _("The kind of a channel does not change."), "kind")
        if not is_admin(c, actor):
            raise PermissionDenied(f"{M}.channel_admin")


def on_channel_created(c: Channel) -> None:
    creator = c.created_by
    if creator and c.kind in ("public", "private", "announce"):
        ChannelMember.objects.get_or_create(entity_id=c.entity_id, channel=c, user=creator,
                                            defaults={"role": "admin"})
    if c.kind in ("public", "private", "announce"):
        emit(P + "channel.created", {"id": c.pk, "entity_id": c.entity_id, "actor_id": getattr(creator, "pk", None),
                                     "kind": c.kind, "name": c.name})


def guard_channel_admin(c: Channel, actor, data) -> None:
    require(c.kind not in CONVERSATIONS + ("unit",), "RG11", _("This conversation is not archived by hand."))
    if not is_admin(c, actor):
        raise PermissionDenied(f"{M}.channel_admin")


def join(c: Channel, actor, data=None) -> ChannelMember:
    """RG12: anyone joins a public or announcement channel; a private one is joined on invitation."""
    need_active(c)
    require(c.kind in ("public", "announce"), "RG12", _("This channel is joined on invitation only."))
    m, _created = ChannelMember.objects.get_or_create(entity_id=c.entity_id, channel=c, user=actor)
    if m.archived_at:
        m.archived_at = None
        m.save(update_fields=["archived_at"])
    return m


def leave(c: Channel, actor, data=None) -> dict:
    m = membership(c, actor)
    require(m is not None, "RG12", _("You are not in this channel."))
    require(c.kind != "direct", "RG12", _("A direct conversation cannot be left; mute it."))
    require(not m.from_unit, "RG07", _("You belong to this unit channel while you work in the unit."))
    if m.role == "admin":
        require(ChannelMember.objects.filter(channel=c, role="admin", archived_at__isnull=True).exclude(pk=m.pk)
                .exists() or c.kind == "group", "RG12", _("Name another administrator before leaving."))
    m.delete()
    return {"left": True}


def member_rules(m: ChannelMember, created: bool) -> None:
    """RG12: channel administrators add people to public, private and announcement channels; a group discussion
    is extended by any of its members (up to P02); a direct conversation never changes."""
    c, actor = m.channel, actor_of(m)
    need_active(c)
    require(c.kind not in ("direct", "unit"), "RG08", _("The members of this conversation are fixed."))
    if c.kind == "group":
        require(membership(c, actor) is not None, "RG02", _("Only its members extend a discussion."))
        if created:
            limit = setting("group_max", c.entity_id)
            require(c.members.filter(archived_at__isnull=True).count() < limit, "RG08",
                    _("A group discussion has at most %(n)s people.") % {"n": limit})
        m.role = "member"
        return
    if created and actor == m.user and c.kind in ("public", "announce"):
        m.role = "member"
        return
    if not is_admin(c, actor):
        raise PermissionDenied(f"{M}.channel_admin")
    if created:
        from omni.core.permissions import accessible_entities
        require(accessible_entities(m.user).filter(pk=c.entity_id).exists(), "RG02",
                _("This person does not work in this entity."), "user_id")


def set_muted(c: Channel, actor, data: dict) -> ChannelMember:
    m = membership(c, actor)
    require(m is not None, "RG12", _("You are not in this channel."))
    m.muted = bool((data or {}).get("muted", not m.muted))
    m.save(update_fields=["muted"])
    return m


# ── SD02 Discussions (RG08) ───────────────────────────────────────────────────────────────────
def open_discussion(*, actor, entity_id: int, user_ids: list[int], name: str = "") -> Channel:
    from omni.core.permissions import accessible_entities
    User = get_user_model()
    ids = sorted({int(u) for u in user_ids if int(u) != actor.pk})
    require(bool(ids), "RG08", _("Choose at least one person."), "user_ids")
    people = list(User.objects.filter(pk__in=ids, is_active=True))
    require(len(people) == len(ids), "RG08", _("Unknown person."), "user_ids")
    for u in people:
        require(accessible_entities(u).filter(pk=entity_id).exists(), "RG02",
                _("%(u)s does not work in this entity.") % {"u": u}, "user_ids")
    if len(ids) == 1:
        key = "-".join(str(x) for x in sorted([actor.pk, ids[0]]))
        found = Channel.objects.filter(entity_id=entity_id, direct_key=key).first()
        if found:
            return found
        c = Channel.objects.create(entity_id=entity_id, kind="direct", direct_key=key, created_by=actor,
                                   updated_by=actor)
    else:
        limit = setting("group_max", entity_id)
        require(len(ids) + 1 <= limit, "RG08", _("A group discussion has at most %(n)s people.") % {"n": limit},
                "user_ids")
        c = Channel.objects.create(entity_id=entity_id, kind="group", name=(name or "")[:80], created_by=actor,
                                   updated_by=actor)
    for uid in [actor.pk, *ids]:
        ChannelMember.objects.get_or_create(entity_id=entity_id, channel=c, user_id=uid)
    return c


# ── SD01 Unit channels (RG07) ─────────────────────────────────────────────────────────────────
def unit_members(unit) -> set[int]:
    from omni.core.models import Assignment
    today = timezone.localdate()
    return set(Assignment.objects.filter(position__unit=unit, starts_on__lte=today).filter(
        Q(ends_on__isnull=True) | Q(ends_on__gte=today)).values_list("user_id", flat=True))


def sync_unit_channels(entity_id: int) -> dict:
    """RG07: one channel per active unit; its members are the people assigned to the unit today."""
    from omni.core.models import Unit
    if not setting("unit_channels", entity_id):
        return {"channels": 0, "added": 0, "removed": 0}
    made = added = removed = 0
    for unit in Unit.objects.filter(entity_id=entity_id):
        c = Channel.objects.filter(entity_id=entity_id, kind="unit", unit=unit).first()
        if not unit.is_active:
            if c and c.status == "active":
                c.status, c.status_reason = "archived", _("Unit archived")
                c.save(update_fields=["status", "status_reason"])
            continue
        if c is None:
            base = re.sub(r"[^a-z0-9_-]+", "-", (unit.code or unit.name).lower()).strip("-")[:70] or f"unite-{unit.pk}"
            name = base if not Channel.objects.filter(entity_id=entity_id, name=base).exists() else f"{base}-{unit.pk}"
            c = Channel.objects.create(entity_id=entity_id, kind="unit", unit=unit, name=name,
                                       topic=_("Channel of the unit « %(u)s »") % {"u": unit.name})
            made += 1
        want = unit_members(unit)
        have = dict(ChannelMember.objects.filter(channel=c, from_unit=True).values_list("user_id", "pk"))
        for uid in want - set(have):
            m, created = ChannelMember.objects.get_or_create(entity_id=entity_id, channel=c, user_id=uid,
                                                             defaults={"from_unit": True})
            if not created and not m.from_unit:
                m.from_unit = True
                m.save(update_fields=["from_unit"])
            added += 1
        gone = set(have) - want
        removed += ChannelMember.objects.filter(channel=c, user_id__in=gone, from_unit=True).delete()[0]
    return {"channels": made, "added": added, "removed": removed}


# ── SD03 Messages ─────────────────────────────────────────────────────────────────────────────
def _mentions(c: Channel, body: str) -> tuple[list[int], bool]:
    """@username, @<unit code> (the members of the unit who are in the channel), @channel / @here."""
    from omni.core.models import Unit
    tokens = {t.lower().rstrip(".") for t in MENTION.findall(body or "")}
    everyone = bool(tokens & BROADCAST)
    tokens -= BROADCAST
    members = set(c.members.filter(archived_at__isnull=True).values_list("user_id", flat=True))
    User = get_user_model()
    ids = set(User.objects.filter(username__in=tokens, pk__in=members).values_list("pk", flat=True))
    if tokens:
        for unit in Unit.objects.filter(entity_id=c.entity_id, is_active=True).exclude(code=""):
            if unit.code.lower() in tokens:
                ids |= unit_members(unit) & members
    return sorted(ids), everyone


def message_rules(msg: Message, created: bool) -> None:
    c, actor = msg.channel, actor_of(msg)
    need_active(c)
    if created:
        m = membership(c, actor)
        require(m is not None, "RG03", _("Join the channel to write in it."))
        if c.kind == "announce" and msg.parent_id is None:
            require(m.role == "admin", "RG03", _("Only the administrators of an announcement channel post."))
        require(bool((msg.body or "").strip()) or bool(getattr(msg, "_has_file", False)), "RG03",
                _("Write a message."), "body")
        limit = setting("max_length", c.entity_id)
        require(len(msg.body or "") <= limit, "RG03", _("At most %(n)s characters.") % {"n": limit}, "body")
        if msg.parent_id:
            require(msg.parent.channel_id == c.pk and msg.parent.parent_id is None, "RG03",
                    _("Answer a message of the same channel."), "parent_id")
        msg.author = actor
        msg.mentions, msg.mention_all = _mentions(c, msg.body)
        if msg.mention_all:
            big = c.members.filter(archived_at__isnull=True).count() > setting("broadcast_min", c.entity_id)
            require(not big or m.role == "admin", "RG06",
                    _("@channel is kept for the administrators in a large channel."), "body")
        return
    old = Message.objects.get(pk=msg.pk)
    _need_author_in_time(old, actor)
    if old.body != msg.body:
        msg.edited_at = timezone.now()
        msg.mentions, msg.mention_all = _mentions(c, msg.body)


def _need_author_in_time(old: Message, actor) -> None:
    """RG04: only the author changes a message, within P04 minutes."""
    require(old.author_id == actor.pk, "RG04", _("Only the author changes a message."))
    require(old.deleted_at is None and old.hidden_at is None, "RG04", _("This message was removed."))
    minutes = setting("edit_minutes", old.entity_id)
    require(minutes == 0 or old.created_at >= timezone.now() - dt.timedelta(minutes=minutes), "RG04",
            _("A message is changed during %(n)s minutes.") % {"n": minutes})


def on_message_saved(msg: Message, created: bool) -> None:
    if not created:
        return
    c = msg.channel
    Channel.objects.filter(pk=c.pk).update(last_message_at=msg.created_at, message_count=F("message_count") + 1)
    if msg.parent_id:
        Message.objects.filter(pk=msg.parent_id).update(reply_count=F("reply_count") + 1)
    others = ChannelMember.objects.filter(channel=c, archived_at__isnull=True).exclude(user_id=msg.author_id)
    others.update(unread=F("unread") + 1)
    if msg.mention_all:
        others.update(mentions_unread=F("mentions_unread") + 1)
    elif msg.mentions:
        others.filter(user_id__in=msg.mentions).update(mentions_unread=F("mentions_unread") + 1)
    ChannelMember.objects.filter(channel=c, user_id=msg.author_id).update(last_read_at=msg.created_at, unread=0,
                                                                          mentions_unread=0)
    notify = set(msg.mentions)
    if c.kind in CONVERSATIONS:
        notify |= set(others.filter(muted=False).values_list("user_id", flat=True))
    elif msg.mention_all:
        notify |= set(others.filter(muted=False).values_list("user_id", flat=True))
    busy = set(Presence.objects.filter(entity_id=c.entity_id, state="busy", user_id__in=notify).filter(
        Q(until__isnull=True) | Q(until__gt=timezone.now())).values_list("user_id", flat=True))
    emit(P + "message.posted", {"id": msg.pk, "entity_id": c.entity_id, "actor_id": msg.author_id,
                                "channel_id": c.pk, "channel_kind": c.kind, "channel_name": c.name,
                                "recipient_ids": sorted(notify - busy - {msg.author_id}),
                                "mentions": msg.mentions})


def delete_message(msg: Message, actor, data=None) -> Message:
    """RG04: the author removes a message within P04 minutes; a « message deleted » mark stays in the thread."""
    _need_author_in_time(msg, actor)
    msg.body, msg.deleted_at, msg.mentions = "", timezone.now(), []
    msg.save(update_fields=["body", "deleted_at", "mentions"])
    for a in msg.attachments.all():
        a.file.delete(save=False)
        a.delete()
    return msg


def hide(msg: Message, actor, data: dict) -> Message:
    """RG05: a moderator hides a message with a reason; the log keeps who, when, why and an excerpt."""
    if not has_perm(actor, f"{M}.moderate", entity_id=msg.entity_id):
        raise PermissionDenied(f"{M}.moderate")
    reason = str((data or {}).get("reason", "")).strip()
    require(bool(reason), "RG05", _("Give the reason."), "reason")
    require(msg.hidden_at is None, "RG05", _("This message is already hidden."))
    ModerationLog.objects.create(entity_id=msg.entity_id, message=msg, channel=msg.channel, action="hide",
                                 reason=reason[:300], excerpt=(msg.body or "")[:200], created_by=actor)
    msg.hidden_at, msg.hidden_by, msg.hidden_reason = timezone.now(), actor, reason[:300]
    msg.save(update_fields=["hidden_at", "hidden_by", "hidden_reason"])
    return msg


def unhide(msg: Message, actor, data=None) -> Message:
    if not has_perm(actor, f"{M}.moderate", entity_id=msg.entity_id):
        raise PermissionDenied(f"{M}.moderate")
    ModerationLog.objects.create(entity_id=msg.entity_id, message=msg, channel=msg.channel, action="unhide",
                                 reason=str((data or {}).get("reason", ""))[:300], created_by=actor)
    msg.hidden_at, msg.hidden_by, msg.hidden_reason = None, None, ""
    msg.save(update_fields=["hidden_at", "hidden_by", "hidden_reason"])
    return msg


def pin(msg: Message, actor, data=None) -> Message:
    c = msg.channel
    need_read(c, actor)
    if c.kind not in CONVERSATIONS and not is_admin(c, actor):
        raise PermissionDenied(f"{M}.channel_admin")
    msg.is_pinned = not msg.is_pinned
    msg.save(update_fields=["is_pinned"])
    return msg


def react(msg: Message, actor, data: dict) -> dict:
    """A reaction toggles; only readers of the channel react."""
    need_read(msg.channel, actor)
    emoji = str((data or {}).get("emoji", "")).strip()[:16]
    require(bool(emoji) and " " not in emoji, "RG03", _("Choose an emoji."), "emoji")
    r = Reaction.objects.filter(message=msg, user=actor, emoji=emoji).first()
    if r:
        r.delete()
    else:
        Reaction.objects.create(entity_id=msg.entity_id, message=msg, user=actor, emoji=emoji, created_by=actor)
    return summary_reactions(msg)


def summary_reactions(msg: Message) -> dict:
    out: dict[str, int] = {}
    for e in Reaction.objects.filter(message=msg).values_list("emoji", flat=True):
        out[e] = out.get(e, 0) + 1
    return out


def save_message(msg: Message, actor, data=None) -> dict:
    need_read(msg.channel, actor)
    s = SavedMessage.objects.filter(message=msg, user=actor).first()
    if s:
        s.delete()
        return {"saved": False}
    SavedMessage.objects.create(entity_id=msg.entity_id, message=msg, user=actor, created_by=actor,
                                note=str((data or {}).get("note", ""))[:200])
    return {"saved": True}


def saved_rules(s: SavedMessage, created: bool) -> None:
    if created:
        s.user = actor_of(s)
    need_read(s.message.channel, s.user)


# ── SD04 Files (RG09) ─────────────────────────────────────────────────────────────────────────
def attachment_rules(a: Attachment, created: bool) -> None:
    msg, actor = a.message, actor_of(a)
    require(created, "RG04", _("A file is not replaced; send a new one."))
    require(msg.author_id == actor.pk and msg.deleted_at is None, "RG04", _("Attach files to your own message."))
    need_active(msg.channel)
    data = a.file.read()
    a.file.seek(0)
    max_mb = setting("max_file_mb", msg.entity_id)
    require(len(data) <= max_mb * 1024 * 1024, "RG09", _("File too large (max %(n)s MB).") % {"n": max_mb}, "file")
    a.size, a.sha256 = len(data), hashlib.sha256(data).hexdigest()
    a.filename = a.file.name.rsplit("/", 1)[-1][:255]
    a.content_type = getattr(a.file, "content_type", "") or "application/octet-stream"


# ── SD05 Read marks and presence ──────────────────────────────────────────────────────────────
def mark_read(c: Channel, actor, data=None) -> ChannelMember:
    m = membership(c, actor)
    require(m is not None, "RG12", _("You are not in this channel."))
    m.last_read_at, m.unread, m.mentions_unread = timezone.now(), 0, 0
    m.save(update_fields=["last_read_at", "unread", "mentions_unread"])
    return m


def set_presence(*, actor, entity_id: int, state: str, message: str = "", until=None) -> Presence:
    require(state in Presence.State.values, "RG03", _("Unknown status."), "state")
    p, _created = Presence.objects.get_or_create(entity_id=entity_id, user=actor,
                                                 defaults={"created_by": actor})
    p.state, p.message, p.until, p.last_seen_at, p.updated_by = state, message[:120], until, timezone.now(), actor
    p.save()
    return p


def presence_rules(p: Presence, created: bool) -> None:
    actor = actor_of(p)
    if created:
        p.user = actor
    require(p.user_id == actor.pk, "RG02", _("Everyone sets their own status."))


def seen(user, entity_id: int) -> None:
    updated = Presence.objects.filter(entity_id=entity_id, user=user).update(last_seen_at=timezone.now())
    if not updated:
        Presence.objects.create(entity_id=entity_id, user=user, last_seen_at=timezone.now(), created_by=user)


def visible_state(p: Presence) -> str:
    if p.until and p.until < timezone.now() and p.state != "available":
        return "available"
    if p.last_seen_at is None or p.last_seen_at < timezone.now() - dt.timedelta(minutes=5):
        return "offline" if p.state == "available" else p.state
    return p.state


# ── Feed for the chat screen (polling) ────────────────────────────────────────────────────────
def serialize_message(m: Message, user) -> dict:
    removed = m.deleted_at is not None or m.hidden_at is not None
    return {"id": m.id, "channel_id": m.channel_id, "parent_id": m.parent_id, "author_id": m.author_id,
            "author": (m.author.get_full_name() or m.author.username) if m.author else "",
            "body": "" if removed else m.body,
            "state": "deleted" if m.deleted_at else "hidden" if m.hidden_at else "edited" if m.edited_at else "",
            "created_at": m.created_at.isoformat(), "reply_count": m.reply_count, "is_pinned": m.is_pinned,
            "mentions_me": user.pk in (m.mentions or []) or m.mention_all,
            "reactions": summary_reactions(m),
            "files": [] if removed else [{"id": a.id, "name": a.filename, "size": a.size}
                                         for a in m.attachments.all()]}


def channels_of(user, entity_id: int) -> list[dict]:
    rows = []
    mine = {m.channel_id: m for m in ChannelMember.objects.filter(user=user, channel__entity_id=entity_id,
                                                                    archived_at__isnull=True)}
    User = get_user_model()
    for c in Channel.objects.filter(pk__in=mine.keys(), status="active").order_by("-last_message_at"):
        m = mine[c.pk]
        label = c.name
        if c.kind in CONVERSATIONS and not label:
            others = User.objects.filter(pk__in=c.members.exclude(user=user).values("user_id"))
            label = ", ".join(u.get_full_name() or u.username for u in others[:4])
        rows.append({"id": c.pk, "kind": c.kind, "name": label, "topic": c.topic, "unread": m.unread,
                     "mentions": m.mentions_unread, "muted": m.muted, "role": m.role,
                     "last_message_at": c.last_message_at.isoformat() if c.last_message_at else None})
    return rows


def feed(user, entity_id: int, channel_id: int | None = None, since: int = 0, before: int | None = None,
         parent_id: int | None = None, limit: int = 50) -> dict:
    """New messages of a channel (or a thread) after `since`, or the page before `before`; plus the channel list."""
    seen(user, entity_id)
    out = {"me": user.pk, "channels": channels_of(user, entity_id), "messages": []}
    if channel_id:
        c = Channel.objects.filter(pk=channel_id, entity_id=entity_id).first()
        require(c is not None, "RG02", _("Unknown channel."))
        need_read(c, user)
        qs = Message.objects.filter(channel=c).select_related("author").prefetch_related("attachments")
        qs = qs.filter(parent_id=parent_id) if parent_id else qs.filter(parent__isnull=True)
        if before:
            rows = list(qs.filter(pk__lt=before).order_by("-id")[:limit])[::-1]
        elif since:
            rows = list(qs.filter(pk__gt=since).order_by("id")[:limit])
        else:
            rows = list(qs.order_by("-id")[:limit])[::-1]
        out["messages"] = [serialize_message(m, user) for m in rows]
        out["channel"] = {"id": c.pk, "kind": c.kind, "name": c.name, "topic": c.topic, "status": c.status,
                          "can_post": c.status == "active" and membership(c, user) is not None and (
                              c.kind != "announce" or is_admin(c, user) or bool(parent_id)),
                          "is_member": membership(c, user) is not None}
    return out


@transaction.atomic
def post(*, user, channel: Channel, body: str, parent_id: int | None = None) -> Message:
    msg = Message(entity_id=channel.entity_id, channel=channel, body=body or "", parent_id=parent_id,
                  created_by=user, updated_by=user)
    message_rules(msg, True)
    msg.full_clean()
    msg.save()
    return msg


# ── Governance (RG10) ─────────────────────────────────────────────────────────────────────────
def export_channel(c: Channel, actor, data=None) -> dict:
    """SD07: the full thread of a channel for a procedure (moderators only); hidden messages included."""
    if not has_perm(actor, f"{M}.moderate", entity_id=c.entity_id):
        raise PermissionDenied(f"{M}.moderate")
    ModerationLog.objects.create(entity_id=c.entity_id, channel=c, action="export", created_by=actor,
                                 reason=str((data or {}).get("reason", ""))[:300])
    rows = [{"id": m.id, "at": m.created_at.isoformat(), "author": str(m.author or ""), "body": m.body,
             "parent_id": m.parent_id, "hidden": bool(m.hidden_at), "deleted": bool(m.deleted_at)}
            for m in Message.objects.filter(channel=c).select_related("author").order_by("id")]
    return {"channel": c.name or c.pk, "messages": rows}


def daily(entity_id: int) -> dict:
    """RG10: messages older than P07 days are purged (0 = kept); unit channels follow the organisation chart."""
    purged = 0
    days = setting("retention_days", entity_id)
    if days:
        old = Message.objects.filter(entity_id=entity_id, created_at__lt=timezone.now() - dt.timedelta(days=days),
                                     is_pinned=False)
        for a in Attachment.objects.filter(message__in=old):
            a.file.delete(save=False)
        purged = old.delete()[1].get("omni_chat.Message", 0)
    return {"purged": purged, **sync_unit_channels(entity_id)}
