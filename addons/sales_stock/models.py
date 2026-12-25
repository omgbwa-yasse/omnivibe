"""One row per sales document handled by the link: what left (or came back to) the stock, or why not."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity


class StockIssue(models.Model):
    KINDS = [("issue", _("Issue")), ("return", _("Return"))]
    STATES = [("done", _("done")), ("failed", _("failed")), ("skipped", _("nothing to move"))]

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    document = models.ForeignKey("omni_sales.SalesDocument", on_delete=models.CASCADE, related_name="+")
    kind = models.CharField(max_length=8, choices=KINDS)
    state = models.CharField(max_length=8, choices=STATES)
    moves = models.PositiveIntegerField(default=0)
    error = models.CharField(max_length=300, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [models.UniqueConstraint(fields=["document", "kind"], name="sales_stock_once")]

    def __str__(self) -> str:
        return f"{self.document} {self.kind} {self.state}"
