"""Module 15 Internal chat: channels (public, private, announcements, one per unit), direct and group
discussions, messages with threads, reactions, mentions, pins and saved items, files, presence, read marks,
moderation and retention."""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel

USER = settings.AUTH_USER_MODEL


# ── SD01–SD02 Channels and discussions ────────────────────────────────────────────────────────
class Channel(VModel):
    class Kind(models.TextChoices):
        PUBLIC = "public", _("Public channel")
        PRIVATE = "private", _("Private channel")
        ANNOUNCE = "announce", _("Announcements")
        UNIT = "unit", _("Unit channel")
        DIRECT = "direct", _("Direct message")
        GROUP = "group", _("Group discussion")

    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        ARCHIVED = "archived", _("Archived")

    kind = models.CharField(_("kind"), max_length=8, choices=Kind.choices, default=Kind.PUBLIC)
    name = models.CharField(_("name"), max_length=80, blank=True)
    topic = models.CharField(_("topic"), max_length=250, blank=True)
    description = models.TextField(_("description"), blank=True)
    unit = models.ForeignKey("omni_core.Unit", null=True, blank=True, on_delete=models.CASCADE, related_name="+",
                             editable=False, verbose_name=_("unit"))
    direct_key = models.CharField(_("pair"), max_length=40, blank=True, editable=False, db_index=True)
    last_message_at = models.DateTimeField(_("last message"), null=True, blank=True, editable=False)
    message_count = models.PositiveIntegerField(_("messages"), default=0, editable=False)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.ACTIVE,
                              editable=False)
    status_reason = models.CharField(_("reason"), max_length=500, blank=True, editable=False)

    class Meta:
        verbose_name = _("channel")
        verbose_name_plural = _("channels")
        ordering = ["kind", "name"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "name"], condition=models.Q(kind__in=[
                "public", "private", "announce", "unit"]), name="chat_channel_name_unique"),
            models.UniqueConstraint(fields=["entity", "direct_key"], condition=~models.Q(direct_key=""),
                                    name="chat_direct_unique"),
        ]

    def __str__(self) -> str:
        return self.name or f"#{self.pk}"


class ChannelMember(VModel):
    class Role(models.TextChoices):
        ADMIN = "admin", _("Administrator")
        MEMBER = "member", _("Member")

    channel = models.ForeignKey(Channel, on_delete=models.CASCADE, related_name="members",
                                verbose_name=_("channel"))
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="+", verbose_name=_("person"))
    role = models.CharField(_("role"), max_length=6, choices=Role.choices, default=Role.MEMBER)
    muted = models.BooleanField(_("muted"), default=False)
    last_read_at = models.DateTimeField(_("last read"), null=True, blank=True, editable=False)
    unread = models.PositiveIntegerField(_("unread"), default=0, editable=False)
    mentions_unread = models.PositiveIntegerField(_("unread mentions"), default=0, editable=False)
    from_unit = models.BooleanField(_("added by the organisation chart"), default=False, editable=False)

    class Meta:
        verbose_name = _("channel member")
        verbose_name_plural = _("channel members")
        constraints = [models.UniqueConstraint(fields=["channel", "user"], name="chat_member_unique")]

    def __str__(self) -> str:
        return f"{self.user} @ {self.channel}"


# ── SD03–SD04 Messages and files ──────────────────────────────────────────────────────────────
class Message(VModel):
    channel = models.ForeignKey(Channel, on_delete=models.CASCADE, related_name="messages",
                                verbose_name=_("channel"))
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="replies",
                               verbose_name=_("in reply to"))
    author = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                               editable=False, verbose_name=_("author"))
    body = models.TextField(_("text"), blank=True)
    mentions = models.JSONField(_("people mentioned"), default=list, blank=True, editable=False)
    mention_all = models.BooleanField(_("@channel"), default=False, editable=False)
    reply_count = models.PositiveIntegerField(_("replies"), default=0, editable=False)
    is_pinned = models.BooleanField(_("pinned"), default=False, editable=False)
    edited_at = models.DateTimeField(_("edited at"), null=True, blank=True, editable=False)
    deleted_at = models.DateTimeField(_("deleted at"), null=True, blank=True, editable=False)
    hidden_at = models.DateTimeField(_("hidden at"), null=True, blank=True, editable=False)
    hidden_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                  editable=False, verbose_name=_("hidden by"))
    hidden_reason = models.CharField(_("moderation reason"), max_length=300, blank=True, editable=False)

    class Meta:
        verbose_name = _("message")
        verbose_name_plural = _("messages")
        ordering = ["id"]
        indexes = [models.Index(fields=["channel", "id"], name="chat_msg_channel")]

    def __str__(self) -> str:
        return (self.body or "")[:60]


class Attachment(VModel):
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="attachments",
                                verbose_name=_("message"))
    file = models.FileField(_("file"), upload_to="chat/%Y/%m")
    filename = models.CharField(_("name"), max_length=255, blank=True, editable=False)
    content_type = models.CharField(_("type"), max_length=120, blank=True, editable=False)
    size = models.PositiveIntegerField(_("size (bytes)"), default=0, editable=False)
    sha256 = models.CharField(_("SHA-256"), max_length=64, blank=True, editable=False)

    class Meta:
        verbose_name = _("file")
        verbose_name_plural = _("files")

    def __str__(self) -> str:
        return self.filename


class Reaction(VModel):
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="reactions",
                                verbose_name=_("message"))
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="+", editable=False,
                             verbose_name=_("person"))
    emoji = models.CharField(_("emoji"), max_length=16)

    class Meta:
        verbose_name = _("reaction")
        verbose_name_plural = _("reactions")
        constraints = [models.UniqueConstraint(fields=["message", "user", "emoji"], name="chat_reaction_unique")]


class SavedMessage(VModel):
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="+", verbose_name=_("message"))
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="+", editable=False,
                             verbose_name=_("person"))
    note = models.CharField(_("note"), max_length=200, blank=True)

    class Meta:
        verbose_name = _("saved message")
        verbose_name_plural = _("saved messages")
        constraints = [models.UniqueConstraint(fields=["message", "user"], name="chat_saved_unique")]


# ── SD05 Presence ─────────────────────────────────────────────────────────────────────────────
class Presence(VModel):
    class State(models.TextChoices):
        AVAILABLE = "available", _("Available")
        AWAY = "away", _("Away")
        BUSY = "busy", _("Do not disturb")
        OFFLINE = "offline", _("Offline")

    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="+", editable=False,
                             verbose_name=_("person"))
    state = models.CharField(_("status"), max_length=10, choices=State.choices, default=State.AVAILABLE)
    message = models.CharField(_("status message"), max_length=120, blank=True)
    until = models.DateTimeField(_("until"), null=True, blank=True)
    last_seen_at = models.DateTimeField(_("last seen"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("presence")
        verbose_name_plural = _("presences")
        constraints = [models.UniqueConstraint(fields=["entity", "user"], name="chat_presence_unique")]


# ── SD07 Governance ───────────────────────────────────────────────────────────────────────────
class ModerationLog(VModel):
    message = models.ForeignKey(Message, null=True, on_delete=models.SET_NULL, related_name="+",
                                verbose_name=_("message"))
    channel = models.ForeignKey(Channel, on_delete=models.CASCADE, related_name="+", verbose_name=_("channel"))
    action = models.CharField(_("action"), max_length=20)
    reason = models.CharField(_("reason"), max_length=300, blank=True)
    excerpt = models.CharField(_("excerpt"), max_length=200, blank=True)
    at = models.DateTimeField(_("at"), auto_now_add=True)

    class Meta:
        verbose_name = _("moderation entry")
        verbose_name_plural = _("moderation log")
        ordering = ["-id"]
