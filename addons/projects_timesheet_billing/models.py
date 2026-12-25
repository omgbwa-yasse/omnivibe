from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q

from omni.core.models import Entity


class Billing(models.Model):
    """Who pays the project's time, at which default rate."""

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    project = models.OneToOneField("omni_projects.Project", on_delete=models.CASCADE, related_name="time_billing")
    customer = models.ForeignKey(
        "omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    hourly_rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    def __str__(self) -> str:
        return f"{self.project_id}"


class Rate(models.Model):
    billing = models.ForeignKey(Billing, on_delete=models.CASCADE, related_name="rates")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    hourly_rate = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["billing", "user"], name="tsb_rate_unique")]

    def __str__(self) -> str:
        return f"{self.user_id}: {self.hourly_rate}"


class TimeEntry(models.Model):
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    project = models.ForeignKey("omni_projects.Project", on_delete=models.CASCADE, related_name="time_entries")
    link = models.ForeignKey(
        "omni_projects.ProjectTask", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    date = models.DateField()
    hours = models.DecimalField(max_digits=5, decimal_places=2)
    note = models.CharField(max_length=255, blank=True)
    billable = models.BooleanField(default=True)
    rate = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal(0))
    invoice = models.ForeignKey(
        "omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        constraints = [models.CheckConstraint(condition=Q(hours__gt=0), name="tsb_hours_positive")]

    def __str__(self) -> str:
        return f"{self.user_id} {self.date} {self.hours}h"
