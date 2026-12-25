"""Module 138 Webmail: e-mail accounts (IMAP/SMTP, encrypted password, shared mailboxes with delegates), folders,
messages grouped in threads, attachments, tags, sorting rules, duplicates found at import, outgoing queue.
Inspired by Shelve (email_accounts, email_messages, email_attachments, email_tags, email_duplicates)."""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, unique_code

USER = settings.AUTH_USER_MODEL


class Security(models.TextChoices):
    SSL = "ssl", _("SSL/TLS")
    STARTTLS = "starttls", _("STARTTLS")
    NONE = "none", _("None (not encrypted)")


# ── SD01 Referentials ──────────────────────────────────────────────────────────────────────────
class EmailTag(VReference):
    color = models.CharField(_("colour"), max_length=7, default="#64748b")

    class Meta(VReference.Meta):
        verbose_name = _("e-mail tag")
        verbose_name_plural = _("e-mail tags")
        constraints = [unique_code("wm_tag")]


# ── SD02 Accounts ──────────────────────────────────────────────────────────────────────────────
class EmailAccount(VModel):
    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        PAUSED = "paused", _("Paused")
        ERROR = "error", _("In error")

    number = models.CharField(_("code"), max_length=40, blank=True, editable=False)
    name = models.CharField(_("name"), max_length=150)
    address = models.EmailField(_("e-mail address"))
    display_name = models.CharField(_("sender name"), max_length=150, blank=True)
    owner = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                              editable=False, verbose_name=_("owner"))
    shared = models.BooleanField(_("shared mailbox"), default=False,
                                 help_text=_("A service mailbox: its delegates read it (RG03)"))
    imap_host = models.CharField(_("IMAP server"), max_length=190)
    imap_port = models.PositiveIntegerField(_("IMAP port"), default=993)
    imap_security = models.CharField(_("IMAP security"), max_length=8, choices=Security.choices, default=Security.SSL)
    smtp_host = models.CharField(_("SMTP server"), max_length=190)
    smtp_port = models.PositiveIntegerField(_("SMTP port"), default=465)
    smtp_security = models.CharField(_("SMTP security"), max_length=8, choices=Security.choices, default=Security.SSL)
    username = models.CharField(_("login"), max_length=190)
    secret = models.TextField(_("encrypted password"), blank=True, editable=False)
    signature = models.TextField(_("signature"), blank=True)
    folders_synced = models.CharField(_("folders synchronised"), max_length=300, default="INBOX",
                                      help_text=_("Remote names separated by commas"))
    leave_on_server = models.BooleanField(_("leave messages on the server"), default=True)
    last_synced_at = models.DateTimeField(_("last synchronisation"), null=True, blank=True, editable=False)
    last_sync_error = models.TextField(_("last error"), blank=True, editable=False)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.ACTIVE,
                              editable=False)
    status_reason = models.CharField(_("reason"), max_length=500, blank=True, editable=False)

    class Meta:
        verbose_name = _("e-mail account")
        verbose_name_plural = _("e-mail accounts")
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} <{self.address}>"


class Delegate(VModel):
    """A person who reads a shared mailbox, and may send from it (RG03)."""
    account = models.ForeignKey(EmailAccount, on_delete=models.CASCADE, related_name="delegates",
                                verbose_name=_("e-mail account"))
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="+", verbose_name=_("person"))
    can_send = models.BooleanField(_("may send"), default=False)

    class Meta:
        verbose_name = _("delegate")
        verbose_name_plural = _("delegates")
        constraints = [models.UniqueConstraint(fields=["account", "user"], name="wm_delegate_unique")]

    def __str__(self) -> str:
        return f"{self.user} → {self.account}"


class MailFolder(VModel):
    class Kind(models.TextChoices):
        INBOX = "inbox", _("Inbox")
        SENT = "sent", _("Sent")
        DRAFTS = "drafts", _("Drafts")
        TRASH = "trash", _("Trash")
        ARCHIVE = "archive", _("Archive")
        CUSTOM = "custom", _("Custom")

    account = models.ForeignKey(EmailAccount, on_delete=models.CASCADE, related_name="folders",
                                verbose_name=_("e-mail account"))
    name = models.CharField(_("name"), max_length=150)
    kind = models.CharField(_("kind"), max_length=8, choices=Kind.choices, default=Kind.CUSTOM)
    remote_name = models.CharField(_("name on the server"), max_length=190, blank=True)
    uid_validity = models.BigIntegerField(_("UIDVALIDITY"), null=True, blank=True, editable=False)
    last_uid = models.BigIntegerField(_("last UID read"), default=0, editable=False)
    unread = models.PositiveIntegerField(_("unread"), default=0, editable=False)

    class Meta:
        verbose_name = _("mail folder")
        verbose_name_plural = _("mail folders")
        ordering = ["account", "kind", "name"]
        constraints = [models.UniqueConstraint(fields=["account", "name"], name="wm_folder_unique")]

    def __str__(self) -> str:
        return self.name


# ── SD03 Messages ──────────────────────────────────────────────────────────────────────────────
class Thread(VModel):
    account = models.ForeignKey(EmailAccount, on_delete=models.CASCADE, related_name="threads",
                                verbose_name=_("e-mail account"))
    subject = models.CharField(_("subject"), max_length=500, blank=True)
    root_message_id = models.CharField(_("first Message-ID"), max_length=500, blank=True, db_index=True)
    message_count = models.PositiveIntegerField(_("messages"), default=0, editable=False)
    last_at = models.DateTimeField(_("last message"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("conversation")
        verbose_name_plural = _("conversations")
        ordering = ["-last_at"]

    def __str__(self) -> str:
        return self.subject or "—"


class EmailMessage(VModel):
    class Status(models.TextChoices):
        RECEIVED = "received", _("Received")
        DRAFT = "draft", _("Draft")
        QUEUED = "queued", _("To send")
        SENT = "sent", _("Sent")
        FAILED = "failed", _("Not sent")

    FINAL = ("sent",)
    account = models.ForeignKey(EmailAccount, on_delete=models.CASCADE, related_name="messages",
                                verbose_name=_("e-mail account"))
    folder = models.ForeignKey(MailFolder, null=True, blank=True, on_delete=models.SET_NULL, related_name="messages",
                               verbose_name=_("folder"))
    thread = models.ForeignKey(Thread, null=True, blank=True, on_delete=models.SET_NULL, related_name="messages",
                               editable=False, verbose_name=_("conversation"))
    incoming = models.BooleanField(_("received"), default=False, editable=False)
    uid = models.BigIntegerField(_("UID"), null=True, blank=True, editable=False)
    message_id = models.CharField(_("Message-ID"), max_length=500, blank=True, db_index=True, editable=False)
    in_reply_to = models.CharField(_("in reply to"), max_length=500, blank=True)
    references = models.TextField(_("references"), blank=True, editable=False)
    subject = models.CharField(_("subject"), max_length=500, blank=True)
    from_address = models.CharField(_("from"), max_length=300, blank=True, editable=False)
    from_name = models.CharField(_("sender name"), max_length=300, blank=True, editable=False)
    to = models.TextField(_("to"), blank=True, help_text=_("Addresses separated by commas"))
    cc = models.TextField(_("cc"), blank=True)
    bcc = models.TextField(_("bcc"), blank=True)
    body_text = models.TextField(_("text"), blank=True)
    body_html = models.TextField(_("HTML"), blank=True, editable=False)
    sent_at = models.DateTimeField(_("date"), null=True, blank=True, editable=False)
    size = models.PositiveIntegerField(_("size (bytes)"), default=0, editable=False)
    is_read = models.BooleanField(_("read"), default=False)
    is_flagged = models.BooleanField(_("flagged"), default=False)
    is_answered = models.BooleanField(_("answered"), default=False, editable=False)
    has_attachments = models.BooleanField(_("attachments"), default=False, editable=False)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.CharField(_("reason"), max_length=500, blank=True, editable=False)
    attempts = models.PositiveSmallIntegerField(_("send attempts"), default=0, editable=False)
    next_attempt_at = models.DateTimeField(_("next attempt"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("e-mail")
        verbose_name_plural = _("e-mails")
        ordering = ["-sent_at", "-id"]
        indexes = [models.Index(fields=["account", "uid"], name="wm_msg_uid")]

    def __str__(self) -> str:
        return self.subject or "—"


class Attachment(VModel):
    message = models.ForeignKey(EmailMessage, on_delete=models.CASCADE, related_name="attachments",
                                verbose_name=_("e-mail"))
    file = models.FileField(_("file"), upload_to="webmail/%Y/%m")
    filename = models.CharField(_("name"), max_length=255, blank=True)
    content_type = models.CharField(_("type"), max_length=120, blank=True, editable=False)
    size = models.PositiveIntegerField(_("size (bytes)"), default=0, editable=False)
    sha256 = models.CharField(_("SHA-256"), max_length=64, blank=True, editable=False)

    class Meta:
        verbose_name = _("attachment")
        verbose_name_plural = _("attachments")

    def __str__(self) -> str:
        return self.filename


class MessageTag(VModel):
    message = models.ForeignKey(EmailMessage, on_delete=models.CASCADE, related_name="tag_links",
                                verbose_name=_("e-mail"))
    tag = models.ForeignKey(EmailTag, on_delete=models.CASCADE, related_name="+", verbose_name=_("tag"))

    class Meta:
        verbose_name = _("tag on an e-mail")
        verbose_name_plural = _("tags on e-mails")
        constraints = [models.UniqueConstraint(fields=["message", "tag"], name="wm_message_tag_unique")]


# ── SD04 Sorting and duplicates ────────────────────────────────────────────────────────────────
class SortRule(VModel):
    """At import: when the field contains the text, move, tag or mark as read (RG08)."""
    class Field(models.TextChoices):
        FROM = "from", _("From")
        TO = "to", _("To")
        SUBJECT = "subject", _("Subject")
        BODY = "body", _("Text")

    account = models.ForeignKey(EmailAccount, on_delete=models.CASCADE, related_name="rules",
                                verbose_name=_("e-mail account"))
    name = models.CharField(_("name"), max_length=150)
    field = models.CharField(_("field"), max_length=8, choices=Field.choices, default=Field.FROM)
    contains = models.CharField(_("contains"), max_length=300)
    move_to = models.ForeignKey(MailFolder, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                verbose_name=_("move to"))
    add_tag = models.ForeignKey(EmailTag, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                verbose_name=_("add the tag"))
    mark_read = models.BooleanField(_("mark as read"), default=False)
    stop = models.BooleanField(_("stop at this rule"), default=True)
    order = models.PositiveIntegerField(_("order"), default=0)
    is_active = models.BooleanField(_("active"), default=True)
    hits = models.PositiveIntegerField(_("times applied"), default=0, editable=False)

    class Meta:
        verbose_name = _("sorting rule")
        verbose_name_plural = _("sorting rules")
        ordering = ["account", "order"]

    def __str__(self) -> str:
        return self.name


class Duplicate(VModel):
    """A received message whose Message-ID (or fingerprint) is already known (RG04): kept aside for a decision."""
    class Status(models.TextChoices):
        PENDING = "pending", _("To decide")
        IMPORTED = "imported", _("Imported anyway")
        IGNORED = "ignored", _("Ignored")

    account = models.ForeignKey(EmailAccount, on_delete=models.CASCADE, related_name="duplicates",
                                verbose_name=_("e-mail account"))
    existing = models.ForeignKey(EmailMessage, null=True, blank=True, on_delete=models.CASCADE, related_name="+",
                                 verbose_name=_("message already there"))
    folder = models.ForeignKey(MailFolder, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                               verbose_name=_("folder"))
    incoming_uid = models.BigIntegerField(_("UID received"), null=True, blank=True)
    incoming_message_id = models.CharField(_("Message-ID received"), max_length=500, blank=True)
    subject = models.CharField(_("subject"), max_length=500, blank=True)
    from_address = models.CharField(_("from"), max_length=300, blank=True)
    received_at = models.DateTimeField(_("received at"), null=True, blank=True)
    reason = models.CharField(_("reason"), max_length=40, default="message_id")
    raw = models.BinaryField(_("raw message"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.PENDING,
                              editable=False)
    status_reason = models.CharField(_("decision note"), max_length=500, blank=True, editable=False)
    resolved_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                    editable=False, verbose_name=_("decided by"))
    resolved_at = models.DateTimeField(_("decided at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("duplicate")
        verbose_name_plural = _("duplicates")
        ordering = ["-id"]

    def __str__(self) -> str:
        return self.subject or self.incoming_message_id


class SyncRun(VModel):
    """Journal of a synchronisation (R02)."""
    account = models.ForeignKey(EmailAccount, on_delete=models.CASCADE, related_name="runs",
                                verbose_name=_("e-mail account"))
    started_at = models.DateTimeField(_("start"), auto_now_add=True)
    imported = models.PositiveIntegerField(_("imported"), default=0)
    duplicates = models.PositiveIntegerField(_("duplicates"), default=0)
    sent = models.PositiveIntegerField(_("sent"), default=0)
    ok = models.BooleanField(_("succeeded"), default=True)
    error = models.TextField(_("error"), blank=True)

    class Meta:
        verbose_name = _("synchronisation")
        verbose_name_plural = _("synchronisations")
        ordering = ["-id"]
