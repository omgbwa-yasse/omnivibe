"""One message per appointment and kind (confirmation, reminder, cancellation)."""
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity


class AppointmentMessage(models.Model):
    class Kind(models.TextChoices):
        CONFIRMATION = "confirmation", _("Confirmation")
        REMINDER = "reminder", _("Rappel")
        CANCELLATION = "cancellation", _("Annulation")

    class State(models.TextChoices):
        SENT = "sent", _("Envoyé")
        FAILED = "failed", _("En échec")
        NO_PHONE = "no_phone", _("Sans numéro")

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    appointment = models.ForeignKey("omni_appointments.Appointment", on_delete=models.CASCADE, related_name="+")
    kind = models.CharField(max_length=12, choices=Kind.choices)
    phone = models.CharField(max_length=40, blank=True)
    body = models.CharField(max_length=480, blank=True)
    message_id = models.IntegerField(null=True, blank=True)
    state = models.CharField(max_length=10, choices=State.choices, default=State.FAILED)
    error = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["appointment", "kind"], name="appt_sms_once")]

    def __str__(self) -> str:
        return f"{self.kind} {self.phone}"
