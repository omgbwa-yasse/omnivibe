"""SYCEBNL add-on of Accounting (25): accounts of non-profit entities (associations, NGOs, foundations,
religious bodies) — restricted funds and grants with their use, and the minimal cash system (SMT) of
the smallest entities."""

from __future__ import annotations

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, currency, money, unique_code


class CashCategory(VReference):
    """Heading of the minimal cash system: membership fees, gifts, grants, rent, salaries…"""

    kind = models.CharField(_("kind"), max_length=8, choices=[("receipt", _("Receipt")), ("payment", _("Payment"))])
    account_code = models.CharField(_("accounting account"), max_length=20, blank=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("sycebnl_cash_category")]


class Grant(VModel):
    """Restricted resource (grant, earmarked gift, legacy) to be used for a stated purpose;
    what is not used at year end is carried forward as « fonds dédiés »."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Agreement being signed")
        ACTIVE = "active", _("In use")
        CLOSED = "closed", _("Closed (final report sent)")

    FINAL = ("closed",)
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("purpose"), max_length=200)
    donor = models.ForeignKey(
        "omni_contacts.Contact", on_delete=models.PROTECT, related_name="+", verbose_name=_("donor / funder")
    )
    kind = models.CharField(
        _("kind"),
        max_length=12,
        default="grant",
        choices=[
            ("grant", _("Operating grant")),
            ("investment", _("Investment grant")),
            ("gift", _("Earmarked gift")),
            ("legacy", _("Legacy")),
        ],
    )
    amount = money("amount granted")
    currency = currency()
    start = models.DateField(_("from"))
    end = models.DateField(_("until"))
    received = money("received", editable=False)
    used = money("used", editable=False)
    report_due = models.DateField(_("report due"), null=True, blank=True)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["code"]
        constraints = [
            unique_code("sycebnl_grant"),
            models.CheckConstraint(condition=Q(end__gte=models.F("start")), name="sycebnl_grant_dates"),
        ]

    def __str__(self) -> str:
        return f"{self.code} {self.name}"


class GrantMovement(VModel):
    """A payment received from the funder, or an expense charged to the grant."""

    class Kind(models.TextChoices):
        RECEIPT = "receipt", _("Funds received")
        USE = "use", _("Expense charged")
        REFUND = "refund", _("Refund to the funder")

    grant = models.ForeignKey(Grant, on_delete=models.PROTECT, related_name="movements")
    kind = models.CharField(_("kind"), max_length=8, choices=Kind.choices)
    date = models.DateField(_("date"))
    amount = money("amount")
    label = models.CharField(_("label"), max_length=200)
    budget_line = models.CharField(_("line of the funder's budget"), max_length=80, blank=True)
    reference = models.CharField(_("supporting document"), max_length=80, blank=True)

    class Meta:
        ordering = ["-date"]
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="sycebnl_movement_positive")]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        from .services import after_movement  # RG02

        after_movement(self)


class CashEntry(VModel):
    """Line of the minimal cash system (SMT) book: receipts and payments, cash or bank."""

    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    date = models.DateField(_("date"))
    category = models.ForeignKey(CashCategory, on_delete=models.PROTECT, related_name="+")
    label = models.CharField(_("label"), max_length=200)
    amount = money("amount")
    means = models.CharField(
        _("means"),
        max_length=6,
        default="cash",
        choices=[("cash", _("Cash")), ("bank", _("Bank")), ("mobile", _("Mobile money"))],
    )
    grant = models.ForeignKey(Grant, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    reference = models.CharField(_("supporting document"), max_length=80, blank=True)

    class Meta:
        ordering = ["date", "id"]
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="sycebnl_cash_positive")]
