"""Each sending of a payment link: to whom, by which channel, and whether it left."""
from django.conf import settings
from django.db import models

from omni.core.models import Entity


class LinkSending(models.Model):
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    payment = models.ForeignKey("omni_payments.Payment", on_delete=models.CASCADE, related_name="+")
    channel = models.CharField(max_length=10)
    to = models.CharField(max_length=254)
    body = models.TextField()
    status = models.CharField(max_length=10, default="sent")
    error = models.CharField(max_length=255, blank=True)
    sent_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.channel} {self.to}"
