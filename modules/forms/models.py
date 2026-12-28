"""Module 143 Formulaires: form builder (fields, pages, conditions), public submissions handled as a queue,
anti-spam, consent and retention. Other modules (website, CRM, contacts, workflows) react to the
`forms.submission.received` event through their add-ons."""

from __future__ import annotations

import secrets

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, unique_code


def _slug() -> str:
    return secrets.token_urlsafe(8).lower().replace("_", "").replace("-", "")[:10]


class FormCategory(VReference):
    """Catégorie de formulaire (contact, devis, candidature, inscription, enquête…)."""

    class Meta(VReference.Meta):
        constraints = [unique_code("forms_category")]


class Form(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PUBLISHED = "published", _("Published")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    LOCKED = ("submissions_count",)

    code = models.SlugField(_("code"), max_length=40)
    name = models.CharField(_("name"), max_length=200)
    category = models.ForeignKey(
        FormCategory, null=True, blank=True, on_delete=models.PROTECT, related_name="forms", verbose_name=_("category")
    )
    description = models.TextField(_("introduction"), blank=True)
    slug = models.SlugField(
        _("public address"), max_length=40, unique=True, default=_slug, help_text=_("Public address: /f/<address>")
    )
    submit_label = models.CharField(_("submit button"), max_length=60, default="Envoyer")
    success_message = models.CharField(
        _("thank-you message"), max_length=300, default="Merci, votre réponse a bien été enregistrée."
    )
    redirect_url = models.URLField(_("redirect after sending"), max_length=500, blank=True)
    notify_emails = models.CharField(_("notify (emails, comma separated)"), max_length=500, blank=True)
    max_submissions = models.PositiveIntegerField(_("maximum answers (0 = no limit)"), default=0)
    close_at = models.DateTimeField(_("closes at"), null=True, blank=True)
    one_per_email = models.BooleanField(_("one answer per email"), default=False)
    ask_consent = models.BooleanField(_("ask personal-data consent"), default=True)
    consent_text = models.CharField(
        _("consent text"), max_length=500, default="J'accepte que mes données soient utilisées pour traiter ma demande."
    )
    retention_days = models.PositiveIntegerField(_("keep answers (days, 0 = module default)"), default=0)
    allowed_origins = models.JSONField(
        _("allowed websites"), default=list, blank=True, help_text=_("Empty = any website")
    )
    target = models.CharField(
        _("send answers to"), max_length=30, blank=True, help_text=_("Filled by the add-ons: crm, contacts, workflows…")
    )
    target_ref = models.CharField(
        _("target reference"),
        max_length=60,
        blank=True,
        help_text=_("e.g. the code of the workflow or of the CRM source"),
    )
    submissions_count = models.PositiveIntegerField(_("answers"), default=0, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT)
    status_reason = models.CharField(_("reason"), max_length=255, blank=True)
    published_at = models.DateTimeField(_("published at"), null=True, blank=True, editable=False)

    class Meta:
        ordering = ["name"]
        constraints = [unique_code("forms_form")]

    def __str__(self) -> str:
        return self.name


class FormField(VModel):
    class Kind(models.TextChoices):
        TEXT = "text", _("Short text")
        TEXTAREA = "textarea", _("Long text")
        EMAIL = "email", _("Email")
        PHONE = "phone", _("Phone")
        NUMBER = "number", _("Whole number")
        DECIMAL = "decimal", _("Decimal number")
        DATE = "date", _("Date")
        TIME = "time", _("Time")
        DATETIME = "datetime", _("Date and time")
        URL = "url", _("Web address")
        SELECT = "select", _("Drop-down list")
        RADIO = "radio", _("Single choice")
        CHECKBOXES = "checkboxes", _("Multiple choice")
        CHECKBOX = "checkbox", _("Yes / no box")
        RATING = "rating", _("Rating (1–5 stars)")
        SCALE = "scale", _("Scale (0–10)")
        COUNTRY = "country", _("Country")
        HIDDEN = "hidden", _("Hidden field")
        HEADING = "heading", _("Heading (display only)")
        PARAGRAPH = "paragraph", _("Paragraph (display only)")

    DISPLAY = ("heading", "paragraph")
    CHOICES = ("select", "radio", "checkboxes")

    form = models.ForeignKey(Form, on_delete=models.CASCADE, related_name="fields", verbose_name=_("form"))
    order = models.PositiveIntegerField(_("order"), default=0)
    key = models.SlugField(_("technical name"), max_length=60)
    label = models.CharField(_("label"), max_length=300)
    kind = models.CharField(_("type"), max_length=12, choices=Kind.choices, default=Kind.TEXT)
    required = models.BooleanField(_("required"), default=False)
    placeholder = models.CharField(_("placeholder"), max_length=200, blank=True)
    help_text = models.CharField(_("help"), max_length=300, blank=True)
    options = models.JSONField(_("choices"), default=list, blank=True, help_text='["Oui", "Non"]')
    default = models.CharField(_("default value"), max_length=200, blank=True)
    min_value = models.DecimalField(_("minimum"), max_digits=14, decimal_places=2, null=True, blank=True)
    max_value = models.DecimalField(_("maximum"), max_digits=14, decimal_places=2, null=True, blank=True)
    max_length = models.PositiveIntegerField(_("maximum length"), default=0)
    pattern = models.CharField(_("pattern (regular expression)"), max_length=200, blank=True)
    page = models.PositiveSmallIntegerField(_("page"), default=1)
    width = models.CharField(
        _("width"), max_length=5, default="full", choices=[("full", _("Full")), ("half", _("Half"))]
    )
    visible_if = models.JSONField(
        _("shown only if"),
        default=dict,
        blank=True,
        help_text='{"field": "sujet", "equals": "Devis"} ou {"field": "x", "in": ["a", "b"]}',
    )
    maps_to = models.CharField(
        _("maps to"),
        max_length=40,
        blank=True,
        help_text=_("Contact or lead field filled by this answer: name, email, phone, company…"),
    )

    class Meta:
        ordering = ["form", "page", "order", "id"]
        constraints = [models.UniqueConstraint(fields=["form", "key"], name="forms_field_key")]

    def __str__(self) -> str:
        return self.label


class Submission(VModel):
    class Status(models.TextChoices):
        RECEIVED = "received", _("Received")
        IN_PROGRESS = "in_progress", _("In progress")
        DONE = "done", _("Done")
        REJECTED = "rejected", _("Rejected")
        SPAM = "spam", _("Spam")

    FINAL = ("done", "rejected", "spam")
    LOCKED = ("data", "ip_hash")

    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    form = models.ForeignKey(Form, on_delete=models.PROTECT, related_name="submissions", verbose_name=_("form"))
    data = models.JSONField(_("answers"), default=dict, editable=False)
    email = models.EmailField(_("email"), blank=True, editable=False)
    source = models.CharField(
        _("source"),
        max_length=20,
        default="web",
        choices=[("web", _("Public page")), ("website", _("Website")), ("api", _("API")), ("manual", _("Typed in"))],
    )
    page_url = models.CharField(_("page"), max_length=500, blank=True, editable=False)
    origin = models.CharField(_("website"), max_length=200, blank=True, editable=False)
    ip_hash = models.CharField(max_length=64, blank=True, editable=False)
    consent = models.BooleanField(_("consent given"), default=False, editable=False)
    contact = models.ForeignKey(
        "omni_contacts.Contact",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name=_("contact"),
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name=_("handled by"),
    )
    linked_ref = models.CharField(
        _("created record"),
        max_length=120,
        blank=True,
        editable=False,
        help_text=_("Set by the add-ons, e.g. crm/leads/12"),
    )
    anonymized_at = models.DateTimeField(_("anonymized at"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.RECEIVED)
    status_reason = models.CharField(_("reason"), max_length=255, blank=True)

    class Meta:
        ordering = ["-id"]
        indexes = [
            models.Index(fields=["form", "status"], name="forms_sub_form_status"),
            models.Index(fields=["entity", "created_at"], name="forms_sub_entity_created"),
        ]
