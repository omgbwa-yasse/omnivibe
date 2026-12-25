"""Module 124 — catalogue, accounts, subscriptions, usage, invoices, gateways, payments, dunning, coupons."""
from __future__ import annotations

import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy

from omni.core.models import Organisation

ZERO = Decimal("0")


class Plan(models.Model):
    """SD01 — offer (Essentiel, Métier, Institution)."""

    code = models.SlugField(unique=True)
    name = models.CharField(_("name"), max_length=100)
    description = models.TextField(blank=True)
    trial_days = models.PositiveSmallIntegerField(default=30)
    on_quote = models.BooleanField(_("price on quote"), default=False)
    is_active = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "code"]

    def __str__(self) -> str:
        return self.name


class BillableItem(models.Model):
    """SD01 — what can be charged: seats of a plan, a module or add-on, a usage metric."""

    class Kind(models.TextChoices):
        SEAT = "seat", _("User of the plan")
        MODULE = "module", _("Module or add-on")
        USAGE = "usage", _("Usage")

    code = models.SlugField(unique=True)
    name = models.CharField(_("name"), max_length=100)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    module = models.CharField(max_length=60, blank=True)          # registry name for kind=module
    metric = models.CharField(max_length=40, blank=True)          # ai_tokens, storage_gb, mcp_calls, sms
    unit = models.CharField(max_length=30, blank=True)            # "1 000 tokens", "Go", "SMS"
    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.name


class Price(models.Model):
    """SD01 — amount per country and currency (never converted on the fly)."""

    class Period(models.TextChoices):
        MONTH = "month", _("per month")
        YEAR = "year", _("per year")
        UNIT = "unit", _("per unit")

    item = models.ForeignKey(BillableItem, on_delete=models.CASCADE, related_name="prices")
    plan = models.ForeignKey(Plan, null=True, blank=True, on_delete=models.CASCADE, related_name="prices")
    country = models.CharField(max_length=2, blank=True)          # "" = any country
    currency = models.CharField(max_length=3)
    period = models.CharField(max_length=5, choices=Period.choices)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    included_quantity = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)   # usage quota
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["item", "plan", "country", "currency", "period"],
                                               name="billing_price_uniq")]

    def __str__(self) -> str:
        return f"{self.item} {self.amount} {self.currency}/{self.period}"


class TaxRate(models.Model):
    country = models.CharField(max_length=2)
    name = models.CharField(max_length=60)
    rate = models.DecimalField(max_digits=6, decimal_places=3)     # 19.250 = 19,25 %
    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return f"{self.name} {self.rate} %"


class Coupon(models.Model):
    """SD09."""

    code = models.SlugField(unique=True)
    percent_off = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    amount_off = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, blank=True)
    duration_months = models.PositiveSmallIntegerField(default=1)  # 0 = forever
    max_redemptions = models.PositiveIntegerField(null=True, blank=True)
    times_redeemed = models.PositiveIntegerField(default=0)
    valid_until = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.code


class BillingSettings(models.Model):
    """Operator settings (singleton): dunning calendar, payment terms, issuer entity of the invoices."""

    dunning_days = models.JSONField(default=list)                 # [3, 7, 14] after the due date
    suspend_after_days = models.PositiveSmallIntegerField(default=21)
    cancel_after_days = models.PositiveSmallIntegerField(default=90)
    payment_terms_days = models.PositiveSmallIntegerField(default=15)
    issuer_entity_id = models.PositiveIntegerField(null=True, blank=True)   # letterhead of the invoices
    invoice_pattern = models.CharField(max_length=40, default="FAC-{YYYY}-{SEQ:6}")

    def __str__(self) -> str:
        return "Billing settings"

    @classmethod
    def get(cls) -> BillingSettings:
        obj, _created = cls.objects.get_or_create(pk=1, defaults={"dunning_days": [3, 7, 14]})
        return obj


class BillingAccount(models.Model):
    """SD02 — the organisation seen by billing."""

    organisation = models.OneToOneField(Organisation, on_delete=models.PROTECT, related_name="billing_account")
    legal_name = models.CharField(max_length=200)
    country = models.CharField(max_length=2)
    currency = models.CharField(max_length=3)
    tax_id = models.CharField(max_length=60, blank=True)
    address = models.TextField(blank=True)
    email = models.EmailField()
    tax_exempt = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.legal_name


class Subscription(models.Model):
    """SD03 — trialing → active → past_due → suspended → cancelled (docs/05-etats)."""

    class Status(models.TextChoices):
        TRIALING = "trialing", _("Trial")
        ACTIVE = "active", _("Active")
        PAST_DUE = "past_due", _("Payment late")
        SUSPENDED = "suspended", _("Suspended (read only)")
        CANCELLED = "cancelled", pgettext_lazy("subscription status", "Cancelled")

    account = models.ForeignKey(BillingAccount, on_delete=models.CASCADE, related_name="subscriptions")
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="+")
    period = models.CharField(max_length=5, choices=[("month", "month"), ("year", "year")], default="month")
    status = models.CharField(max_length=10, choices=Status.choices)
    seats = models.PositiveIntegerField(default=1)
    trial_ends_at = models.DateField(null=True, blank=True)
    current_period_start = models.DateField()
    current_period_end = models.DateField()
    cancel_at_period_end = models.BooleanField(default=False)
    coupon = models.ForeignKey(Coupon, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    coupon_until = models.DateField(null=True, blank=True)
    suspended_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.account} · {self.plan}"


class SubscriptionItem(models.Model):
    subscription = models.ForeignKey(Subscription, on_delete=models.CASCADE, related_name="items")
    item = models.ForeignKey(BillableItem, on_delete=models.PROTECT, related_name="+")
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["subscription", "item"], name="billing_sub_item_uniq")]

    def __str__(self) -> str:
        return f"{self.item} × {self.quantity}"


class UsageEntry(models.Model):
    """SD04 — consumption received from the modules (AI tokens, storage…)."""

    account = models.ForeignKey(BillingAccount, on_delete=models.CASCADE, related_name="usage")
    metric = models.CharField(max_length=40)
    quantity = models.DecimalField(max_digits=16, decimal_places=4)
    occurred_on = models.DateField(db_index=True)
    source = models.CharField(max_length=100, blank=True)

    def __str__(self) -> str:
        return f"{self.metric} {self.quantity}"


class Invoice(models.Model):
    """SD05 — never modified once issued; corrected by a credit note."""

    class Status(models.TextChoices):
        OPEN = "open", _("To pay")
        PAID = "paid", _("Paid")
        VOID = "void", _("Cancelled by credit note")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey(BillingAccount, on_delete=models.PROTECT, related_name="invoices")
    subscription = models.ForeignKey(Subscription, null=True, on_delete=models.SET_NULL, related_name="invoices")
    number = models.CharField(max_length=40, unique=True)
    status = models.CharField(max_length=5, choices=Status.choices, default=Status.OPEN)
    currency = models.CharField(max_length=3)
    period_start = models.DateField()
    period_end = models.DateField()
    issued_on = models.DateField()
    due_on = models.DateField()
    subtotal = models.DecimalField(max_digits=14, decimal_places=2)
    discount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    tax_rate = models.DecimalField(max_digits=6, decimal_places=3, default=ZERO)
    tax = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    total = models.DecimalField(max_digits=14, decimal_places=2)
    paid_at = models.DateTimeField(null=True, blank=True)
    dunning_level = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["-issued_on", "-number"]
        constraints = [models.UniqueConstraint(fields=["subscription", "period_start"], condition=models.Q(
            subscription__isnull=False), name="billing_one_invoice_per_period")]

    def __str__(self) -> str:
        return self.number


class InvoiceLine(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="lines")
    description = models.CharField(max_length=200)
    quantity = models.DecimalField(max_digits=14, decimal_places=4)
    unit_price = models.DecimalField(max_digits=14, decimal_places=2)
    amount = models.DecimalField(max_digits=14, decimal_places=2)

    def __str__(self) -> str:
        return self.description


class CreditNote(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="credit_notes")
    number = models.CharField(max_length=40, unique=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    reason = models.CharField(max_length=300)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.number


class BillingSequence(models.Model):
    """Gapless legal numbering of invoices and credit notes (row lock in the issuing transaction)."""

    name = models.CharField(max_length=30)
    year = models.PositiveSmallIntegerField()
    last = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["name", "year"], name="billing_sequence_uniq")]

    def __str__(self) -> str:
        return f"{self.name} {self.year}: {self.last}"


class GatewayAccount(models.Model):
    """SD06 — configuration of one payment provider (credentials encrypted)."""

    gateway = models.CharField(max_length=30)                      # stripe, flutterwave, cinetpay, paypal, transfer
    name = models.CharField(max_length=100)
    secret_encrypted = models.TextField(blank=True)
    options = models.JSONField(default=dict, blank=True)          # public options (base URL override, instructions)
    test_mode = models.BooleanField(default=True)
    countries = models.JSONField(default=list, blank=True)        # [] = every country
    currencies = models.JSONField(default=list, blank=True)       # [] = every currency
    priority = models.PositiveSmallIntegerField(default=10)
    is_active = models.BooleanField(default=False)

    class Meta:
        ordering = ["priority", "name"]

    def __str__(self) -> str:
        return self.name


class Payment(models.Model):
    """SD07 — one payment attempt of an invoice."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        SUCCEEDED = "succeeded", _("Succeeded")
        FAILED = "failed", _("Failed")
        REFUNDED = "refunded", _("Refunded")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="payments")
    gateway = models.ForeignKey(GatewayAccount, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    external_id = models.CharField(max_length=120, blank=True, db_index=True)
    checkout_url = models.URLField(max_length=500, blank=True)
    instructions = models.TextField(blank=True)
    error = models.CharField(max_length=300, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.amount} {self.currency} ({self.status})"


class PaymentEvent(models.Model):
    """Every provider notification, stored once (idempotence by provider event id)."""

    gateway = models.CharField(max_length=30)
    event_id = models.CharField(max_length=150)
    kind = models.CharField(max_length=60)
    payment = models.ForeignKey(Payment, null=True, on_delete=models.SET_NULL, related_name="events")
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["gateway", "event_id"], name="billing_event_once")]

    def __str__(self) -> str:
        return f"{self.gateway} {self.event_id}"
