"""Data model of module 147 Office (docs/06-classes.md): personal folders and documents, rights, live edition
(Yjs updates relayed by the server), versions, comments. `Document.content` is the readable JSON of the document,
`Update` rows carry the live state of the people editing it."""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, unique_code

USER = settings.AUTH_USER_MODEL


class Level(models.TextChoices):
    VIEW = "view", _("View")
    COMMENT = "comment", _("Comment")
    EDIT = "edit", _("Edit")


RANK = {"": 0, "view": 1, "comment": 2, "edit": 3, "owner": 4}


# ── SD01 Folders and documents ────────────────────────────────────────────────────────────────
class Folder(VModel):
    owner = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+", editable=False, blank=True,
                              verbose_name=_("owner"))
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="children",
                               verbose_name=_("parent folder"))
    name = models.CharField(_("name"), max_length=190)
    color = models.CharField(_("colour"), max_length=9, blank=True)

    class Meta:
        verbose_name = _("folder")
        verbose_name_plural = _("folders")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Document(VModel):
    owner = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+", editable=False, blank=True,
                              verbose_name=_("owner"))
    folder = models.ForeignKey(Folder, null=True, blank=True, on_delete=models.SET_NULL, related_name="documents",
                               verbose_name=_("folder"))
    name = models.CharField(_("name"), max_length=190)
    kind = models.CharField(_("type"), max_length=20, default="file", help_text=_("file, note, word, sheet, slides"))
    description = models.TextField(_("description"), blank=True)
    tags = models.JSONField(_("tags"), default=list, blank=True)
    color = models.CharField(_("colour"), max_length=9, blank=True)

    content = models.JSONField(_("content"), null=True, blank=True, editable=False)
    text = models.TextField(_("text"), blank=True, editable=False)
    # Live edition: `epoch` changes when the server replaces the content, `seq` numbers the updates of the epoch.
    epoch = models.PositiveIntegerField(_("content generation"), default=1, editable=False)
    seq = models.PositiveBigIntegerField(_("last update"), default=0, editable=False)
    saved_seq = models.PositiveBigIntegerField(_("last saved update"), default=0, editable=False)
    seeded = models.BooleanField(_("open for live edition"), default=False, editable=False)
    edited_at = models.DateTimeField(_("edited at"), null=True, blank=True, editable=False)
    edited_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                  editable=False, verbose_name=_("edited by"))

    # File sent by the person (kept as it is, even when an editor opens it).
    filename = models.CharField(_("original file"), max_length=255, blank=True, editable=False)
    mime = models.CharField(_("file type"), max_length=150, blank=True, editable=False)
    size = models.PositiveBigIntegerField(_("size (bytes)"), default=0, editable=False)
    sha256 = models.CharField(_("SHA-256"), max_length=64, blank=True, editable=False)
    where = models.CharField(_("storage space"), max_length=60, blank=True, editable=False)
    storage_ref = models.CharField(_("storage reference"), max_length=500, blank=True, editable=False)

    source = models.CharField(_("comes from"), max_length=120, blank=True, editable=False,
                              help_text=_("Record of another application this document belongs to"))
    trashed_at = models.DateTimeField(_("in the trash since"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("document")
        verbose_name_plural = _("documents")
        ordering = ["name"]
        indexes = [models.Index(fields=["owner", "folder"]), models.Index(fields=["source"])]

    def __str__(self) -> str:
        return self.name


class Asset(VModel):
    """Picture placed inside a document."""
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="assets", verbose_name=_("document"))
    name = models.CharField(_("name"), max_length=190, blank=True)
    mime = models.CharField(_("file type"), max_length=150)
    size = models.PositiveBigIntegerField(_("size (bytes)"), default=0)
    where = models.CharField(_("storage space"), max_length=60)
    storage_ref = models.CharField(_("storage reference"), max_length=500)

    class Meta:
        verbose_name = _("picture")
        verbose_name_plural = _("pictures")

    def __str__(self) -> str:
        return self.name or str(self.pk)


class Repeat(models.TextChoices):
    DAY = "day", _("Every day")
    WEEK = "week", _("Every week")
    MONTH = "month", _("Every month")
    YEAR = "year", _("Every year")


class PersonalMark(VModel):
    """What one person keeps about a document: star, last opening (« Récents »), place on the board, reminder."""
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="+", verbose_name=_("person"))
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="marks", verbose_name=_("document"))
    starred = models.BooleanField(_("favourite"), default=False)
    opened_at = models.DateTimeField(_("opened at"), null=True, blank=True)
    # Board of the notes: everyone arranges it for themselves, also with the notes shared with them.
    pinned = models.BooleanField(_("pinned"), default=False)
    put_away_at = models.DateTimeField(_("put away at"), null=True, blank=True)
    remind_at = models.DateTimeField(_("reminder"), null=True, blank=True, db_index=True)
    repeat = models.CharField(_("repeated"), max_length=5, blank=True, choices=Repeat.choices)

    class Meta:
        verbose_name = _("personal mark")
        verbose_name_plural = _("personal marks")
        constraints = [models.UniqueConstraint(fields=["user", "document"], name="uniq_office_mark")]

    def __str__(self) -> str:
        return f"{self.user} · {self.document}"


# ── SD02 Sharing ──────────────────────────────────────────────────────────────────────────────
class Share(VModel):
    """Right given to a person, a unit or the whole entity, on a document or a folder and all it contains."""
    document = models.ForeignKey(Document, null=True, blank=True, on_delete=models.CASCADE, related_name="shares",
                                 verbose_name=_("document"))
    folder = models.ForeignKey(Folder, null=True, blank=True, on_delete=models.CASCADE, related_name="shares",
                               verbose_name=_("folder"))
    user = models.ForeignKey(USER, null=True, blank=True, on_delete=models.CASCADE, related_name="+",
                             verbose_name=_("person"))
    unit = models.ForeignKey("omni_core.Unit", null=True, blank=True, on_delete=models.CASCADE, related_name="+",
                             verbose_name=_("unit"))
    everyone = models.BooleanField(_("whole entity"), default=False)
    level = models.CharField(_("right"), max_length=8, choices=Level.choices, default=Level.VIEW)
    until = models.DateField(_("until"), null=True, blank=True)

    class Meta:
        verbose_name = _("share")
        verbose_name_plural = _("shares")
        ordering = ["-id"]
        constraints = [models.CheckConstraint(
            condition=models.Q(document__isnull=False, folder__isnull=True)
            | models.Q(document__isnull=True, folder__isnull=False), name="office_share_one_target")]

    def __str__(self) -> str:
        return f"{self.document or self.folder} → {self.user or self.unit or _('whole entity')}"


class ShareLink(VModel):
    """Dated link; only the hash of its token is kept. Without an Omni account it is read only."""
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="links", verbose_name=_("document"))
    level = models.CharField(_("right"), max_length=8, choices=Level.choices, default=Level.VIEW)
    can_download = models.BooleanField(_("download allowed"), default=True)
    token_hash = models.CharField(_("token hash"), max_length=64, unique=True, editable=False)
    expires_at = models.DateTimeField(_("expires at"))
    revoked_at = models.DateTimeField(_("revoked at"), null=True, blank=True, editable=False)
    uses = models.PositiveIntegerField(_("uses"), default=0, editable=False)

    class Meta:
        verbose_name = _("share link")
        verbose_name_plural = _("share links")
        ordering = ["-id"]

    def __str__(self) -> str:
        return f"{self.document} ({self.get_level_display()})"


# ── SD03 Live edition and versions ────────────────────────────────────────────────────────────
class Update(models.Model):
    """One batch of changes of an editor (Yjs binary update); merged into one row at each save."""
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="updates")
    epoch = models.PositiveIntegerField()
    seq = models.PositiveBigIntegerField()
    client = models.CharField(max_length=40, blank=True)
    data = models.BinaryField()
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["seq"]
        constraints = [models.UniqueConstraint(fields=["document", "epoch", "seq"], name="uniq_office_update")]

    def __str__(self) -> str:
        return f"{self.document_id}:{self.epoch}:{self.seq}"


class Version(VModel):
    class Reason(models.TextChoices):
        AUTO = "auto", _("Automatic")
        NAMED = "named", _("Named")
        IMPORT = "import", _("Import")
        RESTORE = "restore", _("Restoration")

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="versions",
                                 verbose_name=_("document"))
    number = models.PositiveIntegerField(_("number"))
    reason = models.CharField(_("origin"), max_length=8, choices=Reason.choices, default=Reason.AUTO)
    label = models.CharField(_("label"), max_length=150, blank=True)
    content = models.JSONField(_("content"), null=True, editable=False)
    text = models.TextField(_("text"), blank=True, editable=False)
    digest = models.CharField(_("fingerprint"), max_length=64, blank=True, editable=False)

    class Meta:
        verbose_name = _("version")
        verbose_name_plural = _("versions")
        ordering = ["-number"]
        constraints = [models.UniqueConstraint(fields=["document", "number"], name="uniq_office_version")]

    def __str__(self) -> str:
        return f"{self.document} v{self.number}"


# ── SD04 Comments and suggestions ─────────────────────────────────────────────────────────────
class Comment(VModel):
    """Remark on a place of the document; with `replacement` it is a suggestion to accept or refuse."""
    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        RESOLVED = "resolved", _("Resolved")
        ACCEPTED = "accepted", _("Accepted")
        REFUSED = "refused", _("Refused")

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="comments",
                                 verbose_name=_("document"))
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="replies",
                               verbose_name=_("in reply to"))
    author = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+", editable=False, blank=True,
                               verbose_name=_("author"))
    body = models.TextField(_("text"), blank=True)
    quote = models.CharField(_("passage"), max_length=500, blank=True)
    anchor = models.JSONField(_("place"), null=True, blank=True)
    is_suggestion = models.BooleanField(_("suggestion"), default=False)
    replacement = models.TextField(_("suggested text"), blank=True)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.OPEN, editable=False)
    closed_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                  editable=False, verbose_name=_("closed by"))

    class Meta:
        verbose_name = _("comment")
        verbose_name_plural = _("comments")
        ordering = ["id"]

    def __str__(self) -> str:
        return (self.body or self.replacement)[:60]


class Template(VReference):
    """Starting content proposed when a document is created."""
    kind = models.CharField(_("type"), max_length=20)
    description = models.CharField(_("description"), max_length=250, blank=True)
    content = models.JSONField(_("content"), null=True, blank=True)

    class Meta(VReference.Meta):
        abstract = False
        verbose_name = _("document template")
        verbose_name_plural = _("document templates")
        constraints = [unique_code("office_template")]
