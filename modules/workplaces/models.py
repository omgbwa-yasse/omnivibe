"""Module 137 Workplaces: collaborative spaces (categories, templates, quotas, life cycle), members with roles and
fine rights, groups, invitations and membership requests, folders and versioned documents with per-node rights,
share links, bookmarks, saved searches, activity feed, conversations, forum topics and posts.
Inspired by Shelve (workplace_*)."""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, unique_code

USER = settings.AUTH_USER_MODEL


class Role(models.TextChoices):
    OWNER = "owner", _("Owner")
    ADMIN = "admin", _("Administrator")
    EDITOR = "editor", _("Editor")
    CONTRIBUTOR = "contributor", _("Contributor")
    VIEWER = "viewer", _("Reader")


RANK = {"viewer": 1, "contributor": 2, "editor": 3, "admin": 4, "owner": 5}


# ── SD01 Referentials ──────────────────────────────────────────────────────────────────────────
class WorkplaceCategory(VReference):
    icon = models.CharField(_("icon"), max_length=40, blank=True)
    color = models.CharField(_("colour"), max_length=7, default="#3b82f6")

    class Meta(VReference.Meta):
        verbose_name = _("space category")
        verbose_name_plural = _("space categories")
        constraints = [unique_code("wp_category")]


class WorkplaceTemplate(VReference):
    """Ready-made space: folders created, default role of new members, quotas, options (RG15)."""
    description = models.TextField(_("description"), blank=True)
    category = models.ForeignKey(WorkplaceCategory, null=True, blank=True, on_delete=models.PROTECT,
                                 verbose_name=_("category"))
    folders = models.JSONField(_("folders created"), default=list, blank=True,
                               help_text=_('["Documents", "Comptes rendus", "Livrables/Version finale"]'))
    default_role = models.CharField(_("role of new members"), max_length=12, choices=Role.choices,
                                    default=Role.CONTRIBUTOR)
    max_members = models.PositiveIntegerField(_("maximum members"), null=True, blank=True)
    max_storage_mb = models.PositiveIntegerField(_("storage (MB)"), null=True, blank=True)
    usage_count = models.PositiveIntegerField(_("times used"), default=0, editable=False)

    class Meta(VReference.Meta):
        verbose_name = _("space template")
        verbose_name_plural = _("space templates")
        constraints = [unique_code("wp_template")]


# ── SD02 Spaces ────────────────────────────────────────────────────────────────────────────────
class Workplace(VModel):
    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        SUSPENDED = "suspended", _("Suspended (read only)")
        ARCHIVED = "archived", _("Archived")
        CLOSED = "closed", _("Closed")

    class Visibility(models.TextChoices):
        PRIVATE = "private", _("Members only (on invitation)")
        ENTITY = "entity", _("Visible in the entity (join on request)")

    FINAL = ("closed",)
    number = models.CharField(_("code"), max_length=40, blank=True, editable=False)
    name = models.CharField(_("name"), max_length=190)
    description = models.TextField(_("description and goals"), blank=True)
    category = models.ForeignKey(WorkplaceCategory, null=True, blank=True, on_delete=models.PROTECT,
                                 verbose_name=_("category"))
    template = models.ForeignKey(WorkplaceTemplate, null=True, blank=True, on_delete=models.PROTECT,
                                 verbose_name=_("template"))
    icon = models.CharField(_("icon"), max_length=40, blank=True)
    color = models.CharField(_("colour"), max_length=7, default="#3b82f6")
    visibility = models.CharField(_("visibility"), max_length=8, choices=Visibility.choices,
                                  default=Visibility.PRIVATE)
    allow_external_sharing = models.BooleanField(_("external share links allowed"), default=False)
    default_role = models.CharField(_("role of new members"), max_length=12, choices=Role.choices,
                                    default=Role.CONTRIBUTOR)
    max_members = models.PositiveIntegerField(_("maximum members"), null=True, blank=True,
                                              help_text=_("Empty = the module setting"))
    max_storage_mb = models.PositiveIntegerField(_("storage (MB)"), null=True, blank=True,
                                                 help_text=_("Empty = the module setting"))
    storage_used = models.PositiveBigIntegerField(_("storage used (bytes)"), default=0, editable=False)
    start_date = models.DateField(_("start"), null=True, blank=True)
    end_date = models.DateField(_("planned end"), null=True, blank=True)
    owner = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                              editable=False, verbose_name=_("owner"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.ACTIVE,
                              editable=False)
    status_reason = models.CharField(_("reason"), max_length=500, blank=True, editable=False)
    suspended_at = models.DateTimeField(_("suspended at"), null=True, blank=True, editable=False)
    closed_at = models.DateTimeField(_("closed at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("workplace")
        verbose_name_plural = _("workplaces")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Member(VModel):
    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name="members",
                                  verbose_name=_("workplace"))
    user = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+", verbose_name=_("person"))
    role = models.CharField(_("role"), max_length=12, choices=Role.choices, default=Role.CONTRIBUTOR)
    can_invite = models.BooleanField(_("may invite"), null=True, blank=True,
                                     help_text=_("Empty = according to the role"))
    can_share = models.BooleanField(_("may share outside"), null=True, blank=True,
                                    help_text=_("Empty = according to the role"))
    can_delete = models.BooleanField(_("may delete documents"), null=True, blank=True,
                                     help_text=_("Empty = according to the role"))
    notify_new_content = models.BooleanField(_("notify new content"), default=True)
    notify_mentions = models.BooleanField(_("notify mentions"), default=True)
    joined_at = models.DateTimeField(_("joined at"), auto_now_add=True)
    last_activity_at = models.DateTimeField(_("last activity"), null=True, blank=True, editable=False)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("member")
        verbose_name_plural = _("members")
        ordering = ["workplace", "user_id"]
        constraints = [models.UniqueConstraint(fields=["workplace", "user"], name="wp_member_unique")]

    def __str__(self) -> str:
        return f"{self.user} ({self.get_role_display()})"


class Group(VModel):
    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name="groups",
                                  verbose_name=_("workplace"))
    name = models.CharField(_("name"), max_length=120)
    description = models.TextField(_("description"), blank=True)
    role = models.CharField(_("role given"), max_length=12, choices=Role.choices, default=Role.CONTRIBUTOR)

    class Meta:
        verbose_name = _("group")
        verbose_name_plural = _("groups")
        ordering = ["workplace", "name"]

    def __str__(self) -> str:
        return self.name


class GroupMember(VModel):
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="links", verbose_name=_("group"))
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="+", verbose_name=_("member"))

    class Meta:
        verbose_name = _("group member")
        verbose_name_plural = _("group members")
        constraints = [models.UniqueConstraint(fields=["group", "member"], name="wp_group_member_unique")]

    def __str__(self) -> str:
        return f"{self.group} · {self.member}"


class Invitation(VModel):
    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        ACCEPTED = "accepted", _("Accepted")
        DECLINED = "declined", _("Declined")
        EXPIRED = "expired", _("Expired")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("accepted", "declined", "expired", "cancelled")
    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name="invitations",
                                  verbose_name=_("workplace"))
    user = models.ForeignKey(USER, null=True, blank=True, on_delete=models.CASCADE, related_name="+",
                             verbose_name=_("person invited"))
    email = models.EmailField(_("e-mail"), blank=True)
    role = models.CharField(_("proposed role"), max_length=12, choices=Role.choices, default=Role.CONTRIBUTOR)
    message = models.TextField(_("message"), blank=True)
    token_hash = models.CharField(_("token hash"), max_length=64, blank=True, editable=False)
    expires_at = models.DateTimeField(_("expires at"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PENDING,
                              editable=False)
    status_reason = models.CharField(_("reason"), max_length=500, blank=True, editable=False)
    answered_at = models.DateTimeField(_("answered at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("invitation")
        verbose_name_plural = _("invitations")
        ordering = ["-id"]

    def __str__(self) -> str:
        return f"{self.workplace} → {self.user or self.email}"


class MembershipRequest(VModel):
    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        APPROVED = "approved", _("Approved")
        REFUSED = "refused", _("Refused")

    FINAL = ("approved", "refused")
    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name="requests",
                                  verbose_name=_("workplace"))
    user = models.ForeignKey(USER, null=True, blank=True, on_delete=models.CASCADE, related_name="+",
                             editable=False, verbose_name=_("person"))
    message = models.TextField(_("message"), blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PENDING,
                              editable=False)
    status_reason = models.CharField(_("reason"), max_length=500, blank=True, editable=False)
    reviewed_at = models.DateTimeField(_("reviewed at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("membership request")
        verbose_name_plural = _("membership requests")
        ordering = ["-id"]

    def __str__(self) -> str:
        return f"{self.user} → {self.workplace}"


# ── SD03 Folders and documents ─────────────────────────────────────────────────────────────────
class Folder(VModel):
    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name="folders",
                                  verbose_name=_("workplace"))
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="children",
                               verbose_name=_("parent folder"))
    name = models.CharField(_("name"), max_length=190)
    restricted = models.BooleanField(_("restricted"), default=False, editable=False,
                                     help_text=_("Only the people and groups granted see it (RG10)"))

    class Meta:
        verbose_name = _("folder")
        verbose_name_plural = _("folders")
        ordering = ["workplace", "name"]

    def __str__(self) -> str:
        return self.name


class Document(VModel):
    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name="documents",
                                  verbose_name=_("workplace"))
    folder = models.ForeignKey(Folder, null=True, blank=True, on_delete=models.PROTECT, related_name="documents",
                               verbose_name=_("folder"))
    name = models.CharField(_("name"), max_length=190)
    description = models.TextField(_("description"), blank=True)
    file = models.FileField(_("file"), upload_to="workplaces/%Y/%m")
    mime_type = models.CharField(_("type"), max_length=120, blank=True, editable=False)
    size = models.PositiveBigIntegerField(_("size (bytes)"), default=0, editable=False)
    sha256 = models.CharField(_("SHA-256"), max_length=64, blank=True, editable=False)
    version = models.PositiveIntegerField(_("version"), default=1, editable=False)
    previous = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                 verbose_name=_("replaces"))
    is_current = models.BooleanField(_("current version"), default=True, editable=False)
    locked_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                  editable=False, verbose_name=_("being edited by"))
    locked_at = models.DateTimeField(_("locked at"), null=True, blank=True, editable=False)
    restricted = models.BooleanField(_("restricted"), default=False, editable=False)
    downloads = models.PositiveIntegerField(_("downloads"), default=0, editable=False)

    class Meta:
        verbose_name = _("document")
        verbose_name_plural = _("documents")
        ordering = ["workplace", "name", "-version"]

    def __str__(self) -> str:
        return f"{self.name} v{self.version}"


class NodePermission(VModel):
    """Explicit right on a folder or a document (RG10): once one exists, only the grantees see the node."""
    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name="+", verbose_name=_("workplace"))
    folder = models.ForeignKey(Folder, null=True, blank=True, on_delete=models.CASCADE, related_name="grants",
                               verbose_name=_("folder"))
    document = models.ForeignKey(Document, null=True, blank=True, on_delete=models.CASCADE, related_name="grants",
                                 verbose_name=_("document"))
    member = models.ForeignKey(Member, null=True, blank=True, on_delete=models.CASCADE, related_name="+",
                               verbose_name=_("member"))
    group = models.ForeignKey(Group, null=True, blank=True, on_delete=models.CASCADE, related_name="+",
                              verbose_name=_("group"))
    can_edit = models.BooleanField(_("may edit"), default=False)
    can_delete = models.BooleanField(_("may delete"), default=False)
    can_share = models.BooleanField(_("may share"), default=False)

    class Meta:
        verbose_name = _("access right")
        verbose_name_plural = _("access rights")

    def __str__(self) -> str:
        return f"{self.folder or self.document} · {self.member or self.group}"


class ShareLink(VModel):
    """Link to a document for someone outside the space (RG09); only the hash of the token is kept."""
    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name="links",
                                  verbose_name=_("workplace"))
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="links", verbose_name=_("document"))
    label = models.CharField(_("label"), max_length=150, blank=True)
    can_download = models.BooleanField(_("download allowed"), default=True)
    token_hash = models.CharField(_("token hash"), max_length=64, unique=True, editable=False)
    expires_at = models.DateTimeField(_("expires at"), editable=False)
    revoked_at = models.DateTimeField(_("revoked at"), null=True, blank=True, editable=False)
    uses = models.PositiveIntegerField(_("uses"), default=0, editable=False)

    class Meta:
        verbose_name = _("share link")
        verbose_name_plural = _("share links")
        ordering = ["-id"]

    def __str__(self) -> str:
        return self.label or str(self.document)


class Bookmark(VModel):
    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name="+", verbose_name=_("workplace"))
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="+", editable=False,
                             verbose_name=_("person"))
    document = models.ForeignKey(Document, null=True, blank=True, on_delete=models.CASCADE, related_name="+",
                                 verbose_name=_("document"))
    folder = models.ForeignKey(Folder, null=True, blank=True, on_delete=models.CASCADE, related_name="+",
                               verbose_name=_("folder"))
    note = models.CharField(_("note"), max_length=300, blank=True)

    class Meta:
        verbose_name = _("bookmark")
        verbose_name_plural = _("bookmarks")

    def __str__(self) -> str:
        return str(self.document or self.folder)


class SavedSearch(VModel):
    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name="+", verbose_name=_("workplace"))
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="+", editable=False,
                             verbose_name=_("person"))
    name = models.CharField(_("name"), max_length=120)
    query = models.CharField(_("search"), max_length=300)

    class Meta:
        verbose_name = _("saved search")
        verbose_name_plural = _("saved searches")

    def __str__(self) -> str:
        return self.name


class Activity(VModel):
    """Feed of the space (RG14): who did what, written by the services, never by hand."""
    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name="activity",
                                  verbose_name=_("workplace"))
    user = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                             verbose_name=_("by"))
    kind = models.CharField(_("kind"), max_length=40)
    subject_type = models.CharField(_("on (type)"), max_length=40, blank=True)
    subject_id = models.CharField(_("on (id)"), max_length=64, blank=True)
    description = models.CharField(_("description"), max_length=300, blank=True)
    at = models.DateTimeField(_("at"), auto_now_add=True)

    class Meta:
        verbose_name = _("activity")
        verbose_name_plural = _("activity feed")
        ordering = ["-at", "-id"]

    def __str__(self) -> str:
        return f"{self.at:%Y-%m-%d %H:%M} {self.kind}"


# ── SD04 Conversations, forum, posts ─────────────────────────────────────────────────────────
class Conversation(VModel):
    class Kind(models.TextChoices):
        CHANNEL = "channel", _("Channel (every member)")
        GROUP = "group", _("Group discussion")
        PRIVATE = "private", _("Private (two people)")

    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name="conversations",
                                  verbose_name=_("workplace"))
    kind = models.CharField(_("kind"), max_length=8, choices=Kind.choices, default=Kind.CHANNEL)
    name = models.CharField(_("name"), max_length=120, blank=True)
    description = models.CharField(_("description"), max_length=300, blank=True)

    class Meta:
        verbose_name = _("conversation")
        verbose_name_plural = _("conversations")
        ordering = ["workplace", "kind", "name"]

    def __str__(self) -> str:
        return self.name or self.get_kind_display()


class Participant(VModel):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="participants",
                                     verbose_name=_("conversation"))
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="+", verbose_name=_("person"))
    last_read_at = models.DateTimeField(_("last read"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("participant")
        verbose_name_plural = _("participants")
        constraints = [models.UniqueConstraint(fields=["conversation", "user"], name="wp_participant_unique")]

    def __str__(self) -> str:
        return str(self.user)


class Message(VModel):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages",
                                     verbose_name=_("conversation"))
    author = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                               editable=False, verbose_name=_("author"))
    body = models.TextField(_("message"))
    attachment = models.FileField(_("attachment"), upload_to="workplaces/messages/%Y/%m", blank=True)
    mentions = models.JSONField(_("mentions"), default=list, blank=True, editable=False)
    edited_at = models.DateTimeField(_("edited at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("message")
        verbose_name_plural = _("messages")
        ordering = ["conversation", "created_at", "id"]

    def __str__(self) -> str:
        return self.body[:60]


class Topic(VModel):
    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name="topics",
                                  verbose_name=_("workplace"))
    title = models.CharField(_("title"), max_length=200)
    body = models.TextField(_("text"), blank=True)
    author = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                               editable=False, verbose_name=_("author"))
    is_pinned = models.BooleanField(_("pinned"), default=False)
    is_locked = models.BooleanField(_("locked"), default=False)

    class Meta:
        verbose_name = _("forum topic")
        verbose_name_plural = _("forum topics")
        ordering = ["workplace", "-is_pinned", "-id"]

    def __str__(self) -> str:
        return self.title


class TopicPost(VModel):
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="posts", verbose_name=_("topic"))
    author = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                               editable=False, verbose_name=_("author"))
    body = models.TextField(_("text"))

    class Meta:
        verbose_name = _("reply")
        verbose_name_plural = _("replies")
        ordering = ["topic", "id"]

    def __str__(self) -> str:
        return self.body[:60]


class Post(VModel):
    """News of the space (blog)."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PUBLISHED = "published", _("Published")

    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name="posts",
                                  verbose_name=_("workplace"))
    title = models.CharField(_("title"), max_length=200)
    body = models.TextField(_("text"))
    author = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                               editable=False, verbose_name=_("author"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.CharField(_("reason"), max_length=500, blank=True, editable=False)
    published_at = models.DateTimeField(_("published at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("news")
        verbose_name_plural = _("news")
        ordering = ["workplace", "-published_at", "-id"]

    def __str__(self) -> str:
        return self.title
