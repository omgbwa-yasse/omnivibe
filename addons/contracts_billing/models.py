from django.db import models

from omni.core.models import Entity


class Installment(models.Model):
    class State(models.TextChoices):
        PLANNED = "planned", "Prévue"
        INVOICED = "invoiced", "Facturée"
        CANCELLED = "cancelled", "Annulée"

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    contract = models.ForeignKey("omni_contracts.Contract", on_delete=models.CASCADE, related_name="installments")
    due_on = models.DateField()
    period_end = models.DateField()
    amount = models.DecimalField(max_digits=16, decimal_places=2)
    state = models.CharField(max_length=10, choices=State.choices, default=State.PLANNED)
    invoice = models.ForeignKey(
        "omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )

    class Meta:
        ordering = ["due_on"]
        constraints = [models.UniqueConstraint(fields=["contract", "due_on"], name="cb_installment_unique")]

    def __str__(self) -> str:
        return f"{self.contract_id} {self.due_on}"
