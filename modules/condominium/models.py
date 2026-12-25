"""Condominium management (module 100): co-owners and lots, allocation keys, budget, calls for funds,
expenses and yearly regularisation, general assemblies with weighted votes, works."""
from __future__ import annotations

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, money, unique_code


class Condominium(VModel):
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=200)
    address = models.CharField(_("address"), max_length=255, blank=True)
    registration = models.CharField(_("registration number"), max_length=60, blank=True)
    works_fund_rate = models.DecimalField(_("works fund % of the budget"), max_digits=5, decimal_places=2,
                                          default=0)

    class Meta:
        constraints = [unique_code("condo_condominium")]

    def __str__(self) -> str:
        return self.name


class Lot(VModel):
    class Kind(models.TextChoices):
        APARTMENT = "apartment", _("Apartment")
        SHOP = "shop", _("Shop")
        OFFICE = "office", _("Office")
        PARKING = "parking", _("Parking")
        CELLAR = "cellar", _("Cellar")

    condominium = models.ForeignKey(Condominium, on_delete=models.PROTECT, related_name="lots")
    number = models.CharField(_("lot number"), max_length=20)
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.APARTMENT)
    floor = models.CharField(_("floor"), max_length=10, blank=True)
    owner = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                              verbose_name=_("co-owner"))
    shares = models.PositiveIntegerField(_("general shares (tantièmes)"))

    class Meta:
        ordering = ["condominium", "number"]
        constraints = [models.UniqueConstraint(fields=["condominium", "number"], name="condo_lot_number"),
                       models.CheckConstraint(condition=Q(shares__gt=0), name="condo_lot_shares_positive")]

    def __str__(self) -> str:
        return f"{self.condominium.code}-{self.number}"


class AllocationKey(VModel):
    """Allocation key (clé de répartition): general charges, lift, water… with each lot's shares."""
    condominium = models.ForeignKey(Condominium, on_delete=models.PROTECT, related_name="keys")
    code = models.SlugField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=120)
    is_general = models.BooleanField(_("general key (lot shares)"), default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["condominium", "code"], name="condo_key_code")]

    def __str__(self) -> str:
        return self.name


class KeyShare(VModel):
    key = models.ForeignKey(AllocationKey, on_delete=models.CASCADE, related_name="shares")
    lot = models.ForeignKey(Lot, on_delete=models.PROTECT, related_name="key_shares")
    shares = models.PositiveIntegerField(_("shares"))

    class Meta:
        constraints = [models.UniqueConstraint(fields=["key", "lot"], name="condo_keyshare_unique")]


class Budget(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        VOTED = "voted", _("Voted")
        CLOSED = "closed", _("Closed (regularised)")

    FINAL = ("closed",)
    condominium = models.ForeignKey(Condominium, on_delete=models.PROTECT, related_name="budgets")
    year = models.PositiveSmallIntegerField(_("year"))
    total = money("total", editable=False)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["condominium", "year"], name="condo_budget_year")]


class BudgetLine(VModel):
    budget = models.ForeignKey(Budget, on_delete=models.CASCADE, related_name="lines")
    key = models.ForeignKey(AllocationKey, on_delete=models.PROTECT, related_name="+")
    label = models.CharField(_("label"), max_length=150)
    amount = money("amount")


class FundCall(VModel):
    """Call for funds (appel de fonds): a quarter of the budget, works or exceptional."""
    class Kind(models.TextChoices):
        BUDGET = "budget", _("Budget instalment")
        WORKS = "works", _("Works")
        WORKS_FUND = "works_fund", _("Works fund")
        EXCEPTIONAL = "exceptional", _("Exceptional")

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        ISSUED = "issued", _("Issued")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("issued", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    condominium = models.ForeignKey(Condominium, on_delete=models.PROTECT, related_name="calls")
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices, default=Kind.BUDGET)
    budget = models.ForeignKey(Budget, null=True, blank=True, on_delete=models.PROTECT, related_name="calls")
    fraction = models.DecimalField(_("fraction of the budget"), max_digits=5, decimal_places=4, default=0.25)
    key = models.ForeignKey(AllocationKey, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                            help_text=_("Works / exceptional: key and amount"))
    amount = money("amount (works / exceptional)")
    label = models.CharField(_("label"), max_length=150)
    due_date = models.DateField(_("due date"))
    total = money("total called", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class CallShare(VModel):
    call = models.ForeignKey(FundCall, on_delete=models.PROTECT, related_name="shares")
    lot = models.ForeignKey(Lot, on_delete=models.PROTECT, related_name="call_shares")
    owner = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    amount = money("amount")
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["call", "lot"], name="condo_callshare_unique")]


class Expense(VModel):
    """Actual expense of the condominium, allocated by key at year end (regularisation)."""
    condominium = models.ForeignKey(Condominium, on_delete=models.PROTECT, related_name="expenses")
    budget = models.ForeignKey(Budget, on_delete=models.PROTECT, related_name="expenses")
    key = models.ForeignKey(AllocationKey, on_delete=models.PROTECT, related_name="+")
    supplier = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="+")
    date = models.DateField(_("date"))
    label = models.CharField(_("label"), max_length=200)
    amount = money("amount")
    account = models.CharField(_("expense account"), max_length=20, default="605")
    entry_ref = models.CharField(_("accounting entry"), max_length=40, blank=True, editable=False)


class Assembly(VModel):
    class Kind(models.TextChoices):
        ORDINARY = "ordinary", _("Ordinary")
        EXTRAORDINARY = "extraordinary", _("Extraordinary")

    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        CONVENED = "convened", _("Convened")
        HELD = "held", _("Held")
        CLOSED = "closed", _("Minutes closed")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("closed", "cancelled")
    condominium = models.ForeignKey(Condominium, on_delete=models.PROTECT, related_name="assemblies")
    kind = models.CharField(_("kind"), max_length=14, choices=Kind.choices, default=Kind.ORDINARY)
    date = models.DateTimeField(_("date"))
    place = models.CharField(_("place"), max_length=200, blank=True)
    convened_on = models.DateField(_("convened on"), null=True, blank=True, editable=False)
    present_shares = models.PositiveIntegerField(_("shares present or represented"), default=0)
    minutes = models.TextField(_("minutes"), blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PLANNED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class Resolution(VModel):
    class Majority(models.TextChoices):
        SIMPLE = "simple", _("Majority of the votes cast")
        ABSOLUTE = "absolute", _("Majority of all co-owners' shares")
        DOUBLE = "double", _("Majority of members holding ⅔ of the shares")
        UNANIMITY = "unanimity", _("Unanimity")

    class Result(models.TextChoices):
        PENDING = "pending", _("Not voted")
        ADOPTED = "adopted", _("Adopted")
        REJECTED = "rejected", _("Rejected")

    assembly = models.ForeignKey(Assembly, on_delete=models.CASCADE, related_name="resolutions")
    order = models.PositiveSmallIntegerField(_("item"), default=1)
    title = models.CharField(_("title"), max_length=255)
    text = models.TextField(_("text"), blank=True)
    majority = models.CharField(_("majority"), max_length=10, choices=Majority.choices, default=Majority.SIMPLE)
    shares_for = models.PositiveIntegerField(default=0, editable=False)
    shares_against = models.PositiveIntegerField(default=0, editable=False)
    shares_abstain = models.PositiveIntegerField(default=0, editable=False)
    result = models.CharField(_("result"), max_length=10, choices=Result.choices, default=Result.PENDING,
                              editable=False)

    class Meta:
        ordering = ["assembly", "order"]


class Vote(VModel):
    class Choice(models.TextChoices):
        FOR = "for", _("For")
        AGAINST = "against", _("Against")
        ABSTAIN = "abstain", _("Abstention")

    resolution = models.ForeignKey(Resolution, on_delete=models.CASCADE, related_name="votes")
    lot = models.ForeignKey(Lot, on_delete=models.PROTECT, related_name="+")
    choice = models.CharField(_("choice"), max_length=8, choices=Choice.choices)
    proxy = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                              related_name="+", verbose_name=_("voted by proxy"))

    class Meta:
        constraints = [models.UniqueConstraint(fields=["resolution", "lot"], name="condo_one_vote_per_lot")]


class Works(VModel):
    class Status(models.TextChoices):
        PROPOSED = "proposed", _("Proposed")
        APPROVED = "approved", _("Approved by the assembly")
        IN_PROGRESS = "in_progress", _("In progress")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("done", "cancelled")
    condominium = models.ForeignKey(Condominium, on_delete=models.PROTECT, related_name="works")
    title = models.CharField(_("title"), max_length=200)
    resolution = models.ForeignKey(Resolution, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    contractor = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="+")
    budget_amount = money("budget")
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.PROPOSED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)
