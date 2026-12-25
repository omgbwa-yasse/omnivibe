"""One SMS / WhatsApp sending per collection reminder."""
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity


class SmsReminder(models.Model):
    class State(models.TextChoices):
        SENT = "sent", _("Envoyé")
        FAILED = "failed", _("En échec")
        NO_PHONE = "no_phone", _("Sans numéro")

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    reminder = models.OneToOneField("omni_collections.Reminder", on_delete=models.CASCADE, related_name="sms")
    channel = models.CharField(max_length=10, default="sms")
    phone = models.CharField(max_length=40, blank=True)
    body = models.TextField(blank=True)
    payment_id = models.CharField(max_length=40, blank=True)
    link = models.CharField(max_length=255, blank=True)
    message_id = models.IntegerField(null=True, blank=True)
    state = models.CharField(max_length=10, choices=State.choices, default=State.FAILED)
    error = models.CharField(max_length=255, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return f"{self.phone} {self.state}"
