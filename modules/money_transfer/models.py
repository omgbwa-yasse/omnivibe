"""Money transfer and currency exchange (module 98), v0.2 — sub-domains SD01–SD08 in docs/01b-referentiel.md.

Network of agents and foreign correspondents, floats per currency with their journal, supply requests and
till counts, corridors with fee grids, published rates, transfers (quote, send, hold, amend, pay, expire),
exchange counter, agent commissions and settlements. AML controls by the compliance_aml pack; customer
payments through module 28."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, currency, money, unique_code

RATE = dict(max_digits=14, decimal_places=6)
USER = settings.AUTH_USER_MODEL


# ── SD01 Reference data ─────────────────────────────────────────────────────────────────────────
class Currency(VReference):
    """Currency handled by the operator (code = ISO 4217), with its exchange-counter limits (RG15)."""
    for_exchange = models.BooleanField(_("traded at the exchange counter"), default=True)
    min_amount = money("minimum per operation")
    max_amount = money("maximum per operation")

    class Meta(VReference.Meta):
        constraints = [unique_code("mt_currency")]


class TransferPurpose(VReference):
    requires_proof = models.BooleanField(_("proof required"), default=False)

    class Meta(VReference.Meta):
        constraints = [unique_code("mt_purpose")]


class IdDocumentType(VReference):
    validity_years = models.PositiveSmallIntegerField(_("validity (years)"), default=10)

    class Meta(VReference.Meta):
        constraints = [unique_code("mt_iddoc")]


# ── SD02 Network ────────────────────────────────────────────────────────────────────────────────
class Agent(VModel):
    """Point de service: own branch or sub-agent, with a float per currency."""

    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        SUSPENDED = "suspended", _("Suspended")
        TERMINATED = "terminated", _("Terminated")

    FINAL = ("terminated",)
    code = models.CharField(_("code"), max_length=20)
    name = models.CharField(_("name"), max_length=150)
    country = models.CharField(_("country (ISO)"), max_length=2)
    city = models.CharField(_("city"), max_length=80, blank=True)
    kind = models.CharField(_("kind"), max_length=8, default="branch",
                            choices=[("branch", _("Own branch")), ("sub", _("Sub-agent"))])
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children",
                               verbose_name=_("master agent"))
    license_number = models.CharField(_("licence number"), max_length=60, blank=True)
    contract_start = models.DateField(_("contract start"), null=True, blank=True)
    contract_end = models.DateField(_("contract end"), null=True, blank=True)
    contact_person = models.CharField(_("contact person"), max_length=150, blank=True)
    phone = models.CharField(_("phone"), max_length=40, blank=True)
    commission_share = models.DecimalField(_("share of the fee for the agent %"), max_digits=5, decimal_places=2,
                                           default=0)
    daily_send_limit = money("daily sending limit")
    can_send = models.BooleanField(_("can send"), default=True)
    can_pay = models.BooleanField(_("can pay"), default=True)
    can_exchange = models.BooleanField(_("exchange counter"), default=False)
    is_active = models.BooleanField(_("active"), default=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.ACTIVE,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="mt_agent_code")]

    def __str__(self) -> str:
        return self.code


class Correspondent(VReference):
    """Foreign partner network or paying bank: transfers of its corridors are settled with it."""
    country = models.CharField(_("country (ISO)"), max_length=2)
    settlement_currency = currency()
    settlement_account = models.CharField(_("settlement account"), max_length=60, blank=True)
    fee_share = models.DecimalField(_("share of the fee for the correspondent %"), max_digits=5, decimal_places=2,
                                    default=0)

    class Meta(VReference.Meta):
        constraints = [unique_code("mt_correspondent")]


# ── SD03 Liquidity ──────────────────────────────────────────────────────────────────────────────
class Float(VModel):
    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, related_name="floats")
    currency = currency()
    balance = money("balance", editable=False)
    low_alert = money("alert below")
    high_alert = money("alert above")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["agent", "currency"], name="mt_float_unique")]

    def __str__(self) -> str:
        return f"{self.agent} {self.currency}"


class FloatMovement(VModel):
    """Journal of every change of a float (RG16): the balance is the sum of its movements."""
    KINDS = [("send", _("Transfer sent")), ("payout", _("Transfer paid")), ("refund", _("Refund")),
             ("fx_in", _("Exchange in")), ("fx_out", _("Exchange out")), ("supply", _("Supply")),
             ("removal", _("Removal")), ("count", _("Till count difference")), ("settlement", _("Settlement"))]
    float = models.ForeignKey(Float, on_delete=models.PROTECT, related_name="movements")
    kind = models.CharField(_("kind"), max_length=10, choices=KINDS)
    amount = models.DecimalField(_("amount (signed)"), max_digits=16, decimal_places=2)
    balance_after = money("balance after")
    reference = models.CharField(_("reference"), max_length=60, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class FloatRequest(VModel):
    """Supply of cash to an agent (or removal of excess cash), approved then executed (RG17)."""

    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        APPROVED = "approved", _("Approved")
        DONE = "done", _("Done")
        REFUSED = "refused", _("Refused")

    FINAL = ("done", "refused")
    agent = models.ForeignKey(Agent, on_delete=models.PROTECT, related_name="float_requests")
    currency = currency()
    direction = models.CharField(_("direction"), max_length=8, default="supply",
                                 choices=[("supply", _("Supply")), ("removal", _("Removal"))])
    amount = money("amount")
    reason = models.CharField(_("reason"), max_length=255, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.REQUESTED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)
    approved_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                    editable=False)


class TillCount(VModel):
    """End-of-day cash count of an agent in one currency; the difference is booked on the float (RG18)."""

    class Status(models.TextChoices):
        COUNTED = "counted", _("Counted")
        VALIDATED = "validated", _("Validated")

    FINAL = ("validated",)
    agent = models.ForeignKey(Agent, on_delete=models.PROTECT, related_name="counts")
    currency = currency()
    date = models.DateField(_("date"))
    expected = money("expected", editable=False)
    counted = money("counted")
    difference = money("difference", editable=False)
    note = models.CharField(_("explanation"), max_length=255, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.COUNTED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["agent", "currency", "date"], name="mt_count_once")]


# ── SD04 Prices ─────────────────────────────────────────────────────────────────────────────────
class Corridor(VModel):
    """Send country/currency → receive country/currency, with limits and its correspondent."""
    code = models.CharField(_("code"), max_length=20)
    from_country = models.CharField(_("from country"), max_length=2)
    to_country = models.CharField(_("to country"), max_length=2)
    send_currency = currency()
    receive_currency = models.CharField(_("receive currency"), max_length=3)
    correspondent = models.ForeignKey(Correspondent, null=True, blank=True, on_delete=models.PROTECT,
                                      related_name="corridors")
    max_per_transfer = money("maximum per transfer")
    max_per_day = money("maximum per sender per day")
    max_per_month = money("maximum per sender per month")
    payout_methods = models.CharField(_("payout methods"), max_length=60, default="cash",
                                      help_text=_("Comma-separated: cash, mobile, account"))
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="mt_corridor_code")]

    def __str__(self) -> str:
        return self.code


class FeeBand(VModel):
    corridor = models.ForeignKey(Corridor, on_delete=models.CASCADE, related_name="fees")
    up_to = money("amount up to")
    fixed = money("fixed fee")
    percent = models.DecimalField(_("fee %"), max_digits=5, decimal_places=2, default=0)

    class Meta:
        ordering = ["corridor", "up_to"]


class ExchangeRate(VModel):
    """Mid rate of 1 unit of base in quote currency, with buy/sell margins; used once published (RG14)."""
    base = models.CharField(_("base currency"), max_length=3)
    quote = models.CharField(_("quote currency"), max_length=3)
    mid = models.DecimalField(_("mid rate"), **RATE)
    buy_margin = models.DecimalField(_("buy margin %"), max_digits=5, decimal_places=2, default=0)
    sell_margin = models.DecimalField(_("sell margin %"), max_digits=5, decimal_places=2, default=0)
    valid_from = models.DateTimeField(_("valid from"))
    published_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                     editable=False)

    class Meta:
        ordering = ["-valid_from"]


# ── SD05 Transfers ──────────────────────────────────────────────────────────────────────────────
class Transfer(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        ON_HOLD = "on_hold", _("On hold (compliance)")
        AVAILABLE = "available", _("Available for payout")
        PAID = "paid", _("Paid out")
        CANCELLED = "cancelled", _("Cancelled, refunded")
        EXPIRED = "expired", _("Expired, refunded")
        REJECTED = "rejected", _("Rejected")

    FINAL = ("paid", "cancelled", "expired", "rejected")
    number = models.CharField(_("MTCN"), max_length=20, blank=True, editable=False)
    corridor = models.ForeignKey(Corridor, on_delete=models.PROTECT, related_name="+")
    send_agent = models.ForeignKey(Agent, on_delete=models.PROTECT, related_name="sent")
    pay_agent = models.ForeignKey(Agent, null=True, blank=True, on_delete=models.PROTECT, related_name="paid",
                                  editable=False)
    sender = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    sender_id_type = models.ForeignKey(IdDocumentType, null=True, blank=True, on_delete=models.PROTECT,
                                       related_name="+", verbose_name=_("sender ID document"))
    sender_id_number = models.CharField(_("sender ID number"), max_length=60, blank=True)
    receiver_name = models.CharField(_("receiver"), max_length=150)
    receiver_phone = models.CharField(_("receiver phone"), max_length=40)
    receiver_country = models.CharField(_("receiver country"), max_length=2, blank=True)
    receiver_relation = models.CharField(_("relationship to the sender"), max_length=60, blank=True)
    receiver_id_number = models.CharField(_("receiver ID document"), max_length=60, blank=True, editable=False)
    payout_method = models.CharField(_("payout method"), max_length=8, default="cash",
                                     choices=[("cash", _("Cash")), ("mobile", _("Mobile money")),
                                              ("account", _("Bank account"))])
    payout_account = models.CharField(_("mobile number or account"), max_length=60, blank=True)
    purpose_type = models.ForeignKey(TransferPurpose, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+", verbose_name=_("purpose"))
    purpose = models.CharField(_("purpose details"), max_length=150, blank=True)
    funds_origin = models.CharField(_("origin of funds"), max_length=150, blank=True)
    amount = money("amount sent")
    fee = money("fee", editable=False)
    rate = models.DecimalField(_("rate applied"), **RATE, default=1, editable=False)
    payout_amount = money("amount to pay", editable=False)
    refunded = money("refunded", editable=False)
    secret_hash = models.CharField(max_length=128, editable=False)
    aml_alerts = models.JSONField(default=list, blank=True, editable=False)
    payment_number = models.CharField(max_length=40, blank=True, editable=False)
    sent_at = models.DateTimeField(null=True, blank=True, editable=False)
    expires_on = models.DateField(_("expires on"), null=True, blank=True, editable=False)
    paid_at = models.DateTimeField(null=True, blank=True, editable=False)
    blocked = models.BooleanField(_("payout blocked"), default=False, editable=False)
    settlement = models.ForeignKey("Settlement", null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="transfers", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="mt_transfer_positive")]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class TransferAmendment(VModel):
    """Change of the receiver of an available transfer, approved by compliance (RG20)."""

    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        APPLIED = "applied", _("Applied")
        REFUSED = "refused", _("Refused")

    FINAL = ("applied", "refused")
    transfer = models.ForeignKey(Transfer, on_delete=models.PROTECT, related_name="amendments")
    new_receiver_name = models.CharField(_("new receiver"), max_length=150)
    new_receiver_phone = models.CharField(_("new receiver phone"), max_length=40, blank=True)
    old_receiver_name = models.CharField(_("previous receiver"), max_length=150, editable=False)
    reason = models.CharField(_("reason"), max_length=255)
    fee = money("amendment fee", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.REQUESTED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class PayoutAttempt(VModel):
    """Every payout try is recorded (RG07): who, where, whether the code was right."""
    transfer = models.ForeignKey(Transfer, on_delete=models.PROTECT, related_name="attempts")
    agent = models.ForeignKey(Agent, on_delete=models.PROTECT, related_name="+")
    success = models.BooleanField(_("success"))
    detail = models.CharField(_("detail"), max_length=150, blank=True)

    class Meta:
        ordering = ["-created_at"]


class SavedReceiver(VModel):
    """Usual receiver of a sender, to fill a new transfer faster."""
    sender = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    name = models.CharField(_("name"), max_length=150)
    phone = models.CharField(_("phone"), max_length=40)
    country = models.CharField(_("country (ISO)"), max_length=2)
    relation = models.CharField(_("relationship to the sender"), max_length=60, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "sender", "phone"], name="mt_saved_receiver")]


# ── SD06 Exchange counter ───────────────────────────────────────────────────────────────────────
class Exchange(VModel):
    """Bureau de change operation: the customer sells or buys foreign currency against local currency."""

    class Status(models.TextChoices):
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("cancelled",)
    number = models.CharField(_("number"), max_length=30, blank=True, editable=False)
    agent = models.ForeignKey(Agent, on_delete=models.PROTECT, related_name="+")
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    side = models.CharField(_("the bureau"), max_length=4, choices=[("buy", _("Buys foreign currency")),
                                                                    ("sell", _("Sells foreign currency"))])
    foreign_currency = models.CharField(_("foreign currency"), max_length=3)
    foreign_amount = money("foreign amount")
    rate = models.DecimalField(_("rate applied"), **RATE, default=0, editable=False)
    local_amount = money("local amount", editable=False)
    margin = money("margin earned", editable=False)
    id_document_type = models.ForeignKey(IdDocumentType, null=True, blank=True, on_delete=models.PROTECT,
                                         related_name="+", verbose_name=_("ID document"))
    id_document_number = models.CharField(_("ID number"), max_length=60, blank=True)
    purpose = models.CharField(_("purpose (travel, studies, care…)"), max_length=150, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DONE,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)


# ── SD07 Commissions and settlements ────────────────────────────────────────────────────────────
class CommissionStatement(VModel):
    """Commissions due to one agent for a period (RG21): computed, approved, paid."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        APPROVED = "approved", _("Approved")
        PAID = "paid", _("Paid")

    FINAL = ("paid",)
    agent = models.ForeignKey(Agent, on_delete=models.PROTECT, related_name="statements")
    start = models.DateField(_("from"))
    end = models.DateField(_("to"))
    transfers = models.PositiveIntegerField(_("transfers"), default=0, editable=False)
    exchanges = models.PositiveIntegerField(_("exchange operations"), default=0, editable=False)
    total = money("commission", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["agent", "start", "end"], name="mt_statement_period")]


class CommissionLine(VModel):
    statement = models.ForeignKey(CommissionStatement, on_delete=models.CASCADE, related_name="lines")
    transfer = models.ForeignKey(Transfer, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    exchange = models.ForeignKey(Exchange, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    role = models.CharField(_("role"), max_length=8,
                            choices=[("send", _("Sending")), ("pay", _("Paying")), ("fx", _("Exchange"))])
    base = money("base")
    amount = money("commission")


class Settlement(VModel):
    """Settlement with a correspondent of the transfers paid on its side over a period (RG22)."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        CONFIRMED = "confirmed", _("Confirmed")
        SETTLED = "settled", _("Settled")

    FINAL = ("settled",)
    correspondent = models.ForeignKey(Correspondent, on_delete=models.PROTECT, related_name="settlements")
    start = models.DateField(_("from"))
    end = models.DateField(_("to"))
    count = models.PositiveIntegerField(_("transfers"), default=0, editable=False)
    principal = money("principal paid out", editable=False)
    fee_due = money("fee share due", editable=False)
    net = money("net to transfer", editable=False)
    reference = models.CharField(_("bank reference"), max_length=60, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)
