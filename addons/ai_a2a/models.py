from django.conf import settings
from django.db import models

from addons.ai_agents.models import Agent
from omni.core.models import Entity


class Openness(models.Model):
    """Who may hand a task to an agent: its owner only (default), or every colleague of the entity."""

    class Scope(models.TextChoices):
        OWNER = "owner", "Son propriétaire seulement"
        ENTITY = "entity", "Toute l'entité"

    agent = models.OneToOneField(Agent, on_delete=models.CASCADE, related_name="a2a")
    scope = models.CharField(max_length=10, choices=Scope.choices, default=Scope.OWNER)


class Delegation(models.Model):
    """A task handed by the assistant (or an agent) to another agent, and its answer."""

    class Status(models.TextChoices):
        DONE = "done", "Terminée"
        WAITING = "waiting", "Action à confirmer"
        REFUSED = "refused", "Refusée"
        FAILED = "failed", "Échec"

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    from_agent = models.ForeignKey(Agent, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    to_agent = models.ForeignKey(Agent, null=True, on_delete=models.SET_NULL, related_name="delegations")
    handle = models.CharField(max_length=40)
    task = models.TextField()
    depth = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(max_length=10, choices=Status.choices)
    answer = models.TextField(blank=True)
    conversation_id = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
