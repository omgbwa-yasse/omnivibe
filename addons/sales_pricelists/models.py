from django.db import models

from omni.core.models import Entity


class PriceList(models.Model):
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    name = models.CharField(max_length=120)
    is_default = models.BooleanField(default=False)
    active = models.BooleanField(default=True)
    valid_from = models.DateField(null=True, blank=True)
    valid_to = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-is_default", "name"]

    def __str__(self) -> str:
        return self.name


class Item(models.Model):
    pricelist = models.ForeignKey(PriceList, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        "omni_products.Product", null=True, blank=True, on_delete=models.CASCADE, related_name="+"
    )  # empty = every article
    min_quantity = models.DecimalField(max_digits=14, decimal_places=3, default=1)
    price = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    class Meta:
        ordering = ["product_id", "min_quantity"]

    def __str__(self) -> str:
        return f"{self.pricelist} · {self.product or 'tous'} ≥ {self.min_quantity}"


class Assignment(models.Model):
    pricelist = models.ForeignKey(PriceList, on_delete=models.CASCADE, related_name="assignments")
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.CASCADE, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["customer"], name="sales_pricelists_one_per_customer")]

    def __str__(self) -> str:
        return f"{self.customer} → {self.pricelist}"
