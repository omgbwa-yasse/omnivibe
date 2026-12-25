"""Trace of every document the link handled: the entry it produced, or the reason it could not be posted."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity


class Posting(models.Model):
    KINDS = [("invoice", _("Customer invoice")), ("credit_note", _("Credit note")),
             ("cancel", _("Cancellation")), ("reception", _("Supplier reception"))]
    STATES = [("done", _("posted")), ("failed", _("failed"))]

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    source = models.CharField(max_length=10)                    # sales | purchases
    object_id = models.CharField(max_length=40)                 # SalesDocument / PurchaseOrder pk
    ref = models.CharField(max_length=80)                       # source_ref of the entry (idempotence)
    kind = models.CharField(max_length=12, choices=KINDS)
    label = models.CharField(max_length=200, blank=True)
    amount = models.DecimalField(max_digits=16, decimal_places=2, default=0)
    entry = models.ForeignKey("omni_accounting.JournalEntry", null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="+")
    state = models.CharField(max_length=8, choices=STATES, default="failed")
    error = models.CharField(max_length=300, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [models.UniqueConstraint(fields=["entity", "source", "ref"], name="asp_posting_once")]

    def __str__(self) -> str:
        return f"{self.source}:{self.ref} {self.state}"
