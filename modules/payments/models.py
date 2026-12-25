"""Payments (module 28): methods, payments in and out, allocations to documents, batches, receipts, refunds."""
from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, currency, money


class PaymentMethod(VReference):
    """Payment method (T1 configurable type): it carries the treasury account, fees and limits."""
    class Kind(models.TextChoices):
        CASH = "cash", _("Cash")
        MOBILE_MONEY = "mobile_money", _("Mobile money")
        CARD = "card", _("Card")
        BANK_TRANSFER = "bank_transfer", _("Bank transfer")
        CHEQUE = "cheque", _("Cheque")
        OTHER = "other", _("Other")

    kind = models.CharField(_("kind"), max_length=15, choices=Kind.choices, default=Kind.CASH)
    account = models.ForeignKey("omni_treasury.CashAccount", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", verbose_name=_("treasury account"))
    fee_rate = models.DecimalField(_("fee %"), max_digits=5, decimal_places=2, default=Decimal("0"))
    fee_fixed = money("fixed fee")
    requires_reference = models.BooleanField(_("operator reference required"), default=False)
    min_amount = money("minimum amount")
    max_amount = money("maximum amount", null=True, blank=True)

    class Meta(VReference.Meta):
        verbose_name, verbose_name_plural = _("payment method"), _("payment methods")
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="uniq_payments_method_code")]


class Payment(VModel):
    class Direction(models.TextChoices):
        IN = "in", _("Received")
        OUT = "out", _("Paid out")

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        CONFIRMED = "confirmed", _("Confirmed")
        FAILED = "failed", _("Failed")
        CANCELLED = "cancelled", _("Cancelled")
        REFUNDED = "refunded", _("Refunded")
        VOIDED = "voided", _("Voided after confirmation")

    FINAL = ("failed", "cancelled", "refunded", "voided")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    direction = models.CharField(_("direction"), max_length=3, choices=Direction.choices, default=Direction.IN)
    date = models.DateField(_("date"))
    method = models.ForeignKey(PaymentMethod, on_delete=models.PROTECT, related_name="payments",
                               verbose_name=_("method"))
    amount = money("amount")
    currency = currency()
    fee = money("fee", editable=False)
    party = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                              related_name="+", verbose_name=_("payer or payee"))
    reference = models.CharField(_("operator reference"), max_length=100, blank=True)
    source = models.CharField(_("business module"), max_length=60, blank=True)
    source_ref = models.CharField(_("business object"), max_length=60, blank=True)
    label = models.CharField(_("label"), max_length=255, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PENDING,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)
    confirmed_at = models.DateTimeField(null=True, blank=True, editable=False)
    refunded_amount = money("refunded", editable=False)
    movement_ref = models.CharField(_("treasury movement"), max_length=40, blank=True, editable=False)
    receipt_number = models.CharField(_("receipt number"), max_length=40, blank=True, editable=False)
    batch = models.ForeignKey("PaymentBatch", null=True, blank=True, on_delete=models.PROTECT,
                              related_name="payments", verbose_name=_("batch"))

    class Meta:
        verbose_name, verbose_name_plural = _("payment"), _("payments")
        ordering = ["-date", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""),
                                    name="uniq_payments_payment_number"),
            models.UniqueConstraint(fields=["entity", "receipt_number"], condition=~Q(receipt_number=""),
                                    name="uniq_payments_receipt_number"),
            models.UniqueConstraint(fields=["entity", "method", "reference"],
                                    condition=~Q(reference="") & Q(status__in=["confirmed", "refunded"]),
                                    name="uniq_payments_operator_reference"),
            models.CheckConstraint(condition=Q(amount__gt=0), name="payments_amount_positive"),
            models.CheckConstraint(condition=Q(refunded_amount__lte=models.F("amount")),
                                   name="payments_refund_le_amount"),
        ]
        indexes = [models.Index(fields=["entity", "source", "source_ref"]),
                   models.Index(fields=["entity", "status", "date"])]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"

    @property
    def refundable(self) -> Decimal:
        return self.amount - self.refunded_amount

    @property
    def allocated(self) -> Decimal:
        return sum((a.amount for a in self.allocations.all()), Decimal("0"))


class PaymentAllocation(VModel):
    """One document settled by a payment (invoice, bill, rent...): a payment may settle several (RG08)."""
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name="allocations",
                                verbose_name=_("payment"))
    source = models.CharField(_("business module"), max_length=60)
    source_ref = models.CharField(_("business object"), max_length=60)
    label = models.CharField(_("document"), max_length=255, blank=True)
    amount = money("amount")

    class Meta:
        verbose_name, verbose_name_plural = _("allocation"), _("allocations")
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="payments_allocation_positive"),
                       models.UniqueConstraint(fields=["payment", "source", "source_ref"],
                                               name="uniq_payments_allocation_document")]
        indexes = [models.Index(fields=["entity", "source", "source_ref"])]

    def __str__(self) -> str:
        return self.label or f"{self.source}:{self.source_ref}"


class PaymentBatch(VModel):
    """A batch of payments confirmed together (supplier run, salary advances...): F06."""
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        CONFIRMED = "confirmed", _("Confirmed")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("confirmed", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    label = models.CharField(_("label"), max_length=255)
    date = models.DateField(_("date"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)
    confirmed_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name, verbose_name_plural = _("payment batch"), _("payment batches")
        ordering = ["-date", "-id"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""),
                                               name="uniq_payments_batch_number")]

    def __str__(self) -> str:
        return self.number or self.label


class Refund(VModel):
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name="refunds")
    date = models.DateField(_("date"))
    amount = money("amount")
    reason = models.TextField(_("reason"))
    movement_ref = models.CharField(_("treasury movement"), max_length=40, blank=True, editable=False)

    class Meta:
        verbose_name, verbose_name_plural = _("refund"), _("refunds")
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="payments_refund_positive")]
