"""Marketing (module 24): mailing lists and consent, dynamic segments, message templates, email / SMS / WhatsApp
campaigns with approval and A/B test, recipients with open, click and unsubscribe tracking, suppression list,
content calendar (social networks included), campaign costs and return on investment (docs/06-classes.md).
People are module-9 contacts or module-142 leads: never copied."""

from __future__ import annotations

import secrets
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money

CHANNELS = [("email", _("Email")), ("sms", _("SMS")), ("whatsapp", _("WhatsApp"))]
CONTENT_CHANNELS = [
    ("facebook", _("Facebook")), ("instagram", _("Instagram")), ("linkedin", _("LinkedIn")), ("x", _("X (Twitter)")),
    ("tiktok", _("TikTok")), ("youtube", _("YouTube")), ("blog", _("Blog / website")), ("email", _("Email")),
    ("sms", _("SMS")), ("whatsapp", _("WhatsApp")), ("press", _("Press")), ("print", _("Print / poster")),
    ("radio", _("Radio")), ("event", _("Event"))]


def _token() -> str:
    return secrets.token_urlsafe(16)


def _user(verbose: str) -> models.ForeignKey:
    return models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                             related_name="+", verbose_name=_(verbose))


# ── SD01 Audiences ────────────────────────────────────────────────────────────────────────────


class MailingList(VReference):
    """Subscription list (newsletter, offers, events): the proof of consent of its subscribers (RG03)."""

    description = models.TextField(_("description"), blank=True)
    is_public = models.BooleanField(_("shown on the preference page"), default=True)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="mkt_list_code")]


class Subscription(VModel):
    mailing_list = models.ForeignKey(MailingList, on_delete=models.PROTECT, related_name="subscriptions",
                                     verbose_name=_("list"))
    contact = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", verbose_name=_("contact"))
    lead = models.ForeignKey("omni_crm.Lead", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                             verbose_name=_("lead"))
    email = models.EmailField(_("email"), blank=True)
    phone = models.CharField(_("phone"), max_length=40, blank=True)
    name = models.CharField(_("name"), max_length=150, blank=True)
    source = models.CharField(_("source"), max_length=60, blank=True, help_text=_("Form, import, event…"))
    consent_at = models.DateTimeField(_("consent given at"), null=True, blank=True)
    unsubscribed_at = models.DateTimeField(_("unsubscribed at"), null=True, blank=True)
    token = models.CharField(_("token"), max_length=40, default=_token, editable=False, unique=True)
    status = models.CharField(_("status"), max_length=14, default="subscribed", choices=[
        ("subscribed", _("Subscribed")), ("unsubscribed", _("Unsubscribed")), ("bounced", _("Bounced"))])

    class Meta:
        indexes = [models.Index(fields=["entity", "email"]), models.Index(fields=["mailing_list", "status"])]

    def __str__(self) -> str:
        return self.email or self.phone or self.name


class Segment(VReference):
    """Dynamic audience: rules evaluated at sending time on contacts or on CRM leads (RG02)."""

    base = models.CharField(_("people"), max_length=10, default="contacts", choices=[
        ("contacts", _("Contacts")), ("leads", _("CRM leads"))])
    rules = models.JSONField(_("rules"), default=list, blank=True,
                             help_text=_('All must match, e.g. [{"field": "city", "op": "equals", "value": "Douala"}]'))
    last_count = models.PositiveIntegerField(_("last count"), default=0, editable=False)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="mkt_segment_code")]


class Suppression(VModel):
    """Do-not-contact list (unsubscribed from everything, bounced, complaint): never sent to (RG04)."""

    email = models.EmailField(_("email"), blank=True)
    phone = models.CharField(_("phone"), max_length=40, blank=True)
    reason = models.CharField(_("reason"), max_length=12, default="unsubscribe", choices=[
        ("unsubscribe", _("Unsubscribed")), ("bounce", _("Hard bounce")), ("complaint", _("Complaint")),
        ("manual", _("Added by hand"))])
    note = models.CharField(_("note"), max_length=255, blank=True)

    class Meta:
        indexes = [models.Index(fields=["entity", "email"]), models.Index(fields=["entity", "phone"])]

    def __str__(self) -> str:
        return self.email or self.phone


# ── SD02 Messages ─────────────────────────────────────────────────────────────────────────────


class MessageTemplate(VReference):
    channel = models.CharField(_("channel"), max_length=10, choices=CHANNELS, default="email")
    subject = models.CharField(_("subject"), max_length=200, blank=True)
    body = models.TextField(_("message"), help_text=_(
        "Variables: {{ name }}, {{ first_name }}, {{ company }}, {{ unsubscribe_url }}, {{ entity }}"))

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="mkt_template_code")]


# ── SD03 Campaigns ────────────────────────────────────────────────────────────────────────────


class Campaign(VModel):
    FINAL = ("sent", "cancelled")

    number = models.CharField(_("number"), max_length=40, blank=True)
    name = models.CharField(_("name"), max_length=200)
    code = models.SlugField(_("tracking code"), max_length=60, blank=True,
                            help_text=_("UTM campaign: links leads and won deals to the campaign"))
    objective = models.CharField(_("objective"), max_length=12, default="leads", choices=[
        ("awareness", _("Awareness")), ("leads", _("Lead generation")), ("sales", _("Sales")),
        ("loyalty", _("Loyalty")), ("event", _("Event invitation")), ("information", _("Information"))])
    channel = models.CharField(_("channel"), max_length=10, choices=CHANNELS, default="email")
    segment = models.ForeignKey(Segment, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("segment"))
    mailing_list = models.ForeignKey(MailingList, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                     verbose_name=_("list"))
    template = models.ForeignKey(MessageTemplate, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                 verbose_name=_("template"))
    subject = models.CharField(_("subject"), max_length=200, blank=True)
    body = models.TextField(_("message"), blank=True)
    sender_name = models.CharField(_("sender name"), max_length=120, blank=True)
    reply_to = models.EmailField(_("reply to"), blank=True)
    ab_test = models.BooleanField(_("A/B test"), default=False)
    subject_b = models.CharField(_("subject B"), max_length=200, blank=True)
    body_b = models.TextField(_("message B"), blank=True)
    ab_split = models.PositiveSmallIntegerField(_("share sent version B (%)"), default=50)
    ab_winner = models.CharField(_("winning version"), max_length=1, blank=True)
    scheduled_at = models.DateTimeField(_("send at"), null=True, blank=True)
    budget = money("budget")
    owner = _user("owner")
    approved_by = _user("approved by")
    approved_at = models.DateTimeField(_("approved at"), null=True, blank=True)
    sent_at = models.DateTimeField(_("sent at"), null=True, blank=True)
    recipients_count = models.PositiveIntegerField(_("recipients"), default=0)
    sent_count = models.PositiveIntegerField(_("sent"), default=0)
    failed_count = models.PositiveIntegerField(_("failed"), default=0)
    opened_count = models.PositiveIntegerField(_("opened"), default=0)
    clicked_count = models.PositiveIntegerField(_("clicked"), default=0)
    unsubscribed_count = models.PositiveIntegerField(_("unsubscribed"), default=0)
    leads_count = models.PositiveIntegerField(_("leads"), default=0)
    revenue = money("revenue won")
    cost = money("cost")
    status = models.CharField(_("status"), max_length=12, default="draft", choices=[
        ("draft", _("Draft")), ("to_approve", _("To approve")), ("approved", _("Approved")),
        ("scheduled", _("Scheduled")), ("sent", _("Sent")), ("cancelled", _("Cancelled"))])
    status_reason = models.CharField(_("reason"), max_length=255, blank=True)

    class Meta:
        verbose_name = _("campaign")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.number or self.name


class CampaignRecipient(VModel):
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="recipients",
                                 verbose_name=_("campaign"))
    contact = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+", verbose_name=_("contact"))
    lead = models.ForeignKey("omni_crm.Lead", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                             verbose_name=_("lead"))
    subscription = models.ForeignKey(Subscription, null=True, blank=True, on_delete=models.SET_NULL,
                                     related_name="+", verbose_name=_("subscription"))
    name = models.CharField(_("name"), max_length=150, blank=True)
    address = models.CharField(_("email or phone"), max_length=200)
    variant = models.CharField(_("version"), max_length=1, default="A")
    token = models.CharField(_("token"), max_length=40, default=_token, editable=False, unique=True)
    state = models.CharField(_("delivery"), max_length=8, default="queued", choices=[
        ("queued", _("Queued")), ("sent", _("Sent")), ("failed", _("Failed")), ("bounced", _("Bounced"))])
    error = models.CharField(_("error"), max_length=255, blank=True)
    sent_at = models.DateTimeField(_("sent at"), null=True, blank=True)
    opened_at = models.DateTimeField(_("first opened at"), null=True, blank=True)
    open_count = models.PositiveIntegerField(_("opens"), default=0)
    clicked_at = models.DateTimeField(_("first click at"), null=True, blank=True)
    click_count = models.PositiveIntegerField(_("clicks"), default=0)
    unsubscribed_at = models.DateTimeField(_("unsubscribed at"), null=True, blank=True)
    created_lead = models.ForeignKey("omni_crm.Lead", null=True, blank=True, on_delete=models.SET_NULL,
                                     related_name="+", verbose_name=_("lead created"))

    class Meta:
        constraints = [models.UniqueConstraint(fields=["campaign", "address"], name="mkt_recipient_once")]

    def __str__(self) -> str:
        return self.address


class TrackedLink(VModel):
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="links",
                                 verbose_name=_("campaign"))
    url = models.URLField(_("address"), max_length=500)
    clicks = models.PositiveIntegerField(_("clicks"), default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["campaign", "url"], name="mkt_link_once")]

    def __str__(self) -> str:
        return self.url


class CampaignCost(VModel):
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="costs", verbose_name=_("campaign"))
    label = models.CharField(_("label"), max_length=150)
    on = models.DateField(_("date"))
    amount = money("amount")
    supplier = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="+", verbose_name=_("supplier"))

    def __str__(self) -> str:
        return self.label


# ── SD04 Content calendar ─────────────────────────────────────────────────────────────────────


class ContentItem(VModel):
    """One publication of the content calendar: post, article, poster, radio spot… (F12)."""

    FINAL = ("published", "cancelled")

    title = models.CharField(_("title"), max_length=200)
    channel = models.CharField(_("channel"), max_length=10, choices=CONTENT_CHANNELS, default="facebook")
    campaign = models.ForeignKey(Campaign, null=True, blank=True, on_delete=models.SET_NULL, related_name="contents",
                                 verbose_name=_("campaign"))
    publish_on = models.DateField(_("publication date"))
    publish_time = models.TimeField(_("time"), null=True, blank=True)
    body = models.TextField(_("text"), blank=True)
    asset_url = models.URLField(_("visual or file"), max_length=500, blank=True)
    hashtags = models.CharField(_("hashtags"), max_length=255, blank=True)
    author = _user("author")
    reviewer = _user("approved by")
    approved_at = models.DateTimeField(_("approved at"), null=True, blank=True)
    published_url = models.URLField(_("published at (link)"), max_length=500, blank=True)
    reach = models.PositiveIntegerField(_("reach"), default=0)
    engagements = models.PositiveIntegerField(_("engagements"), default=0)
    status = models.CharField(_("status"), max_length=10, default="idea", choices=[
        ("idea", _("Idea")), ("draft", _("Draft")), ("in_review", _("In review")), ("approved", _("Approved")),
        ("published", _("Published")), ("cancelled", _("Cancelled"))])
    status_reason = models.CharField(_("reason"), max_length=255, blank=True)

    class Meta:
        verbose_name = _("content")
        ordering = ["publish_on", "publish_time"]

    def __str__(self) -> str:
        return self.title


def zero() -> Decimal:
    return Decimal("0")
