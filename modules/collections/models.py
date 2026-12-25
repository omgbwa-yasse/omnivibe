"""Module 126 — debt collection: reminder scenarios and steps, one case per customer with overdue items,
reminders, payment promises (and negotiated plans), disputes, hand-over to litigation. Receivables are read from
the posted, unmatched lines of the customer accounts of module 25 (read only)."""
from __future__ import annotations

from typing import Any

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel

USER = settings.AUTH_USER_MODEL
MONEY: dict[str, Any] = {"max_digits": 20, "decimal_places": 4}


class Channel(models.TextChoices):
    EMAIL = "email", _("Email")
    SMS = "sms", _("SMS")
    LETTER = "letter", _("Letter")
    CALL = "call", _("Phone call")


class Scenario(OmniModel):
    name = models.CharField(_("name"), max_length=120)
    is_default = models.BooleanField(_("default scenario"), default=False)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["-is_default", "name"]
        verbose_name = _("reminder scenario")

    def __str__(self) -> str:
        return self.name


class Step(OmniModel):
    scenario = models.ForeignKey(Scenario, on_delete=models.CASCADE, related_name="steps")
    level = models.PositiveSmallIntegerField(_("level"))
    days_after_due = models.PositiveSmallIntegerField(_("days after the oldest due date"))
    channel = models.CharField(_("channel"), max_length=8, choices=Channel.choices, default=Channel.EMAIL)
    subject = models.CharField(_("subject"), max_length=200)
    body = models.TextField(_("text"))
    escalate = models.BooleanField(_("propose litigation after this step"), default=False)

    class Meta:
        ordering = ["scenario", "level"]
        constraints = [models.UniqueConstraint(fields=["scenario", "level"], name="collections_step_level")]


class Case(OmniModel):
    class Status(models.TextChoices):
        ACTIVE = "active", _("Reminders running")
        PROMISED = "promised", _("Payment promised")
        DISPUTED = "disputed", _("In dispute")
        LEGAL = "legal", _("Handed over to litigation")
        CLOSED = "closed", _("Closed")

    OPEN = ("active", "promised", "disputed", "legal")
    partner_ref = models.CharField(_("customer reference"), max_length=64)
    email = models.EmailField(_("reminder email"), blank=True)
    partner_name = models.CharField(_("customer"), max_length=200)
    scenario = models.ForeignKey(Scenario, on_delete=models.PROTECT, related_name="cases")
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.ACTIVE)
    level = models.PositiveSmallIntegerField(_("last reminder level"), default=0)
    balance = models.DecimalField(_("balance"), default=0, **MONEY)
    overdue = models.DecimalField(_("overdue"), default=0, **MONEY)
    oldest_due = models.DateField(_("oldest due date"), null=True, blank=True)
    suggest_legal = models.BooleanField(_("litigation proposed"), default=False)
    assigned_to = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    legal_reason = models.TextField(_("reason of the hand-over"), blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    note = models.TextField(_("note"), blank=True)

    class Meta:
        ordering = ["-overdue"]
        verbose_name = _("collection case")
        constraints = [models.UniqueConstraint(fields=["entity", "partner_ref"], condition=~Q(status="closed"),
                                               name="collections_one_open_case")]
        indexes = [models.Index(fields=["entity", "status"])]

    def __str__(self) -> str:
        return self.partner_name or self.partner_ref


class Reminder(OmniModel):
    class State(models.TextChoices):
        TO_SEND = "to_send", _("To send")
        SENT = "sent", _("Sent")
        CANCELLED = "cancelled", _("Cancelled")

    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name="reminders")
    level = models.PositiveSmallIntegerField(_("level"))
    channel = models.CharField(_("channel"), max_length=8, choices=Channel.choices)
    date = models.DateField(_("date"))
    amount = models.DecimalField(_("overdue amount"), **MONEY)
    subject = models.CharField(_("subject"), max_length=200)
    body = models.TextField(_("text"))
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.TO_SEND)
    sent_at = models.DateTimeField(null=True, blank=True)
    sent_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    sent_to = models.CharField(_("sent to"), max_length=254, blank=True)
    error = models.CharField(_("last sending error"), max_length=255, blank=True)

    class Meta:
        ordering = ["-date", "-level"]
        constraints = [models.UniqueConstraint(fields=["case", "level"], name="collections_one_reminder_per_level")]


class Promise(OmniModel):
    class State(models.TextChoices):
        OPEN = "open", _("Open")
        KEPT = "kept", _("Kept")
        BROKEN = "broken", _("Broken")
        CANCELLED = "cancelled", _("Cancelled")

    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name="promises")
    amount = models.DecimalField(_("amount promised"), **MONEY)
    due_on = models.DateField(_("promised for"))
    baseline_overdue = models.DecimalField(_("overdue when promised"), **MONEY)
    plan_ref = models.CharField(_("payment plan"), max_length=40, blank=True)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.OPEN)
    note = models.CharField(_("note"), max_length=300, blank=True)

    class Meta:
        ordering = ["due_on"]


class Dispute(OmniModel):
    class State(models.TextChoices):
        OPEN = "open", _("Open")
        RESOLVED = "resolved", _("Resolved")

    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name="disputes")
    amount = models.DecimalField(_("amount disputed"), **MONEY)
    reason = models.TextField(_("reason"))
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.OPEN)
    resolution = models.TextField(_("resolution"), blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
