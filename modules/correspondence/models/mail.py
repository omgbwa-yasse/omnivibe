"""Mail register (docs/06-classes.md). State changes go through `services.mail` only."""
from __future__ import annotations

from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel, Unit


class Mail(OmniModel):
    class Direction(models.TextChoices):
        INCOMING = "in", _("Incoming")
        OUTGOING = "out", _("Outgoing")

    class Channel(models.TextChoices):
        POST = "post", _("Post")
        EMAIL = "email", _("Email")
        HAND = "hand", _("Hand delivered")
        COURIER = "courier", _("Courier")

    class Priority(models.TextChoices):
        NORMAL = "normal", _("Normal")
        URGENT = "urgent", _("Urgent")

    class Status(models.TextChoices):
        REGISTERED = "registered", _("Registered")
        ASSIGNED = "assigned", _("Assigned")
        IN_PROGRESS = "in_progress", _("In progress")
        ANSWERED = "answered", _("Answered")
        CLOSED = "closed", _("Closed")
        DISMISSED = "dismissed", _("Dismissed")

    FINAL = (Status.CLOSED, Status.DISMISSED)

    number = models.CharField(_("number"), max_length=40, editable=False)
    direction = models.CharField(_("direction"), max_length=3, choices=Direction.choices)
    date = models.DateField(_("date"), default=timezone.localdate)
    correspondent = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="mails",
                                      verbose_name=_("correspondent"))
    subject = models.CharField(_("subject"), max_length=255)
    their_reference = models.CharField(_("their reference"), max_length=100, blank=True)
    channel = models.CharField(_("channel"), max_length=10, choices=Channel.choices, default=Channel.POST)
    priority = models.CharField(_("priority"), max_length=10, choices=Priority.choices, default=Priority.NORMAL)
    confidential = models.BooleanField(_("confidential"), default=False)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.REGISTERED,
                              editable=False)
    assigned_unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT, related_name="mails",
                                      verbose_name=_("assigned unit"))
    due_on = models.DateField(_("answer due by"), null=True, blank=True)
    in_reply_to = models.OneToOneField("self", null=True, blank=True, on_delete=models.PROTECT,
                                       related_name="reply", verbose_name=_("in reply to"))
    summary = models.TextField(_("summary"), blank=True)
    # The mail comes (or goes) with a digital copy — a scan, an e-mail, a file — attached to its record
    # (core attachments, stored in the space assigned to the correspondence). Paper only: unchecked.
    has_digital_copy = models.BooleanField(_("digital attachment"), default=False)
    dismissal_reason = models.TextField(_("dismissal reason"), blank=True, editable=False)
    closed_at = models.DateTimeField(_("closed at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("mail")
        verbose_name_plural = _("mails")
        ordering = ["-date", "-number"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], name="uniq_mail_number"),
            models.CheckConstraint(condition=~Q(status="dismissed") | ~Q(dismissal_reason=""),
                                   name="mail_dismissed_has_reason"),
            models.CheckConstraint(condition=Q(due_on__isnull=True) | Q(due_on__gte=models.F("date")),
                                   name="mail_due_after_date"),
            models.CheckConstraint(
                condition=~Q(status__in=["assigned", "in_progress"]) | Q(assigned_unit__isnull=False),
                name="mail_assigned_has_unit"),
        ]
        indexes = [
            models.Index(fields=["entity", "status"]),
            models.Index(fields=["entity", "due_on"]),
            models.Index(fields=["entity", "assigned_unit", "status"]),
        ]

    def __str__(self) -> str:
        return f"{self.number} {self.subject}"

    @property
    def is_final(self) -> bool:
        return self.status in self.FINAL

    @property
    def overdue(self) -> bool:
        return bool(self.due_on and self.due_on < timezone.localdate()
                    and self.status in (self.Status.REGISTERED, self.Status.ASSIGNED, self.Status.IN_PROGRESS))
