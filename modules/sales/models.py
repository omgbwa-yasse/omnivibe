"""Sales documents (module 17): quotes, invoices and credit notes share one model, `SalesDocument`."""
from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import ZERO, SectorModel, money, qty


class SalesDocument(SectorModel):
    class Kind(models.TextChoices):
        QUOTE = "quote", _("Quote")
        ORDER = "order", _("Order")
        INVOICE = "invoice", _("Invoice")
        CREDIT_NOTE = "credit_note", _("Credit note")

    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        POSTED = "posted", _("Posted")            # quote sent / invoice validated
        ACCEPTED = "accepted", _("Accepted")      # quote only
        PARTIAL = "partial", _("Partially paid")
        PAID = "paid", _("Paid")
        CANCELLED = "cancelled", _("Cancelled")

    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices, default=Kind.INVOICE)
    number = models.CharField(_("number"), max_length=40, blank=True)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.DRAFT)
    customer = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="+", verbose_name=_("customer"))
    date = models.DateField(_("date"))
    due_date = models.DateField(_("due date"), null=True, blank=True)
    currency = models.CharField(_("currency"), max_length=3)
    origin = models.CharField(_("origin"), max_length=120, blank=True, help_text="Module and record that created it")
    source = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="derived")
    untaxed = money(_("untaxed amount"))
    tax = money(_("tax amount"))
    total = money(_("total"))
    paid = money(_("amount paid"))
    notes = models.TextField(_("notes"), blank=True)

    class Meta:
        verbose_name = _("sales document")
        ordering = ["-date", "-id"]
        constraints = [models.UniqueConstraint(fields=["entity", "kind", "number"], condition=~models.Q(number=""),
                                               name="sales_uniq_number")]

    @property
    def balance(self) -> Decimal:
        return self.total - self.paid

    def __str__(self) -> str:
        return self.number or f"{self.kind} #{self.pk}"


class SalesLine(SectorModel):
    document = models.ForeignKey(SalesDocument, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey("omni_products.Product", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")
    label = models.CharField(_("label"), max_length=255)
    quantity = qty(_("quantity"), default=Decimal("1"))
    unit_price = money(_("unit price"))
    discount_percent = models.DecimalField(_("discount %"), max_digits=5, decimal_places=2, default=ZERO)
    tax_rate = models.DecimalField(_("tax rate %"), max_digits=5, decimal_places=2, default=ZERO)
    subtotal = money(_("subtotal"), editable=False)

    class Meta:
        verbose_name = _("sales line")
        ordering = ["id"]


class Payment(SectorModel):
    document = models.ForeignKey(SalesDocument, on_delete=models.PROTECT, related_name="payments")
    date = models.DateField(_("date"))
    amount = money(_("amount"))
    method = models.CharField(_("method"), max_length=30, default="cash")
    reference = models.CharField(_("reference"), max_length=80, blank=True)

    class Meta:
        verbose_name = _("payment")
