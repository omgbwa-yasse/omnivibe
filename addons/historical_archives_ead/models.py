"""OAI datestamps, import journal, harvest journal."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class OaiStamp(models.Model):
    """Last change of a unit as harvesters see it; kept when the unit leaves the portal (deleted record)."""
    entity_id = models.IntegerField(db_index=True)
    unit_id = models.IntegerField(unique=True)
    set_spec = models.CharField(max_length=40, blank=True)
    datestamp = models.DateTimeField(db_index=True)
    deleted = models.BooleanField(default=False)

    class Meta:
        ordering = ["datestamp", "unit_id"]

    def __str__(self) -> str:
        return f"oai {self.unit_id}"


class ImportJob(models.Model):
    entity_id = models.IntegerField(db_index=True)
    kind = models.CharField(max_length=4)                # ead | eac
    filename = models.CharField(max_length=255, blank=True)
    dry_run = models.BooleanField(default=False)
    ok = models.BooleanField(default=False)
    report = models.JSONField(default=dict)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-at"]

    def __str__(self) -> str:
        return f"{self.kind} {self.filename}"


class Harvest(models.Model):
    entity_id = models.IntegerField(db_index=True)
    verb = models.CharField(max_length=20)
    prefix = models.CharField(max_length=20, blank=True)
    returned = models.PositiveIntegerField(default=0)
    error = models.CharField(max_length=30, blank=True)
    visitor = models.CharField(max_length=16, blank=True)
    at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-at"]

    def __str__(self) -> str:
        return f"{self.verb} {self.at:%Y-%m-%d %H:%M}"


@receiver(post_save, sender="omni_historical_archives.DescriptionUnit")
def _stamp(sender, instance, **kwargs):
    from .oai import restamp
    restamp(instance)
