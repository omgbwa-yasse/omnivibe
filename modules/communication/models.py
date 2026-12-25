"""Communication (module 73): unified inbox (email, WhatsApp, SMS, social networks, website chat) linked to the
CRM, canned responses, press relations (media contacts, press releases with embargo, distribution, coverage),
internal announcements with read receipts, brand assets and the communication plan (docs/06-classes.md).
People are module-9 contacts; leads are module-142 leads."""

from __future__ import annotations

import secrets

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money

KINDS = [("email", _("Email")), ("whatsapp", _("WhatsApp")), ("sms", _("SMS")), ("facebook", _("Facebook Messenger")),
         ("instagram", _("Instagram")), ("webchat", _("Website chat")), ("phone", _("Phone call")),
         ("other", _("Other"))]


def _token() -> str:
    return secrets.token_urlsafe(18)


def _user(verbose: str) -> models.ForeignKey:
    return models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                             related_name="+", verbose_name=_(verbose))


def _contact(verbose: str) -> models.ForeignKey:
    return models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                             related_name="+", verbose_name=_(verbose))


# ── SD01 Unified inbox ────────────────────────────────────────────────────────────────────────


class InboxChannel(VReference):
    """One entry point of the inbox: a mailbox, a WhatsApp number, a page… Messages come in by its webhook."""

    kind = models.CharField(_("kind"), max_length=10, choices=KINDS, default="email")
    address = models.CharField(_("address or number"), max_length=200, blank=True)
    token = models.CharField(_("webhook key"), max_length=40, default=_token, editable=False, unique=True)
    default_assignee = _user("default agent")
    auto_lead = models.BooleanField(_("create a CRM lead for an unknown sender"), default=True)
    first_response_minutes = models.PositiveIntegerField(_("first response within (minutes)"), default=0,
                                                         help_text=_("0 = module setting P02"))
    signature = models.TextField(_("signature"), blank=True)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="com_channel_code")]


class ChannelAgent(VModel):
    channel = models.ForeignKey(InboxChannel, on_delete=models.CASCADE, related_name="agents",
                                verbose_name=_("channel"))
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("agent"))
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["channel", "user"], name="com_channel_agent")]

    def __str__(self) -> str:
        return str(self.user)


class CannedResponse(VReference):
    """Ready answer, inserted with its shortcut (e.g. /horaires)."""

    shortcut = models.SlugField(_("shortcut"), max_length=40)
    body = models.TextField(_("text"), help_text=_("Variables: {{ name }}, {{ agent }}, {{ entity }}"))
    channel_kind = models.CharField(_("for channel"), max_length=10, choices=KINDS, blank=True)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="com_canned_code")]


class Conversation(VModel):
    FINAL = ("closed",)

    number = models.CharField(_("number"), max_length=40, blank=True)
    channel = models.ForeignKey(InboxChannel, on_delete=models.PROTECT, related_name="conversations",
                                verbose_name=_("channel"))
    subject = models.CharField(_("subject"), max_length=200, blank=True)
    customer_name = models.CharField(_("customer"), max_length=150, blank=True)
    customer_address = models.CharField(_("customer address"), max_length=200)
    contact = _contact("contact")
    lead = models.ForeignKey("omni_crm.Lead", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                             verbose_name=_("lead"))
    opportunity = models.ForeignKey("omni_crm.Opportunity", null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="+", verbose_name=_("opportunity"))
    assignee = _user("agent")
    priority = models.PositiveSmallIntegerField(_("priority"), default=1, choices=[
        (0, _("Low")), (1, _("Normal")), (2, _("High")), (3, _("Urgent"))])
    tags = models.JSONField(_("tags"), default=list, blank=True)
    last_message_at = models.DateTimeField(_("last message"), null=True, blank=True)
    last_inbound_at = models.DateTimeField(_("last customer message"), null=True, blank=True)
    first_response_at = models.DateTimeField(_("first response at"), null=True, blank=True)
    response_due_at = models.DateTimeField(_("answer before"), null=True, blank=True)
    is_overdue = models.BooleanField(_("late"), default=False)
    unread = models.PositiveIntegerField(_("unread"), default=0)
    resolved_at = models.DateTimeField(_("resolved at"), null=True, blank=True)
    satisfaction = models.PositiveSmallIntegerField(_("satisfaction (1-5)"), null=True, blank=True)
    status = models.CharField(_("status"), max_length=10, default="open", choices=[
        ("open", _("Open")), ("pending", _("Waiting for customer")), ("resolved", _("Resolved")),
        ("closed", _("Closed"))])
    status_reason = models.CharField(_("reason"), max_length=255, blank=True)

    class Meta:
        verbose_name = _("conversation")
        ordering = ["-last_message_at"]
        indexes = [models.Index(fields=["entity", "status", "assignee"]),
                   models.Index(fields=["channel", "customer_address"])]

    def __str__(self) -> str:
        return self.number or self.customer_address


class Message(VModel):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages",
                                     verbose_name=_("conversation"))
    direction = models.CharField(_("direction"), max_length=8, choices=[
        ("in", _("Received")), ("out", _("Sent")), ("note", _("Internal note"))])
    author = _user("author")
    body = models.TextField(_("message"))
    attachment_url = models.URLField(_("attachment"), max_length=500, blank=True)
    external_id = models.CharField(_("external id"), max_length=120, blank=True)
    delivery = models.CharField(_("delivery"), max_length=10, default="", blank=True, choices=[
        ("", "—"), ("sent", _("Sent")), ("manual", _("To send by hand")), ("failed", _("Failed"))])
    error = models.CharField(_("error"), max_length=255, blank=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [models.UniqueConstraint(fields=["conversation", "external_id"],
                                               condition=~models.Q(external_id=""), name="com_message_external")]

    def __str__(self) -> str:
        return self.body[:60]


# ── SD02 Press relations ──────────────────────────────────────────────────────────────────────


class MediaContact(VModel):
    """Journalist or media outlet (the person is a module-9 contact)."""

    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("journalist"))
    outlet = models.CharField(_("media outlet"), max_length=150)
    media_type = models.CharField(_("media type"), max_length=10, default="press", choices=[
        ("press", _("Press")), ("tv", _("Television")), ("radio", _("Radio")), ("online", _("Online media")),
        ("blogger", _("Blogger / influencer")), ("agency", _("News agency"))])
    beat = models.CharField(_("topics covered"), max_length=200, blank=True)
    lists = models.CharField(_("press lists"), max_length=200, blank=True,
                             help_text=_("Codes separated by commas, e.g. economie,tech"))
    is_active = models.BooleanField(_("active"), default=True)

    def __str__(self) -> str:
        return f"{self.contact} — {self.outlet}"


class PressRelease(VModel):
    FINAL = ("published", "cancelled")

    number = models.CharField(_("number"), max_length=40, blank=True)
    title = models.CharField(_("title"), max_length=200)
    summary = models.TextField(_("summary"), blank=True)
    body = models.TextField(_("text"))
    embargo_until = models.DateTimeField(_("embargo until"), null=True, blank=True)
    press_list = models.CharField(_("press list"), max_length=60, blank=True,
                                  help_text=_("Code of the media contacts' list; empty = every active contact"))
    spokesperson = _user("spokesperson")
    author = _user("author")
    approved_by = _user("approved by")
    approved_at = models.DateTimeField(_("approved at"), null=True, blank=True)
    published_at = models.DateTimeField(_("published at"), null=True, blank=True)
    link = models.URLField(_("link"), max_length=500, blank=True)
    sent_count = models.PositiveIntegerField(_("sent to"), default=0)
    status = models.CharField(_("status"), max_length=10, default="draft", choices=[
        ("draft", _("Draft")), ("in_review", _("In review")), ("approved", _("Approved")),
        ("published", _("Published")), ("cancelled", _("Cancelled"))])
    status_reason = models.CharField(_("reason"), max_length=255, blank=True)

    class Meta:
        verbose_name = _("press release")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.number or self.title


class PressDistribution(VModel):
    release = models.ForeignKey(PressRelease, on_delete=models.CASCADE, related_name="distributions",
                                verbose_name=_("press release"))
    media_contact = models.ForeignKey(MediaContact, on_delete=models.PROTECT, related_name="+",
                                      verbose_name=_("journalist"))
    email = models.EmailField(_("email"))
    sent_at = models.DateTimeField(_("sent at"), null=True, blank=True)
    error = models.CharField(_("error"), max_length=255, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["release", "media_contact"], name="com_distribution_once")]


class MediaCoverage(VModel):
    """A press article, report or post about the organisation (clipping)."""

    release = models.ForeignKey(PressRelease, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="coverage", verbose_name=_("press release"))
    outlet = models.CharField(_("media outlet"), max_length=150)
    title = models.CharField(_("title"), max_length=200)
    url = models.URLField(_("link"), max_length=500, blank=True)
    published_on = models.DateField(_("published on"))
    tone = models.CharField(_("tone"), max_length=8, default="neutral", choices=[
        ("positive", _("Positive")), ("neutral", _("Neutral")), ("negative", _("Negative"))])
    reach = models.PositiveIntegerField(_("estimated audience"), default=0)
    ad_value = money("advertising value equivalent")

    class Meta:
        ordering = ["-published_on"]

    def __str__(self) -> str:
        return self.title


# ── SD03 Internal communication ───────────────────────────────────────────────────────────────


class Announcement(VModel):
    FINAL = ("archived",)

    title = models.CharField(_("title"), max_length=200)
    body = models.TextField(_("text"))
    audience_units = models.JSONField(_("units"), default=list, blank=True,
                                      help_text=_("Unit ids; empty = the whole entity"))
    publish_from = models.DateTimeField(_("visible from"), null=True, blank=True)
    publish_until = models.DateTimeField(_("visible until"), null=True, blank=True)
    pinned = models.BooleanField(_("pinned"), default=False)
    requires_ack = models.BooleanField(_("read receipt required"), default=False)
    author = _user("author")
    published_at = models.DateTimeField(_("published at"), null=True, blank=True)
    status = models.CharField(_("status"), max_length=10, default="draft", choices=[
        ("draft", _("Draft")), ("published", _("Published")), ("archived", _("Archived"))])
    status_reason = models.CharField(_("reason"), max_length=255, blank=True)

    class Meta:
        verbose_name = _("announcement")
        ordering = ["-pinned", "-published_at"]

    def __str__(self) -> str:
        return self.title


class AnnouncementRead(VModel):
    announcement = models.ForeignKey(Announcement, on_delete=models.CASCADE, related_name="reads",
                                     verbose_name=_("announcement"))
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+",
                             verbose_name=_("reader"))
    acknowledged = models.BooleanField(_("acknowledged"), default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["announcement", "user"], name="com_read_once")]


# ── SD04 Brand ────────────────────────────────────────────────────────────────────────────────


class BrandAsset(VReference):
    """Brand book and image bank: logos, colours, fonts, templates, photos, videos, with usage rights."""

    kind = models.CharField(_("kind"), max_length=10, default="logo", choices=[
        ("logo", _("Logo")), ("color", _("Colour")), ("font", _("Font")), ("template", _("Template")),
        ("photo", _("Photo")), ("video", _("Video")), ("guideline", _("Brand guideline"))])
    file_url = models.URLField(_("file"), max_length=500, blank=True)
    value = models.CharField(_("value"), max_length=120, blank=True, help_text=_("e.g. #0B5FFF or Inter Bold"))
    tags = models.CharField(_("tags"), max_length=200, blank=True)
    rights = models.CharField(_("usage rights"), max_length=200, blank=True)
    credit = models.CharField(_("credit"), max_length=150, blank=True)
    rights_until = models.DateField(_("rights valid until"), null=True, blank=True)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="com_asset_code")]


# ── SD05 Communication plan ───────────────────────────────────────────────────────────────────


class CommunicationPlan(VModel):
    name = models.CharField(_("name"), max_length=200)
    year = models.PositiveSmallIntegerField(_("year"))
    objective = models.TextField(_("objectives"), blank=True)
    audiences = models.TextField(_("target audiences"), blank=True)
    key_messages = models.TextField(_("key messages"), blank=True)
    budget = money("budget")
    owner = _user("owner")
    status = models.CharField(_("status"), max_length=10, default="draft", choices=[
        ("draft", _("Draft")), ("active", _("Active")), ("closed", _("Closed"))])
    status_reason = models.CharField(_("reason"), max_length=255, blank=True)

    class Meta:
        ordering = ["-year"]

    def __str__(self) -> str:
        return self.name


class PlanAction(VModel):
    plan = models.ForeignKey(CommunicationPlan, on_delete=models.CASCADE, related_name="actions",
                             verbose_name=_("plan"))
    title = models.CharField(_("action"), max_length=200)
    channel = models.CharField(_("channel"), max_length=60, blank=True)
    audience = models.CharField(_("audience"), max_length=150, blank=True)
    due_on = models.DateField(_("due on"))
    owner = _user("owner")
    cost = money("cost")
    indicator = models.CharField(_("indicator"), max_length=150, blank=True)
    target_value = models.CharField(_("target"), max_length=60, blank=True)
    actual_value = models.CharField(_("result"), max_length=60, blank=True)
    state = models.CharField(_("progress"), max_length=10, default="todo", choices=[
        ("todo", _("To do")), ("doing", _("In progress")), ("done", _("Done")), ("dropped", _("Dropped"))])

    class Meta:
        ordering = ["due_on"]

    def __str__(self) -> str:
        return self.title
