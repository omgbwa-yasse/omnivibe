from django.conf import settings
from django.db import models

from omni.core.models import Entity


class Tender(models.Model):
    class State(models.TextChoices):
        DRAFT = "draft", "Brouillon"
        OPEN = "open", "Ouvert"
        AWARDED = "awarded", "Attribué"
        CANCELLED = "cancelled", "Annulé"

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    number = models.CharField(max_length=30)
    title = models.CharField(max_length=200)
    deadline = models.DateField(null=True, blank=True)
    state = models.CharField(max_length=10, choices=State.choices, default=State.DRAFT)
    order = models.ForeignKey(
        "omni_purchases.PurchaseOrder", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], name="purchases_tender_number")]

    def __str__(self) -> str:
        return f"{self.number} {self.title}"


class Line(models.Model):
    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(
        "omni_products.Product", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    label = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=14, decimal_places=3, default=1)

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        return self.label


class Bid(models.Model):
    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name="bids")
    supplier = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    invited_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    lead_days = models.PositiveIntegerField(null=True, blank=True)
    notes = models.CharField(max_length=500, blank=True)
    total = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    class Meta:
        ordering = ["id"]
        constraints = [models.UniqueConstraint(fields=["tender", "supplier"], name="purchases_tender_one_bid")]

    def __str__(self) -> str:
        return f"{self.tender.number} · {self.supplier}"


class BidLine(models.Model):
    bid = models.ForeignKey(Bid, on_delete=models.CASCADE, related_name="lines")
    line = models.ForeignKey(Line, on_delete=models.CASCADE, related_name="+")
    unit_price = models.DecimalField(max_digits=18, decimal_places=2)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["bid", "line"], name="purchases_tender_bidline")]

    def __str__(self) -> str:
        return f"{self.bid_id}:{self.line_id} {self.unit_price}"
