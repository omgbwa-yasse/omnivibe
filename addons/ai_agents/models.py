from __future__ import annotations

from django.conf import settings
from django.db import models

from omni.core.models import Entity


class Agent(models.Model):
    """A standing instruction given to the AI, run on a schedule with its owner's rights."""

    class Frequency(models.TextChoices):
        HOURLY = "hourly", "Toutes les heures"
        DAILY = "daily", "Chaque jour"
        WEEKLY = "weekly", "Chaque semaine"
        MONTHLY = "monthly", "Chaque mois"
        MANUAL = "manual", "Sur demande (quand on le tague)"

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_agents")
    name = models.CharField(max_length=80)
    # Tag in a conversation: « @veille-courrier » (unique for its owner in the entity).
    handle = models.SlugField(max_length=40, blank=True)
    instructions = models.TextField()
    frequency = models.CharField(max_length=10, choices=Frequency.choices, default=Frequency.DAILY)
    hour = models.PositiveSmallIntegerField(default=8)  # local hour for daily / weekly / monthly
    weekday = models.PositiveSmallIntegerField(default=0)  # 0 = Monday, for weekly
    is_active = models.BooleanField(default=True)
    next_run_at = models.DateTimeField(null=True, blank=True, db_index=True)
    last_run_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name", "id"]

    def __str__(self) -> str:
        return self.name


class Run(models.Model):
    class Status(models.TextChoices):
        DONE = "done", "Terminé"
        WAITING = "waiting", "Action à confirmer"
        FAILED = "failed", "Échec"

    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, related_name="runs")
    started_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=Status.choices)
    answer = models.TextField(blank=True)
    conversation_id = models.IntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at", "-id"]

    def __str__(self) -> str:
        return f"{self.agent} · {self.started_at:%Y-%m-%d %H:%M}"
