"""Module 30 — fixed assets: categories, assets and components, depreciation plan, disposals, revaluations,
physical inventories. Postings go through the public interface of module 25 (`post_entry`)."""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel, OmniReferenceModel

USER = settings.AUTH_USER_MODEL
MONEY: dict[str, Any] = {"max_digits": 20, "decimal_places": 4}
ZERO = Decimal("0")


class Method(models.TextChoices):
    LINEAR = "linear", _("Straight-line")
    DECLINING = "declining", _("Declining balance")
    NONE = "none", _("Not depreciated")


class Category(OmniReferenceModel):
    """T1 — the category carries the accounts, the method and the default duration."""
    asset_account = models.CharField(_("asset account"), max_length=20)
    depreciation_account = models.CharField(_("accumulated depreciation account"), max_length=20)
    expense_account = models.CharField(_("depreciation expense account"), max_length=20)
    disposal_expense_account = models.CharField(_("account of the book value of disposals"), max_length=20,
                                                default="81")
    disposal_income_account = models.CharField(_("account of disposal proceeds"), max_length=20, default="82")
    method = models.CharField(_("method"), max_length=10, choices=Method.choices, default=Method.LINEAR)
    years = models.PositiveSmallIntegerField(_("useful life (years)"), default=5)

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("asset category")

    def in_use(self) -> bool:
        return self.assets.exists()


class Asset(OmniModel):
    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        IN_SERVICE = "in_service", _("In service")
        DISPOSED = "disposed", _("Sold")
        SCRAPPED = "scrapped", _("Scrapped")

    number = models.CharField(_("inventory number"), max_length=40, blank=True)
    name = models.CharField(_("name"), max_length=200)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="assets")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="components",
                               verbose_name=_("main asset (component approach)"))
    state = models.CharField(_("state"), max_length=12, choices=State.choices, default=State.DRAFT)
    acquisition_date = models.DateField(_("acquisition date"))
    in_service_date = models.DateField(_("date put in service"), null=True, blank=True)
    cost = models.DecimalField(_("acquisition cost"), **MONEY)
    salvage_value = models.DecimalField(_("residual value"), default=ZERO, **MONEY)
    revaluation = models.DecimalField(_("revaluation differences"), default=ZERO, **MONEY)
    method = models.CharField(_("method"), max_length=10, choices=Method.choices, default=Method.LINEAR)
    years = models.PositiveSmallIntegerField(_("useful life (years)"), default=5)
    supplier = models.CharField(_("supplier"), max_length=200, blank=True)
    invoice_reference = models.CharField(_("invoice"), max_length=80, blank=True)
    serial_number = models.CharField(_("serial number"), max_length=80, blank=True)
    location = models.CharField(_("location"), max_length=200, blank=True)
    holder = models.CharField(_("person responsible"), max_length=200, blank=True)
    unit_id = models.BigIntegerField(_("unit"), null=True, blank=True)
    section_code = models.CharField(_("analytic section"), max_length=40, blank=True)
    disposal_date = models.DateField(_("disposal date"), null=True, blank=True)
    disposal_price = models.DecimalField(_("sale price"), null=True, blank=True, **MONEY)
    disposal_reason = models.CharField(_("reason"), max_length=300, blank=True)
    disposal_result = models.DecimalField(_("gain or loss"), null=True, blank=True, **MONEY)
    disposal_entry = models.CharField(_("disposal entry"), max_length=40, blank=True)
    note = models.TextField(_("note"), blank=True)

    class Meta:
        ordering = ["-acquisition_date", "number"]
        verbose_name = _("fixed asset")
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], condition=~models.Q(number=""),
                                    name="fixed_assets_unique_number"),
            models.CheckConstraint(condition=models.Q(cost__gt=0), name="fixed_assets_cost_positive"),
        ]
        indexes = [models.Index(fields=["entity", "state"])]

    def __str__(self) -> str:
        return f"{self.number} {self.name}".strip()

    @property
    def gross(self) -> Decimal:
        return self.cost + self.revaluation


class DepreciationLine(OmniModel):
    """One year of the plan; `posted` lines are frozen, `planned` ones are recomputed (RG03)."""
    class State(models.TextChoices):
        PLANNED = "planned", _("Planned")
        POSTED = "posted", _("Posted")

    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="plan")
    year = models.PositiveSmallIntegerField(_("year"))
    date = models.DateField(_("date"))
    amount = models.DecimalField(_("depreciation"), **MONEY)
    cumulative = models.DecimalField(_("accumulated depreciation"), **MONEY)
    book_value = models.DecimalField(_("net book value"), **MONEY)
    state = models.CharField(_("state"), max_length=8, choices=State.choices, default=State.PLANNED)
    entry_id = models.UUIDField(null=True, blank=True)
    entry_number = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["asset", "date"]
        verbose_name = _("depreciation line")
        indexes = [models.Index(fields=["entity", "state", "date"])]


class Revaluation(OmniModel):
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="revaluations")
    date = models.DateField(_("date"))
    previous_value = models.DecimalField(_("book value before"), **MONEY)
    new_value = models.DecimalField(_("new value"), **MONEY)
    reason = models.CharField(_("reason"), max_length=300)
    entry_number = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["-date"]


class Inventory(OmniModel):
    class State(models.TextChoices):
        OPEN = "open", _("In progress")
        CLOSED = "closed", _("Closed")

    name = models.CharField(_("name"), max_length=200)
    date = models.DateField(_("date"))
    location = models.CharField(_("location counted"), max_length=200, blank=True)
    state = models.CharField(_("state"), max_length=8, choices=State.choices, default=State.OPEN)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-date"]
        verbose_name = _("physical inventory")


class Count(OmniModel):
    class Status(models.TextChoices):
        PENDING = "pending", _("To check")
        FOUND = "found", _("Found")
        DAMAGED = "damaged", _("Found, damaged")
        MISSING = "missing", _("Missing")

    inventory = models.ForeignKey(Inventory, on_delete=models.CASCADE, related_name="counts")
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="counts")
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.PENDING)
    location_seen = models.CharField(_("location seen"), max_length=200, blank=True)
    note = models.CharField(_("note"), max_length=300, blank=True)
    counted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["asset__number"]
        constraints = [models.UniqueConstraint(fields=["inventory", "asset"], name="fixed_assets_one_count")]
