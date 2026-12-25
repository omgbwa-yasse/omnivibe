from __future__ import annotations

from django.conf import settings
from django.db import models

from modules.projects.models import Project
from omni.core.models import Entity


class Portfolio(models.Model):
    """A portfolio (or programme) groups projects that serve the same objective."""

    class Kind(models.TextChoices):
        PORTFOLIO = "portfolio", "Portefeuille"
        PROGRAM = "program", "Programme"

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.PORTFOLIO)
    name = models.CharField(max_length=120)
    objective = models.TextField(blank=True)  # strategic goal the projects serve
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    projects = models.ManyToManyField(Project, blank=True, related_name="portfolios")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name
