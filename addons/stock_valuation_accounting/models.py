from django.db import models

from modules.stock.models import StockMove


class Posting(models.Model):
    move = models.OneToOneField(StockMove, on_delete=models.CASCADE, related_name="valuation_posting")
    entity_id = models.IntegerField(db_index=True)
    state = models.CharField(max_length=8, default="posted")  # posted | blocked
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    entry_id = models.CharField(max_length=64, blank=True)
    entry_number = models.CharField(max_length=40, blank=True)
    error = models.CharField(max_length=255, blank=True)
    at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-at"]

    def __str__(self) -> str:
        return f"{self.move_id} {self.state}"
