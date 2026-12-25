"""A bank account of module 13 linked to an automatic feed."""
from __future__ import annotations

from django.conf import settings
from django.db import models


class BankFeed(models.Model):
    account = models.OneToOneField("omni_treasury.CashAccount", on_delete=models.CASCADE, related_name="+")
    entity_id = models.IntegerField(db_index=True)
    provider = models.CharField(max_length=12)
    external_account = models.CharField(max_length=120, blank=True)   # account id at the aggregator
    active = models.BooleanField(default=True)
    last_fetch = models.DateTimeField(null=True, blank=True)
    last_until = models.DateField(null=True, blank=True)              # transactions read up to this day
    last_count = models.PositiveIntegerField(default=0)
    last_error = models.CharField(max_length=300, blank=True)
    linked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"
