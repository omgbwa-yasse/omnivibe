from django.conf import settings
from django.db import models

from omni.core.models import Entity


class Package(models.Model):
    """The DSF of one fiscal year: identification, then a frozen snapshot of the statements, then the filing."""

    class State(models.TextChoices):
        DRAFT = "draft", "Brouillon"
        FROZEN = "frozen", "Figée"
        FILED = "filed", "Déposée"

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    fiscal_year = models.OneToOneField("omni_accounting.FiscalYear", on_delete=models.PROTECT, related_name="dsf")
    state = models.CharField(max_length=10, choices=State.choices, default=State.DRAFT)
    niu = models.CharField("numéro d'identifiant unique", max_length=20, blank=True)
    rccm = models.CharField("registre du commerce", max_length=40, blank=True)
    activity = models.CharField("activité principale", max_length=150, blank=True)
    tax_centre = models.CharField("centre des impôts", max_length=100, blank=True)
    regime = models.CharField("régime fiscal", max_length=30, blank=True, default="réel")
    snapshot = models.JSONField(default=dict, blank=True)
    frozen_at = models.DateTimeField(null=True, blank=True)
    frozen_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    reference = models.CharField(max_length=60, blank=True)
    filed_on = models.DateField(null=True, blank=True)
    filed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"DSF {self.fiscal_year_id}"
