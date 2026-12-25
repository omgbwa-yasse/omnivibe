"""Construction (module 62): sites, bills of quantities, progress statements, subcontracts, site diary,
material issues. Payment follows the progress statements (situations de travaux)."""
from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, currency, money, unique_code

QTY = dict(max_digits=14, decimal_places=3, default=Decimal("0"))


class WorkUnit(VReference):
    """Unit of measure of works (m², m³, ml, kg, u, forfait)."""
    class Meta(VReference.Meta):
        constraints = [unique_code("btp_workunit")]


class Site(VModel):
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        IN_PROGRESS = "in_progress", _("In progress")
        SUSPENDED = "suspended", _("Suspended")
        RECEIVED = "received", _("Handed over (provisional acceptance)")
        CLOSED = "closed", _("Closed (final acceptance)")

    FINAL = ("closed",)
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=200)
    client = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                               verbose_name=_("client (project owner)"))
    project = models.ForeignKey("omni_projects.Project", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", verbose_name=_("project (module 13)"))
    address = models.CharField(_("address"), max_length=255, blank=True)
    planned_start = models.DateField(_("planned start"), null=True, blank=True)
    planned_end = models.DateField(_("planned end"), null=True, blank=True)
    contract_amount = money("contract amount (excl. tax)", editable=False)
    currency = currency()
    tax_rate = models.DecimalField(_("tax rate %"), max_digits=5, decimal_places=2, default=Decimal("19.25"))
    retention_rate = models.DecimalField(_("retention %"), max_digits=5, decimal_places=2, default=Decimal("5"))
    advance_amount = money("start-up advance")
    received_on = models.DateField(_("provisional acceptance"), null=True, blank=True, editable=False)
    guarantee_end = models.DateField(_("end of guarantee period"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.PLANNED,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["code"]
        constraints = [unique_code("btp_site")]

    def __str__(self) -> str:
        return f"{self.code} {self.name}"


class Estimate(VModel):
    """Bill of quantities (devis quantitatif et estimatif); accepted, it becomes the contract amount."""
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SENT = "sent", _("Sent")
        ACCEPTED = "accepted", _("Accepted")
        REFUSED = "refused", _("Refused")

    FINAL = ("accepted", "refused")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="estimates")
    title = models.CharField(_("title"), max_length=200)
    total = money("total excl. tax", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)


class EstimateLine(VModel):
    estimate = models.ForeignKey(Estimate, on_delete=models.CASCADE, related_name="lines")
    lot = models.CharField(_("lot"), max_length=80, blank=True, help_text=_("e.g. Gros œuvre, Plomberie"))
    code = models.CharField(_("item"), max_length=20)
    description = models.CharField(_("description"), max_length=255)
    unit = models.ForeignKey(WorkUnit, on_delete=models.PROTECT, related_name="+")
    quantity = models.DecimalField(_("quantity"), **QTY)
    unit_price = money("unit price")
    amount = money("amount", editable=False)

    def save(self, *args, **kwargs):
        from .services import line_amount, recompute_estimate
        self.amount = line_amount(self.quantity, self.unit_price)
        super().save(*args, **kwargs)
        recompute_estimate(self.estimate)

    class Meta:
        ordering = ["lot", "code"]
        constraints = [models.UniqueConstraint(fields=["estimate", "code"], name="btp_estimate_item_unique")]


class ProgressStatement(VModel):
    """Monthly progress statement: cumulative quantities done → amount due for the period."""
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        VALIDATED = "validated", _("Validated by the client")
        INVOICED = "invoiced", _("Invoiced")

    FINAL = ("invoiced",)
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="statements")
    period_end = models.DateField(_("period end"))
    cumulative = money("cumulative works", editable=False)
    previous = money("previous cumulative", editable=False)
    period_amount = money("works of the period", editable=False)
    retention = money("retention", editable=False)
    advance_recovery = money("advance recovery", editable=False)
    net_untaxed = money("net excl. tax", editable=False)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["site", "period_end"]
        constraints = [models.UniqueConstraint(fields=["site", "period_end"], name="btp_one_statement_per_period")]


class StatementLine(VModel):
    statement = models.ForeignKey(ProgressStatement, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey(EstimateLine, on_delete=models.PROTECT, related_name="+")
    cumulative_quantity = models.DecimalField(_("cumulative quantity done"), **QTY)
    cumulative_amount = money("cumulative amount", editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["statement", "item"], name="btp_statement_item_unique")]


class Subcontract(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        ACTIVE = "active", _("Active")
        COMPLETED = "completed", _("Completed")
        TERMINATED = "terminated", _("Terminated")

    FINAL = ("completed", "terminated")
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="subcontracts")
    subcontractor = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    scope = models.CharField(_("scope of work"), max_length=255)
    amount = money("amount")
    retention_rate = models.DecimalField(_("retention %"), max_digits=5, decimal_places=2, default=Decimal("5"))
    approved_by_client = models.BooleanField(_("approved by the client"), default=False)
    paid = money("paid", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(paid__lte=models.F("amount")), name="btp_sub_paid_le")]


class SiteDiary(VModel):
    """Site diary (journal de chantier): one entry per day."""
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="diary")
    date = models.DateField(_("date"))
    weather = models.CharField(_("weather"), max_length=60, blank=True)
    workforce = models.PositiveIntegerField(_("workers on site"), default=0)
    works_done = models.TextField(_("works done"), blank=True)
    incidents = models.TextField(_("incidents / safety"), blank=True)
    visitors = models.TextField(_("visits"), blank=True)

    class Meta:
        ordering = ["-date"]
        constraints = [models.UniqueConstraint(fields=["site", "date"], name="btp_one_diary_per_day")]


class MaterialIssue(VModel):
    """Material taken from stock for a site (module 19, consumption)."""
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="material_issues")
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    quantity = models.DecimalField(_("quantity"), max_digits=14, decimal_places=3)
    date = models.DateField(_("date"))
    stock_move_id = models.PositiveBigIntegerField(null=True, blank=True, editable=False)
