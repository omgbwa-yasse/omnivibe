from __future__ import annotations

from django.conf import settings
from django.db import models

from modules.projects.models import Project


class Item(models.Model):
    """A risk (may happen) or an issue (has happened) of a project — the « R » and « I » of a RAID log."""

    class Kind(models.TextChoices):
        RISK = "risk", "Risque"
        ISSUE = "issue", "Problème"

    class Status(models.TextChoices):
        OPEN = "open", "Ouvert"
        TREATING = "treating", "En traitement"
        CLOSED = "closed", "Clos"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="raid_items")
    kind = models.CharField(max_length=5, choices=Kind.choices, default=Kind.RISK)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    probability = models.PositiveSmallIntegerField(default=3)  # 1–5 (an issue is certain: 5)
    impact = models.PositiveSmallIntegerField(default=3)  # 1–5
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    response = models.TextField(blank=True)  # mitigation / action plan
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["status", "-created_at"]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} · {self.title}"

    @property
    def score(self) -> int:
        return self.probability * self.impact
