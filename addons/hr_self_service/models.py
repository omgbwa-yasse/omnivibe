"""A change of the employee file asked by the employee, decided by HR."""
from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity


class ChangeRequest(models.Model):
    class State(models.TextChoices):
        PENDING = "pending", _("En attente")
        APPROVED = "approved", _("Validée")
        REJECTED = "rejected", _("Refusée")
        CANCELLED = "cancelled", _("Annulée")

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="+")
    field = models.CharField(max_length=40)
    old_value = models.TextField(blank=True)
    new_value = models.TextField(blank=True)
    note = models.CharField(max_length=300, blank=True)
    state = models.CharField(max_length=10, choices=State.choices, default=State.PENDING)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")
    decided_at = models.DateTimeField(null=True, blank=True)
    reason = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.employee_id} {self.field} {self.state}"
