from __future__ import annotations

from django.conf import settings
from django.db import models

from modules.projects.models import Project
from omni.core.models import Entity


class Request(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Soumise"
        APPROVED = "approved", "Approuvée"
        REJECTED = "rejected", "Refusée"

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    title = models.CharField(max_length=200)
    need = models.TextField()  # problem to solve / expected benefits
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    estimated_budget = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    wished_start = models.DateField(null=True, blank=True)
    wished_end = models.DateField(null=True, blank=True)
    # Scoring by the PMO, 1–5 each (risk: 5 = low risk); total on 20.
    value = models.PositiveSmallIntegerField(null=True, blank=True)
    urgency = models.PositiveSmallIntegerField(null=True, blank=True)
    alignment = models.PositiveSmallIntegerField(null=True, blank=True)
    risk = models.PositiveSmallIntegerField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SUBMITTED)
    decision_note = models.TextField(blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    project = models.ForeignKey(Project, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["status", "-created_at"]

    def __str__(self) -> str:
        return self.title

    @property
    def score(self) -> int | None:
        parts = [self.value, self.urgency, self.alignment, self.risk]
        return sum(parts) if all(p is not None for p in parts) else None
