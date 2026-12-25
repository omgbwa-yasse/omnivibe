"""Access profiles of module 2 (F05): named sets of rights of one application, given to positions.

A profile never bypasses the permission engine: giving it to a position creates ordinary Grant rows
(omni.core.models.Grant), each one linked to the assignment that created it (ProfileGrant). Changing the
profile's rights updates those grants; removing the assignment removes them. Grants given by hand are never
touched.
"""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity, Grant, Position


class AccessProfile(models.Model):
    class Level(models.TextChoices):
        ADMIN = "admin", _("Administrator")
        MANAGER = "manager", _("Manager")
        READER = "reader", _("Reader")
        CUSTOM = "custom", _("Custom")

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    module = models.CharField(max_length=60, help_text="Application (manifest name), e.g. garage")
    code = models.SlugField(max_length=60)
    label = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    level = models.CharField(max_length=10, choices=Level.choices, default=Level.CUSTOM)
    permissions = models.JSONField(default=list, blank=True, help_text="module.action names of this module")
    is_system = models.BooleanField(default=False, help_text="Generated from the manifest; it cannot be deleted.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "module", "code"], name="access_profile_unique")]
        ordering = ["module", "code"]

    def __str__(self) -> str:
        return f"{self.module} · {self.label}"


class ProfileAssignment(models.Model):
    """A position holds a profile, over the whole entity or over its own unit."""
    position = models.ForeignKey(Position, on_delete=models.CASCADE, related_name="profile_assignments")
    profile = models.ForeignKey(AccessProfile, on_delete=models.CASCADE, related_name="assignments")
    scope = models.CharField(max_length=10, choices=Grant.Scope.choices, default=Grant.Scope.ENTITY)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["position", "profile"], name="profile_assignment_unique")]

    def __str__(self) -> str:
        return f"{self.profile} → {self.position}"


class ProfileGrant(models.Model):
    """A Grant created by a profile assignment (so that it can be updated or removed with it)."""
    assignment = models.ForeignKey(ProfileAssignment, on_delete=models.CASCADE, related_name="grants")
    grant = models.OneToOneField(Grant, on_delete=models.CASCADE, related_name="profile_link")

    def __str__(self) -> str:
        return f"{self.assignment} · {self.grant_id}"
