"""One page read in the viewer."""
from __future__ import annotations

from django.conf import settings
from django.db import models


class Consultation(models.Model):
    entity_id = models.IntegerField(db_index=True)
    unit = models.ForeignKey("omni_historical_archives.DescriptionUnit", on_delete=models.CASCADE, related_name="+")
    digital_object = models.ForeignKey("omni_historical_archives.DigitalObject", on_delete=models.CASCADE,
                                       related_name="+")
    channel = models.CharField(max_length=6)            # staff | portal
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    visitor = models.CharField(max_length=16, blank=True)   # hashed address on the portal
    at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-at"]

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"
