"""Business rules of module 137 Workplaces (docs/02-fonctionnalites.md, RG01–RG18).

Rights inside a space come from the member's role (owner > admin > editor > contributor > reader), its groups,
and its fine flags (RG05); the module permissions of the position still apply on top (view, add, change).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import secrets

from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import PermissionDenied, has_perm
from omni.core.settings import get_setting
from omni.vertical import emit, payload, require

from .models import (
    RANK,
    Activity,
    Conversation,
    Document,
    Folder,
    Group,
    GroupMember,
    Invitation,
    Member,
    MembershipRequest,
    Message,
    NodePermission,
    Participant,
    Post,
    ShareLink,
    Topic,
    TopicPost,
    Workplace,
)

M = "workplaces"
P = "workplaces."


def setting(key: str, entity_id: int):
    return get_setting(M, key, entity=entity_id)


def log(wp: Workplace, user, kind: str, obj=None, description: str = "") -> None:
    """RG14: every action of the services writes the activity feed."""
    Activity.objects.create(entity_id=wp.entity_id, workplace=wp,
                            user=user if getattr(user, "is_authenticated", False) else None, kind=kind,
                            subject_type=obj._meta.model_name if obj is not None else "",
                            subject_id=str(obj.pk) if obj is not None and obj.pk else "",
                            description=str(description)[:300])
    if getattr(user, "is_authenticated", False):
        Member.objects.filter(workplace=wp, user=user).update(last_activity_at=timezone.now())


# ── RG05 Roles ─────────────────────────────────────────────────────────────────────────────────
def member_of(wp: Workplace, user) -> Member | None:
    if not getattr(user, "is_authenticated", False):
        return None
    return Member.objects.filter(workplace=wp, user=user, is_active=True).first()


def rank(wp: Workplace, user) -> int:
    """Highest role of the user in the space: own role or a group's role; 0 = not a member."""
    m = member_of(wp, user)
    if m is None:
        return 0
    groups = Group.objects.filter(links__member=m).values_list("role", flat=True)
    return max([RANK[m.role], *[RANK[g] for g in groups]])


def flag(wp: Workplace, user, name: str, default_rank: int) -> bool:
    m = member_of(wp, user)
    if m is None:
        return False
    value = getattr(m, name, None)
    return value if value is not None else rank(wp, user) >= default_rank


def need(wp: Workplace, user, min_role: str, what: str = "") -> None:
    if getattr(user, "is_superuser", False):
        return
    if rank(wp, user) < RANK[min_role]:
        raise PermissionDenied(f"{M}.role_{min_role}")


def need_active(wp: Workplace) -> None:
    """RG06: a suspended, archived or closed space is read only."""
    require(wp.status == "active", "RG06", _("This space is read only (%(s)s).") % {"s": wp.get_status_display()})


def actor_of(obj):
    return obj.updated_by or obj.created_by


def visible_workplaces(user, entity_ids):
    """Spaces a user sees: those they belong to, and the entity's open spaces; everything with `view_all`."""
    qs = Workplace.objects.filter(entity_id__in=entity_ids)
    full = [e for e in entity_ids if has_perm(user, f"{M}.view_all", entity_id=e)]
    return qs.filter(Q(entity_id__in=full) | Q(members__user=user, members__is_active=True) |
                     Q(visibility="entity")).distinct()


def member_workplaces(user, entity_ids):
    full = [e for e in entity_ids if has_perm(user, f"{M}.view_all", entity_id=e)]
    return Workplace.objects.filter(Q(entity_id__in=full) | Q(members__user=user, members__is_active=True)).values(
        "pk")


def visible_nodes(qs, user, model):
    """RG10: a restricted folder or document is seen by its grantees and the space's administrators."""
    if getattr(user, "is_superuser", False):
        return qs
    mine = Member.objects.filter(user=user, is_active=True)
    admin_of = mine.filter(role__in=["owner", "admin"]).values("workplace_id")
    groups = GroupMember.objects.filter(member__in=mine).values("group_id")
    key = "folder" if model is Folder else "document"
    granted = NodePermission.objects.filter(Q(member__in=mine) | Q(group_id__in=groups)).values(f"{key}_id")
    return qs.filter(Q(restricted=False) | Q(workplace_id__in=admin_of) | Q(pk__in=granted))


# ── SD02 Spaces ────────────────────────────────────────────────────────────────────────────────
def validate_workplace(wp: Workplace) -> None:
    require(not wp.end_date or not wp.start_date or wp.end_date >= wp.start_date, "RG01",
            _("The planned end follows the start."), "end_date")
    require(re.fullmatch(r"#[0-9a-fA-F]{6}", wp.color or "") is not None, "RG01",
            _("Colour in #RRGGBB form."), "color")
    if wp.pk:
        require(wp.status not in ("archived", "closed"), "RG06", _("An archived space can no longer change."))


def workplace_rules(wp: Workplace, created: bool) -> None:
    actor = actor_of(wp)
    if created:
        wp.owner = actor
        if wp.template_id:
            t = wp.template
            wp.max_members = wp.max_members or t.max_members
            wp.max_storage_mb = wp.max_storage_mb or t.max_storage_mb
            wp.default_role = t.default_role
            wp.category_id = wp.category_id or t.category_id
    else:
        need(wp, actor, "admin")


def on_created(wp: Workplace) -> None:
    """RG02 + RG15: the creator becomes the owner; the template's folders are created."""
    owner = wp.owner or wp.created_by
    if owner and not Member.objects.filter(workplace=wp, user=owner).exists():
        Member.objects.create(entity_id=wp.entity_id, workplace=wp, user=owner, role="owner")
    if wp.template_id:
        for path in wp.template.folders or []:
            parent = None
            for name in str(path).split("/"):
                parent, _created = Folder.objects.get_or_create(entity_id=wp.entity_id, workplace=wp,
                                                                parent=parent, name=name.strip()[:190])
        type(wp.template).objects.filter(pk=wp.template_id).update(usage_count=F("usage_count") + 1)
    Conversation.objects.get_or_create(entity_id=wp.entity_id, workplace=wp, kind="channel",
                                       defaults={"name": "Général"})
    log(wp, owner, "created", wp, wp.name)


def guard_manage(wp: Workplace, actor, data) -> None:
    need(wp, actor, "admin")


def guard_close(wp: Workplace, actor, data) -> None:
    need(wp, actor, "owner")


def transfer_ownership(wp: Workplace, actor, data: dict) -> Workplace:
    """F04: the owner hands the space to another member, who becomes owner; the former owner stays admin."""
    need(wp, actor, "owner")
    new = Member.objects.filter(workplace=wp, user_id=data.get("user_id"), is_active=True).first()
    require(new is not None, "RG02", _("Choose an active member of the space."), "user_id")
    with transaction.atomic():
        Member.objects.filter(workplace=wp, role="owner").update(role="admin")
        new.role = "owner"
        new.save(update_fields=["role"])
        wp.owner = new.user
        wp.save(update_fields=["owner"])
    log(wp, actor, "ownership", new, str(new.user))
    return wp


def quota_members(wp: Workplace) -> int:
    return wp.max_members or setting("max_members", wp.entity_id)


def quota_bytes(wp: Workplace) -> int:
    return (wp.max_storage_mb or setting("max_storage_mb", wp.entity_id)) * 1024 * 1024


# ── Members, groups ───────────────────────────────────────────────────────────────────────────
def member_rules(m: Member, created: bool) -> None:
    """RG02 one owner never removed; RG03 members quota; RG05 only administrators manage members."""
    wp, actor = m.workplace, actor_of(m)
    need_active(wp)
    need(wp, actor, "admin")
    if created:
        require(Member.objects.filter(workplace=wp, is_active=True).count() < quota_members(wp), "RG03",
                _("The space is full (%(n)s members).") % {"n": quota_members(wp)})
        require(m.role != "owner", "RG02", _("Hand the space over with « transfer ownership »."), "role")
    else:
        old = Member.objects.get(pk=m.pk)
        if old.role == "owner":
            require(m.role == "owner" and m.is_active, "RG02",
                    _("The owner stays until the space is handed over."), "role")
        else:
            require(m.role != "owner", "RG02", _("Hand the space over with « transfer ownership »."), "role")
        if RANK[m.role] >= RANK["admin"] or RANK[old.role] >= RANK["admin"]:
            need(wp, actor, "owner")


def validate_group_member(gm: GroupMember) -> None:
    require(gm.group.workplace_id == gm.member.workplace_id, "RG05", _("The member belongs to another space."),
            "member_id")


def group_rules(obj, created: bool) -> None:
    wp = obj.workplace if hasattr(obj, "workplace") else obj.group.workplace
    need_active(wp)
    need(wp, actor_of(obj), "admin")


# ── Invitations and requests ──────────────────────────────────────────────────────────────────
def invitation_rules(inv: Invitation, created: bool) -> None:
    """RG07: invited by an administrator (or a member allowed to invite); not already a member; valid P04 days."""
    wp, actor = inv.workplace, actor_of(inv)
    need_active(wp)
    if not flag(wp, actor, "can_invite", RANK["admin"]):
        raise PermissionDenied(f"{M}.invite")
    require(bool(inv.user_id or inv.email), "RG07", _("Choose a person or give an e-mail."), "user_id")
    if inv.user_id:
        require(not Member.objects.filter(workplace=wp, user_id=inv.user_id, is_active=True).exists(), "RG07",
                _("This person is already a member."), "user_id")
    require(RANK[inv.role] < RANK["owner"], "RG02", _("An invitation never makes an owner."), "role")
    if created:
        inv.expires_at = timezone.now() + dt.timedelta(days=setting("invitation_days", inv.entity_id))


def issue_invitation_token(inv: Invitation) -> str:
    raw = secrets.token_urlsafe(24)
    Invitation.objects.filter(pk=inv.pk).update(token_hash=hashlib.sha256(raw.encode()).hexdigest())
    return raw


def guard_answer(inv: Invitation, actor, data) -> None:
    require(inv.expires_at is None or inv.expires_at > timezone.now(), "RG07", _("This invitation has expired."))
    require(inv.user_id == actor.pk or (inv.email and inv.email.lower() == (actor.email or "").lower()), "RG07",
            _("This invitation is addressed to someone else."))


def effect_accept(inv: Invitation, actor, data) -> None:
    wp = inv.workplace
    need_active(wp)
    require(Member.objects.filter(workplace=wp, is_active=True).count() < quota_members(wp), "RG03",
            _("The space is full (%(n)s members).") % {"n": quota_members(wp)})
    m, _new = Member.objects.update_or_create(workplace=wp, user=actor, defaults={
        "entity_id": wp.entity_id, "role": inv.role, "is_active": True})
    inv.user = actor
    inv.answered_at = timezone.now()
    inv.save(update_fields=["user", "answered_at"])
    log(wp, actor, "joined", m, str(actor))
    emit(P + "member.joined", payload(wp, actor, user_id=actor.pk, role=inv.role))


def guard_cancel_invitation(inv: Invitation, actor, data) -> None:
    need(inv.workplace, actor, "admin")


def request_rules(r: MembershipRequest, created: bool) -> None:
    """RG08: an open space receives requests from non-members, one pending at a time."""
    wp, actor = r.workplace, actor_of(r)
    if created:
        r.user = actor
        need_active(wp)
        require(wp.visibility == "entity", "RG08", _("This space is joined on invitation only."))
        require(not Member.objects.filter(workplace=wp, user=actor, is_active=True).exists(), "RG08",
                _("You are already a member."))
        require(not MembershipRequest.objects.filter(workplace=wp, user=actor, status="pending").exists(), "RG08",
                _("A request is already waiting."))


def guard_review(r: MembershipRequest, actor, data) -> None:
    need(r.workplace, actor, "admin")


def effect_approve_request(r: MembershipRequest, actor, data) -> None:
    wp = r.workplace
    require(Member.objects.filter(workplace=wp, is_active=True).count() < quota_members(wp), "RG03",
            _("The space is full (%(n)s members).") % {"n": quota_members(wp)})
    m, _new = Member.objects.update_or_create(workplace=wp, user=r.user, defaults={
        "entity_id": wp.entity_id, "role": wp.default_role, "is_active": True})
    log(wp, actor, "member_added", m, str(r.user))
    emit(P + "member.joined", payload(wp, actor, user_id=r.user_id, role=m.role))


# ── SD03 Folders and documents ───────────────────────────────────────────────────────────────
def folder_rules(f: Folder, created: bool) -> None:
    wp, actor = f.workplace, actor_of(f)
    need_active(wp)
    need(wp, actor, "contributor" if created else "editor")
    require(f.parent is None or f.parent.workplace_id == f.workplace_id, "RG10",
            _("The parent folder belongs to another space."), "parent_id")
    p, depth = f.parent, 0
    while p is not None:
        require(p.pk != f.pk, "RG10", _("A folder cannot be inside itself."), "parent_id")
        p, depth = p.parent, depth + 1
        require(depth < 20, "RG10", _("Too many folder levels."), "parent_id")
    if created:
        log(wp, actor, "folder_created", None, f.name)


def document_rules(d: Document, created: bool) -> None:
    """RG04 storage quota; RG11 a new file of the same name is a new version, refused while someone else edits."""
    wp, actor = d.workplace, actor_of(d)
    need_active(wp)
    require(d.folder is None or d.folder.workplace_id == d.workplace_id, "RG10",
            _("The folder belongs to another space."), "folder_id")
    if not created:
        old = Document.objects.get(pk=d.pk)
        if old.created_by_id != actor.pk:
            need(wp, actor, "editor")
        require(not old.locked_by_id or old.locked_by_id == actor.pk, "RG11",
                _("%(u)s is editing this document.") % {"u": old.locked_by})
        return
    need(wp, actor, "contributor")
    max_mb = setting("max_file_mb", d.entity_id)
    require(d.file.size <= max_mb * 1024 * 1024, "RG04", _("File too large (max %(n)s MB).") % {"n": max_mb}, "file")
    require(wp.storage_used + d.file.size <= quota_bytes(wp), "RG04",
            _("The space has no room left (%(n)s MB).") % {"n": quota_bytes(wp) // 1024 // 1024}, "file")
    h = hashlib.sha256()
    for chunk in d.file.chunks():
        h.update(chunk)
    d.sha256, d.size, d.mime_type = h.hexdigest(), d.file.size, getattr(d.file, "content_type", "") or ""
    prev = Document.objects.filter(workplace=wp, folder=d.folder, name=d.name, is_current=True).first()
    if prev:
        require(not prev.locked_by_id or prev.locked_by_id == actor.pk, "RG11",
                _("%(u)s is editing this document.") % {"u": prev.locked_by})
        prev.is_current, prev.locked_by, prev.locked_at = False, None, None
        prev.save(update_fields=["is_current", "locked_by", "locked_at"])
        d.previous, d.version, d.restricted = prev, prev.version + 1, prev.restricted


def on_document_saved(d: Document, created: bool) -> None:
    if created:
        Workplace.objects.filter(pk=d.workplace_id).update(storage_used=F("storage_used") + d.size)
        log(d.workplace, d.created_by, "document_added" if d.version == 1 else "document_version", d,
            f"{d.name} v{d.version}")
        emit(P + "document.added", payload(d.workplace, d.created_by, document_id=d.pk, version=d.version))


def checkout(d: Document, actor, data=None) -> Document:
    """RG11: lock a document while editing it (released at check-in or after P09 hours)."""
    need_active(d.workplace)
    need(d.workplace, actor, "contributor")
    require(d.is_current, "RG11", _("Only the current version is edited."))
    expired = d.locked_at and d.locked_at < timezone.now() - dt.timedelta(hours=setting("lock_hours", d.entity_id))
    require(not d.locked_by_id or d.locked_by_id == actor.pk or expired, "RG11",
            _("%(u)s is editing this document.") % {"u": d.locked_by})
    d.locked_by, d.locked_at = actor, timezone.now()
    d.save(update_fields=["locked_by", "locked_at"])
    log(d.workplace, actor, "checkout", d, d.name)
    return d


def checkin(d: Document, actor, data=None) -> Document:
    require(d.locked_by_id in (None, actor.pk) or rank(d.workplace, actor) >= RANK["admin"], "RG11",
            _("%(u)s is editing this document.") % {"u": d.locked_by})
    d.locked_by, d.locked_at = None, None
    d.save(update_fields=["locked_by", "locked_at"])
    log(d.workplace, actor, "checkin", d, d.name)
    return d


def trash(d: Document, actor, data=None) -> Document:
    """RG16: a document goes to the trash (archived), purged after P10 days; quota freed at purge."""
    wp = d.workplace
    need_active(wp)
    if d.created_by_id != actor.pk and not flag(wp, actor, "can_delete", RANK["editor"]):
        raise PermissionDenied(f"{M}.delete_document")
    d.archived_at = timezone.now()
    d.save(update_fields=["archived_at"])
    log(wp, actor, "document_trashed", d, d.name)
    return d


def restore(d: Document, actor, data=None) -> Document:
    need(d.workplace, actor, "editor")
    d.archived_at = None
    d.save(update_fields=["archived_at"])
    log(d.workplace, actor, "document_restored", d, d.name)
    return d


def grant_rules(g: NodePermission, created: bool) -> None:
    """RG10: rights on a node are set by administrators; the node becomes restricted."""
    wp = g.workplace
    need(wp, actor_of(g), "admin")
    require(bool(g.folder_id) != bool(g.document_id), "RG10", _("Choose a folder or a document."), "folder_id")
    require(bool(g.member_id) != bool(g.group_id), "RG10", _("Choose a member or a group."), "member_id")
    node = g.folder or g.document
    require(node.workplace_id == wp.pk and (g.member or g.group).workplace_id == wp.pk, "RG10",
            _("Everything belongs to the same space."))
    type(node).objects.filter(pk=node.pk).update(restricted=True)


def share(d: Document, actor, data: dict) -> dict:
    """RG09: a share link needs the space's permission, the module switch, a right to share; ≤ P06 days."""
    wp = d.workplace
    need_active(wp)
    require(setting("share_links_enabled", d.entity_id) and wp.allow_external_sharing, "RG09",
            _("Share links are not allowed in this space."))
    if not flag(wp, actor, "can_share", RANK["editor"]):
        raise PermissionDenied(f"{M}.share")
    max_days = setting("share_max_days", d.entity_id)
    days = int((data or {}).get("days") or max_days)
    require(1 <= days <= max_days, "RG09", _("A link lasts 1 to %(n)s days.") % {"n": max_days}, "days")
    raw = secrets.token_urlsafe(24)
    link = ShareLink.objects.create(entity_id=d.entity_id, workplace=wp, document=d,
                                    label=str((data or {}).get("label", ""))[:150],
                                    can_download=bool((data or {}).get("can_download", True)),
                                    token_hash=hashlib.sha256(raw.encode()).hexdigest(),
                                    expires_at=timezone.now() + dt.timedelta(days=days), created_by=actor)
    log(wp, actor, "shared", d, d.name)
    return {"token": raw, "link_id": link.pk, "expires_at": link.expires_at.isoformat()}


def revoke(link: ShareLink, actor, data=None) -> ShareLink:
    if link.created_by_id != actor.pk:
        need(link.workplace, actor, "admin")
    link.revoked_at = timezone.now()
    link.save(update_fields=["revoked_at"])
    log(link.workplace, actor, "share_revoked", link.document, link.label)
    return link


def open_link(raw: str) -> ShareLink:
    link = ShareLink.objects.filter(token_hash=hashlib.sha256(str(raw).encode()).hexdigest()).select_related(
        "document", "workplace").first()
    require(link is not None and link.revoked_at is None and link.expires_at > timezone.now()
            and link.document.archived_at is None and link.workplace.status in ("active", "suspended"), "RG09",
            _("This link is invalid, revoked or expired."))
    ShareLink.objects.filter(pk=link.pk).update(uses=F("uses") + 1)
    Document.objects.filter(pk=link.document_id).update(downloads=F("downloads") + 1)
    return link


def personal_rules(obj, created: bool) -> None:
    """Bookmarks and saved searches belong to their author, a member of the space."""
    if created:
        obj.user = actor_of(obj)
    require(rank(obj.workplace, obj.user) > 0, "RG05", _("Only members of the space do this."))


# ── SD04 Conversations, forum, posts ─────────────────────────────────────────────────────────
def conversation_rules(c: Conversation, created: bool) -> None:
    need_active(c.workplace)
    need(c.workplace, actor_of(c), "contributor")


def on_conversation_saved(c: Conversation, created: bool) -> None:
    if created and c.kind != "channel" and c.created_by_id:
        Participant.objects.get_or_create(entity_id=c.entity_id, conversation=c, user_id=c.created_by_id)


def participant_rules(p: Participant, created: bool) -> None:
    """RG12: participants are members; a private conversation has two people; a channel has none (all)."""
    c = p.conversation
    require(c.kind != "channel", "RG12", _("A channel is open to every member."))
    require(rank(c.workplace, p.user) > 0, "RG12", _("Only members of the space take part."), "user_id")
    if created and c.kind == "private":
        require(c.participants.count() < 2, "RG12", _("A private conversation has two people."))


def can_post(c: Conversation, user) -> bool:
    if c.kind == "channel":
        return rank(c.workplace, user) >= RANK["contributor"]
    return c.participants.filter(user=user).exists()


MENTION = re.compile(r"@([\w.\-]+)")


def message_rules(msg: Message, created: bool) -> None:
    c, actor = msg.conversation, actor_of(msg)
    need_active(c.workplace)
    if created:
        msg.author = actor
        require(can_post(c, actor), "RG12", _("You do not take part in this conversation."))
        require(bool(msg.body.strip()), "RG12", _("Write a message."), "body")
        from django.contrib.auth import get_user_model
        names = set(MENTION.findall(msg.body))
        msg.mentions = list(get_user_model().objects.filter(username__in=names, pk__in=Member.objects.filter(
            workplace=c.workplace, is_active=True).values("user_id")).values_list("pk", flat=True))
    else:
        require(msg.author_id == actor.pk, "RG12", _("Only the author edits a message."))
        msg.edited_at = timezone.now()


def on_message_saved(msg: Message, created: bool) -> None:
    if created:
        Participant.objects.filter(conversation=msg.conversation, user_id=msg.author_id).update(
            last_read_at=timezone.now())
        emit(P + "message.posted", payload(msg.conversation.workplace, msg.author, conversation_id=msg.conversation_id,
                                           message_id=msg.pk, mentions=msg.mentions))


def topic_rules(t: Topic, created: bool) -> None:
    need_active(t.workplace)
    actor = actor_of(t)
    if created:
        t.author = actor
        need(t.workplace, actor, "contributor")
    else:
        if t.author_id != actor.pk:
            need(t.workplace, actor, "editor")


def topic_post_rules(p: TopicPost, created: bool) -> None:
    """RG13: a locked topic receives no reply."""
    t = p.topic
    need_active(t.workplace)
    if created:
        p.author = actor_of(p)
        require(not t.is_locked, "RG13", _("This topic is locked."))
        need(t.workplace, p.author, "contributor")


def post_rules(p: Post, created: bool) -> None:
    need_active(p.workplace)
    if created:
        p.author = actor_of(p)
    need(p.workplace, actor_of(p), "contributor" if created else "editor")


def guard_publish_post(p: Post, actor, data) -> None:
    need(p.workplace, actor, "editor")


# ── Scheduled task ───────────────────────────────────────────────────────────────────────────
def daily(entity_id: int, today: dt.date | None = None) -> dict:
    """RG17: invitations expire; a space past its end is archived after P07 days; the trash is purged (P10)."""
    today = today or timezone.localdate()
    now = timezone.now() if today == timezone.localdate() else timezone.make_aware(
        dt.datetime.combine(today, dt.time(12)))
    expired = Invitation.objects.filter(entity_id=entity_id, status="pending", expires_at__lt=now).update(
        status="expired")
    archived = 0
    days = setting("auto_archive_days", entity_id)
    if days:
        for wp in Workplace.objects.filter(entity_id=entity_id, status="active", end_date__isnull=False,
                                           end_date__lt=today - dt.timedelta(days=days)):
            wp.status, wp.status_reason = "archived", _("Planned end passed")
            wp.save(update_fields=["status", "status_reason"])
            log(wp, None, "archived", wp, wp.status_reason)
            archived += 1
    purged = 0
    limit = now - dt.timedelta(days=setting("trash_days", entity_id))
    for d in Document.objects.filter(entity_id=entity_id, archived_at__lt=limit):
        Workplace.objects.filter(pk=d.workplace_id).update(storage_used=F("storage_used") - d.size)
        d.file.delete(save=False)
        Document.objects.filter(previous=d).update(previous=None)
        d.delete()
        purged += 1
    return {"expired_invitations": expired, "archived": archived, "purged": purged}
