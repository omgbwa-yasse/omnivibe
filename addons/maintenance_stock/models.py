from django.db import models

from modules.maintenance.models import PartUsage, SparePart


class PartLink(models.Model):
    part = models.OneToOneField(SparePart, on_delete=models.CASCADE, related_name="stock_link")
    product = models.ForeignKey("omni_products.Product", on_delete=models.CASCADE, related_name="+")

    def __str__(self) -> str:
        return f"{self.part} → {self.product}"


class Issue(models.Model):
    usage = models.OneToOneField(PartUsage, on_delete=models.CASCADE, related_name="stock_issue")
    entity_id = models.IntegerField(db_index=True)
    state = models.CharField(max_length=8, default="issued")  # issued | blocked
    move = models.ForeignKey("omni_stock.StockMove", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    error = models.CharField(max_length=255, blank=True)
    at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-at"]

    def __str__(self) -> str:
        return f"{self.usage_id} {self.state}"
