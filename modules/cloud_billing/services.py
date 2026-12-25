"""Services of module 124 (docs/02-fonctionnalites.md). One function per activity.

RG01 prices per country and currency, never converted · RG02 currency of an account fixed after its
first invoice · RG03 gapless numbering, issued invoices never modified (credit notes) · RG04 a payment
succeeds only on a verified notification or a server-side check · RG05 notifications processed once
· RG06 upgrade billed pro rata at once, downgrade at the next period · RG07 suspension = read only,
lifted as soon as the invoice is paid · RG08 operator actions reserved to installation administrators.
"""
from __future__ import annotations

import calendar
import datetime as dt
import logging
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings as django_settings
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.models import Entity, Organisation
from omni.core.permissions import PermissionDenied, has_perm
from omni.core.secrets import decrypt_json, encrypt_json

from . import events
from .gateways import GatewayError, SignatureError, get_class
from .models import (
    BillableItem,
    BillingAccount,
    BillingSequence,
    BillingSettings,
    Coupon,
    CreditNote,
    GatewayAccount,
    Invoice,
    InvoiceLine,
    Payment,
    PaymentEvent,
    Plan,
    Price,
    Subscription,
    SubscriptionItem,
    TaxRate,
    UsageEntry,
)

logger = logging.getLogger("omni.billing")
MANAGE = "cloud_billing.manage"
ZERO = Decimal("0")


# ---- helpers ------------------------------------------------------------------------------------

def money(amount: Decimal, currency: str) -> Decimal:
    from .gateways import ZERO_DECIMAL
    step = Decimal("1") if currency.upper() in ZERO_DECIMAL else Decimal("0.01")
    return Decimal(amount).quantize(step, rounding=ROUND_HALF_UP)


def add_period(day: dt.date, period: str) -> dt.date:
    months = 12 if period == "year" else 1
    month = day.month - 1 + months
    year, month = day.year + month // 12, month % 12 + 1
    return day.replace(year=year, month=month, day=min(day.day, calendar.monthrange(year, month)[1]))


def ensure_operator(actor) -> None:
    """RG08 — the Omni Cloud operator is the installation administrator."""
    if not getattr(actor, "is_superuser", False):
        raise PermissionDenied("cloud_billing.operate")


def can_manage(actor, organisation: Organisation) -> bool:
    if getattr(actor, "is_superuser", False):
        return True
    return any(has_perm(actor, MANAGE, entity_id=e) for e in organisation.entities.values_list("pk", flat=True))


def ensure_manage(actor, account: BillingAccount) -> None:
    if not can_manage(actor, account.organisation):
        raise PermissionDenied(MANAGE)


def next_number(name: str, pattern: str, day: dt.date) -> str:
    """RG03 — gapless (row lock, inside the issuing transaction)."""
    seq, _created = BillingSequence.objects.select_for_update().get_or_create(name=name, year=day.year)
    seq.last += 1
    seq.save(update_fields=["last"])
    width = 6
    if "{SEQ:" in pattern:
        width = int(pattern.split("{SEQ:")[1].split("}")[0])
    return (pattern.replace("{YYYY}", f"{day:%Y}").replace("{YY}", f"{day:%y}")
            .replace(f"{{SEQ:{width}}}", str(seq.last).zfill(width)).replace("{SEQ}", str(seq.last)))


# ---- catalogue (SD01) -----------------------------------------------------------------------------

def install_defaults() -> dict:
    """Idempotent: the offers of the price grid (Cameroon launch), usage items, VAT of Cameroon."""
    counts = {"plans": 0, "items": 0, "prices": 0, "taxes": 0}
    plans = [("essential", "Cloud Essentiel", 30, False, "5000"), ("business", "Cloud Métier", 30, False, "10000"),
             ("institution", "Cloud Institution", 0, True, None)]
    for order, (code, name, trial, quote, monthly) in enumerate(plans):
        plan, new = Plan.objects.get_or_create(code=code, defaults={"name": name, "trial_days": trial,
                                                                     "on_quote": quote, "order": order})
        counts["plans"] += int(new)
        item, new = BillableItem.objects.get_or_create(code=f"seat-{code}", defaults={
            "name": f"Utilisateur {name}", "kind": BillableItem.Kind.SEAT, "unit": "utilisateur"})
        counts["items"] += int(new)
        if monthly:
            for period, amount in (("month", Decimal(monthly)), ("year", Decimal(monthly) * 10)):
                _p, new = Price.objects.get_or_create(item=item, plan=plan, country="CM", currency="XAF",
                                                      period=period, defaults={"amount": amount})
                counts["prices"] += int(new)
    usage = [("ai-tokens", "Assistant IA", "ai_tokens", "1 000 jetons", "500", "10"),
             ("storage", "Stockage d'archives", "storage_gb", "Go", "10", "500")]
    for code, name, metric, unit, included, price in usage:
        item, new = BillableItem.objects.get_or_create(code=code, defaults={
            "name": name, "kind": BillableItem.Kind.USAGE, "metric": metric, "unit": unit})
        counts["items"] += int(new)
        _p, new = Price.objects.get_or_create(item=item, plan=None, country="CM", currency="XAF", period="unit",
                                              defaults={"amount": Decimal(price),
                                                        "included_quantity": Decimal(included)})
        counts["prices"] += int(new)
    _t, new = TaxRate.objects.get_or_create(country="CM", name="TVA", defaults={"rate": Decimal("19.250")})
    counts["taxes"] += int(new)
    BillingSettings.get()
    return counts


def price_for(item: BillableItem, account: BillingAccount, period: str, plan: Plan | None = None) -> Price | None:
    """RG01 — the account's country first, then the price valid for every country; same currency only."""
    qs = Price.objects.filter(item=item, plan=plan, currency=account.currency, period=period, is_active=True)
    return qs.filter(country=account.country).first() or qs.filter(country="").first()


# ---- accounts and subscriptions (SD02, SD03) -----------------------------------------------------

@transaction.atomic
def open_account(*, actor, organisation: Organisation, legal_name: str, country: str, currency: str, email: str,
                 tax_id: str = "", address: str = "") -> BillingAccount:
    """A01."""
    if not can_manage(actor, organisation):
        raise PermissionDenied(MANAGE)
    errors = {}
    if len(country) != 2 or not country.isalpha():
        errors["country"] = [_("2-letter country code.")]
    if len(currency) != 3 or not currency.isalpha():
        errors["currency"] = [_("3-letter currency code.")]
    if not legal_name.strip():
        errors["legal_name"] = [_("This field is required.")]
    if errors:
        raise ValidationError(errors)
    account, created = BillingAccount.objects.get_or_create(organisation=organisation, defaults={
        "legal_name": legal_name.strip(), "country": country.upper(), "currency": currency.upper(),
        "email": email, "tax_id": tax_id, "address": address})
    if not created:
        if account.invoices.exists() and currency.upper() != account.currency:
            raise ValidationError({"currency": [_("The currency cannot change after the first invoice.")]})  # RG02
        account.legal_name, account.country, account.currency = legal_name.strip(), country.upper(), currency.upper()
        account.email, account.tax_id, account.address = email, tax_id, address
        account.save()
    audit.log(actor=actor, action="billing.account_saved", obj=account)
    return account


def current_subscription(account: BillingAccount) -> Subscription | None:
    return account.subscriptions.exclude(status=Subscription.Status.CANCELLED).order_by("-created_at").first()


@transaction.atomic
def subscribe(*, actor, account: BillingAccount, plan_code: str, period: str = "month", seats: int = 1,
              coupon_code: str = "", today: dt.date | None = None) -> Subscription:
    """A02 — trial when the plan has one, otherwise active with a first invoice."""
    ensure_manage(actor, account)
    today = today or timezone.localdate()
    plan = Plan.objects.filter(code=plan_code, is_active=True).first()
    if plan is None:
        raise ValidationError({"plan": [_("Unknown offer.")]})
    if plan.on_quote and not actor.is_superuser:
        raise ValidationError({"plan": [_("This offer is on quote: contact us.")]})
    if current_subscription(account):
        raise ValidationError({"plan": [_("The organisation already has a subscription: change its offer.")]})
    if seats < 1:
        raise ValidationError({"seats": [_("At least one user.")]})
    coupon = _coupon(coupon_code, account) if coupon_code else None
    trial = bool(plan.trial_days) and not account.subscriptions.exists()
    coupon_until = None
    if coupon and coupon.duration_months:
        coupon_until = add_period(today, "month")
        for _i in range(coupon.duration_months - 1):
            coupon_until = add_period(coupon_until, "month")
    sub = Subscription.objects.create(
        account=account, plan=plan, period=period, seats=seats,
        status=Subscription.Status.TRIALING if trial else Subscription.Status.ACTIVE,
        trial_ends_at=today + dt.timedelta(days=plan.trial_days) if trial else None,
        current_period_start=today,
        current_period_end=(today + dt.timedelta(days=plan.trial_days)) if trial else add_period(today, period),
        coupon=coupon, coupon_until=coupon_until)
    if coupon:
        Coupon.objects.filter(pk=coupon.pk).update(times_redeemed=coupon.times_redeemed + 1)
    audit.log(actor=actor, action="billing.subscribed", obj=account, data={"plan": plan.code, "trial": bool(trial)})
    if not trial and not plan.on_quote:
        issue_invoice(subscription=sub, period_start=sub.current_period_start, period_end=sub.current_period_end)
    return sub


def _coupon(code: str, account: BillingAccount) -> Coupon:
    c = Coupon.objects.filter(code=code, is_active=True).first()
    today = timezone.localdate()
    if (c is None or (c.valid_until and c.valid_until < today)
            or (c.max_redemptions is not None and c.times_redeemed >= c.max_redemptions)
            or (c.amount_off and c.currency != account.currency)):
        raise ValidationError({"coupon": [_("Invalid or expired coupon.")]})
    return c


@transaction.atomic
def change_plan(*, actor, subscription: Subscription, plan_code: str | None = None, seats: int | None = None,
                today: dt.date | None = None) -> Invoice | None:
    """A03 — RG06: an upgrade is billed pro rata at once; a downgrade applies at the next period."""
    ensure_manage(actor, subscription.account)
    today = today or timezone.localdate()
    old_amount = _seat_amount(subscription)
    if plan_code:
        plan = Plan.objects.filter(code=plan_code, is_active=True, on_quote=False).first()
        if plan is None:
            raise ValidationError({"plan": [_("Unknown offer.")]})
        subscription.plan = plan
    if seats is not None:
        if seats < 1:
            raise ValidationError({"seats": [_("At least one user.")]})
        subscription.seats = seats
    subscription.save()
    audit.log(actor=actor, action="billing.plan_changed", obj=subscription.account,
              data={"plan": subscription.plan.code, "seats": subscription.seats})
    if subscription.status == Subscription.Status.TRIALING:
        return None
    diff = _seat_amount(subscription) - old_amount
    total_days = (subscription.current_period_end - subscription.current_period_start).days or 1
    remaining = max((subscription.current_period_end - today).days, 0)
    if diff <= 0 or remaining == 0:
        return None
    account = subscription.account
    amount = money(diff * remaining / total_days, account.currency)
    return _issue(account=account, subscription=None, period_start=today, period_end=subscription.current_period_end,
                  lines=[(_("Pro rata adjustment (%(days)s days)") % {"days": remaining}, Decimal(1), amount)],
                  discount=ZERO)


def _seat_amount(sub: Subscription) -> Decimal:
    item = BillableItem.objects.filter(code=f"seat-{sub.plan.code}").first()
    price = price_for(item, sub.account, sub.period, sub.plan) if item else None
    return (price.amount if price else ZERO) * sub.seats


@transaction.atomic
def set_item(*, actor, subscription: Subscription, item_code: str, quantity: int) -> None:
    """A04 — add (quantity ≥ 1) or remove (0) a paid module or add-on, billed from the next period."""
    ensure_manage(actor, subscription.account)
    item = BillableItem.objects.filter(code=item_code, kind=BillableItem.Kind.MODULE, is_active=True).first()
    if item is None:
        raise ValidationError({"item": [_("Unknown module.")]})
    if quantity <= 0:
        SubscriptionItem.objects.filter(subscription=subscription, item=item).delete()
    else:
        SubscriptionItem.objects.update_or_create(subscription=subscription, item=item,
                                                  defaults={"quantity": quantity})
    audit.log(actor=actor, action="billing.item_changed", obj=subscription.account,
              data={"item": item_code, "quantity": quantity})


@transaction.atomic
def cancel(*, actor, subscription: Subscription) -> Subscription:
    """A05 — at the end of the paid period (data stay exportable)."""
    ensure_manage(actor, subscription.account)
    subscription.cancel_at_period_end = True
    subscription.save(update_fields=["cancel_at_period_end"])
    audit.log(actor=actor, action="billing.cancel_requested", obj=subscription.account)
    return subscription


# ---- usage (SD04) -------------------------------------------------------------------------------

def record_usage(*, account: BillingAccount, metric: str, quantity: Decimal, day: dt.date | None = None,
                 source: str = "") -> UsageEntry:
    return UsageEntry.objects.create(account=account, metric=metric, quantity=quantity,
                                     occurred_on=day or timezone.localdate(), source=source[:100])


def on_ai_usage(event: str, payload: dict) -> None:
    """Bus subscriber: AI tokens of an entity → usage of its organisation's account (per 1 000 tokens)."""
    try:
        entity_id = payload.get("entity_id")
        org_id = Entity.objects.filter(pk=entity_id).values_list("organisation_id", flat=True).first() \
            if entity_id else None
        account = BillingAccount.objects.filter(organisation_id=org_id).first() if org_id else None
        if account:
            tokens = int(payload.get("input_tokens", 0)) + int(payload.get("output_tokens", 0))
            record_usage(account=account, metric="ai_tokens", quantity=Decimal(tokens) / 1000, source="ai")
    except Exception:  # noqa: BLE001 — usage metering never breaks the AI call
        logger.exception("AI usage metering failed")


# ---- invoices (SD05) ----------------------------------------------------------------------------

def _tax_rate(account: BillingAccount) -> Decimal:
    if account.tax_exempt:
        return ZERO
    rate = TaxRate.objects.filter(country=account.country, is_active=True).first()
    return rate.rate if rate else ZERO


@transaction.atomic
def _issue(*, account: BillingAccount, subscription: Subscription | None, period_start: dt.date,
           period_end: dt.date, lines: list[tuple[str, Decimal, Decimal]], discount: Decimal) -> Invoice:
    cfg = BillingSettings.get()
    today = timezone.localdate()
    subtotal = money(sum((amount for _d, _q, amount in lines), ZERO), account.currency)
    discount = min(money(discount, account.currency), subtotal)
    rate = _tax_rate(account)
    tax = money((subtotal - discount) * rate / 100, account.currency)
    invoice = Invoice.objects.create(
        account=account, subscription=subscription, number=next_number("invoice", cfg.invoice_pattern, today),
        currency=account.currency, period_start=period_start, period_end=period_end, issued_on=today,
        due_on=today + dt.timedelta(days=cfg.payment_terms_days), subtotal=subtotal, discount=discount,
        tax_rate=rate, tax=tax, total=subtotal - discount + tax)
    for description, quantity, amount in lines:
        InvoiceLine.objects.create(invoice=invoice, description=description[:200], quantity=quantity,
                                   unit_price=money(amount / quantity if quantity else amount, account.currency),
                                   amount=money(amount, account.currency))
    if invoice.total == 0:
        invoice.status, invoice.paid_at = Invoice.Status.PAID, timezone.now()
        invoice.save(update_fields=["status", "paid_at"])
    events.emit(events.INVOICE_ISSUED, invoice_id=str(invoice.pk), number=invoice.number, total=str(invoice.total),
                currency=invoice.currency, organisation_id=account.organisation_id)
    return invoice


def issue_invoice(*, subscription: Subscription, period_start: dt.date, period_end: dt.date) -> Invoice:
    """A06 — seats, modules, usage beyond the included quantities, coupon, tax (RG01, RG03)."""
    account = subscription.account
    lines: list[tuple[str, Decimal, Decimal]] = []
    seat_item = BillableItem.objects.filter(code=f"seat-{subscription.plan.code}").first()
    seat_price = price_for(seat_item, account, subscription.period, subscription.plan) if seat_item else None
    if seat_item is None or seat_price is None:
        raise ValidationError({"price": [_("No price for this offer in the currency of the account.")]})
    lines.append((f"{subscription.plan.name} — {subscription.seats} × {seat_item.unit}", Decimal(subscription.seats),
                  seat_price.amount * subscription.seats))
    for si in subscription.items.select_related("item"):
        p = price_for(si.item, account, subscription.period)
        if p:
            lines.append((si.item.name, Decimal(si.quantity), p.amount * si.quantity))
    for item in BillableItem.objects.filter(kind=BillableItem.Kind.USAGE, is_active=True):
        p = price_for(item, account, "unit")
        used = UsageEntry.objects.filter(account=account, metric=item.metric, occurred_on__gte=period_start,
                                         occurred_on__lt=period_end).aggregate(q=Sum("quantity"))["q"] or ZERO
        if p and used > p.included_quantity:
            extra = (used - p.included_quantity).quantize(Decimal("0.0001"))
            lines.append((f"{item.name} — {extra} {item.unit}", extra, p.amount * extra))
    subtotal = sum((amount for _d, _q, amount in lines), ZERO)
    discount = ZERO
    c = subscription.coupon
    if c and (subscription.coupon_until is None or subscription.coupon_until >= period_start):
        discount = subtotal * c.percent_off / 100 if c.percent_off else (c.amount_off or ZERO)
    try:
        return _issue(account=account, subscription=subscription, period_start=period_start, period_end=period_end,
                      lines=lines, discount=discount)
    except IntegrityError:
        raise ValidationError({"period": [_("This period is already invoiced.")]}) from None


@transaction.atomic
def renew_due(today: dt.date | None = None) -> int:
    """A07 (nightly) — end of trial or of period: next period and its invoice; cancellation requested → cancelled."""
    today = today or timezone.localdate()
    count = 0
    due = Subscription.objects.select_for_update().filter(current_period_end__lte=today).exclude(
        status__in=[Subscription.Status.CANCELLED, Subscription.Status.SUSPENDED])
    for sub in due:
        if sub.cancel_at_period_end:
            sub.status = Subscription.Status.CANCELLED
            sub.save(update_fields=["status"])
            continue
        start = sub.current_period_end
        sub.current_period_start, sub.current_period_end = start, add_period(start, sub.period)
        if sub.status == Subscription.Status.TRIALING:
            sub.status = Subscription.Status.ACTIVE
        sub.save()
        if not sub.plan.on_quote:
            issue_invoice(subscription=sub, period_start=sub.current_period_start, period_end=sub.current_period_end)
        count += 1
    return count


@transaction.atomic
def credit_note(*, actor, invoice: Invoice, amount: Decimal, reason: str) -> CreditNote:
    """A11 — RG03: correction of an issued invoice."""
    ensure_operator(actor)
    if not reason.strip():
        raise ValidationError({"reason": [_("A reason is required.")]})
    credited = invoice.credit_notes.aggregate(s=Sum("amount"))["s"] or ZERO
    amount = money(amount, invoice.currency)
    if amount <= 0 or credited + amount > invoice.total:
        raise ValidationError({"amount": [_("The credit cannot exceed the invoice.")]})
    note = CreditNote.objects.create(invoice=invoice, amount=amount, reason=reason.strip(), created_by=actor,
                                     number=next_number("credit", "AV-{YYYY}-{SEQ:6}", timezone.localdate()))
    if credited + amount == invoice.total and invoice.status == Invoice.Status.OPEN:
        invoice.status = Invoice.Status.VOID
        invoice.save(update_fields=["status"])
    audit.log(actor=actor, action="billing.credit_note", obj=invoice.account,
              data={"invoice": invoice.number, "number": note.number, "amount": str(amount)})
    return note


def render_invoice_pdf(invoice: Invoice) -> bytes:
    """PDF through the document engine (121), letterhead of the operator entity."""
    from modules.documents.services import render_pdf
    cfg = BillingSettings.get()
    entity_id = cfg.issuer_entity_id or Entity.objects.order_by("pk").values_list("pk", flat=True).first()
    if entity_id is None:
        raise ValidationError({"issuer": [_("Create the operator entity first (invoice letterhead).")]})
    a = invoice.account
    lines = "\n".join(f"{line.description} : {line.quantity.normalize()} × {line.unit_price} = {line.amount} "
                      f"{invoice.currency}" for line in invoice.lines.all())
    body = (f"Client : {a.legal_name}\n{a.address}\nN° fiscal : {a.tax_id or '—'}\n\n"
            f"Période : du {invoice.period_start:%d/%m/%Y} au {invoice.period_end:%d/%m/%Y}\n"
            f"Date : {invoice.issued_on:%d/%m/%Y} — échéance : {invoice.due_on:%d/%m/%Y}\n\n{lines}\n\n"
            f"Sous-total : {invoice.subtotal} {invoice.currency}\nRemise : {invoice.discount} {invoice.currency}\n"
            f"Taxe ({invoice.tax_rate.normalize()} %) : {invoice.tax} {invoice.currency}\n"
            f"TOTAL : {invoice.total} {invoice.currency}\nÉtat : {invoice.get_status_display()}")
    return render_pdf(entity_id=entity_id, body=body, title=f"Facture {invoice.number}")


# ---- gateways and payments (SD06, SD07) ---------------------------------------------------------

@transaction.atomic
def save_gateway(*, actor, gateway: str, name: str, secrets: dict | None = None, options: dict | None = None,
                 test_mode: bool = True, countries: list[str] | None = None, currencies: list[str] | None = None,
                 priority: int = 10, is_active: bool = False, account: GatewayAccount | None = None) -> GatewayAccount:
    """A08 — the operator configures a provider; credentials encrypted, never returned."""
    ensure_operator(actor)
    cls = get_class(gateway)
    acc = account or GatewayAccount(gateway=gateway)
    acc.name, acc.options, acc.test_mode, acc.priority = name or cls.label, options or {}, test_mode, priority
    acc.countries = [c.upper() for c in countries or []]
    acc.currencies = [c.upper() for c in currencies or []]
    if secrets is not None:
        missing = [k for k in cls.credentials if not secrets.get(k)]
        if missing and is_active:
            raise ValidationError({"secrets": [_("Missing: %(fields)s") % {"fields": ", ".join(missing)}]})
        acc.secret_encrypted = encrypt_json({k: v for k, v in secrets.items() if v}) if secrets else ""
    acc.is_active = is_active
    acc.save()
    audit.log(actor=actor, action="billing.gateway_saved", obj=acc, data={"gateway": gateway, "active": is_active})
    return acc


def gateway_of(acc: GatewayAccount):
    return get_class(acc.gateway)(secrets=decrypt_json(acc.secret_encrypted) if acc.secret_encrypted else {},
                                  options=acc.options, test_mode=acc.test_mode)


def test_gateway(*, actor, account: GatewayAccount) -> str:
    ensure_operator(actor)
    try:
        gateway_of(account).test()
    except GatewayError as e:
        return str(e)[:300]
    return ""


def available_gateways(account: BillingAccount) -> list[GatewayAccount]:
    """Providers offered to the customer: active, country and currency accepted."""
    return [g for g in GatewayAccount.objects.filter(is_active=True)
            if (not g.countries or account.country in g.countries)
            and (not g.currencies or account.currency in g.currencies)]


def _urls(payment: Payment) -> tuple[str, str]:
    front = str(getattr(django_settings, "OMNI_FRONTEND_URL", "http://localhost:3000")).rstrip("/")
    api = str(getattr(django_settings, "OMNI_PUBLIC_API_URL", "http://127.0.0.1:8000/api/v1")).rstrip("/")
    return f"{front}/billing?payment={payment.pk}", f"{api}/billing/webhooks/{payment.gateway.gateway}"


@transaction.atomic
def start_payment(*, actor, invoice: Invoice, gateway_account_id: int) -> Payment:
    """A09 — payment attempt: redirection to the provider, or transfer instructions."""
    ensure_manage(actor, invoice.account)
    if invoice.status != Invoice.Status.OPEN:
        raise ValidationError({"invoice": [_("This invoice is not to be paid.")]})
    acc = next((g for g in available_gateways(invoice.account) if g.pk == gateway_account_id), None)
    if acc is None:
        raise ValidationError({"gateway": [_("This payment method is not available for your account.")]})
    payment = Payment.objects.create(invoice=invoice, gateway=acc, amount=invoice.total - _paid(invoice),
                                     currency=invoice.currency, created_by=actor)
    return_url, notify_url = _urls(payment)
    try:
        result = gateway_of(acc).checkout(payment=payment, customer_email=invoice.account.email,
                                          return_url=return_url, notify_url=notify_url)
    except GatewayError as e:
        payment.status, payment.error = Payment.Status.FAILED, str(e)[:300]    # kept: trace of the attempt
        payment.save(update_fields=["status", "error"])
        audit.log(actor=actor, action="billing.payment_refused", obj=invoice.account,
                  data={"invoice": invoice.number, "gateway": acc.gateway, "error": payment.error})
        return payment
    payment.external_id, payment.checkout_url, payment.instructions = (result.external_id, result.redirect_url,
                                                                       result.instructions)
    payment.save(update_fields=["external_id", "checkout_url", "instructions"])
    audit.log(actor=actor, action="billing.payment_started", obj=invoice.account,
              data={"invoice": invoice.number, "gateway": acc.gateway})
    return payment


def _paid(invoice: Invoice) -> Decimal:
    return invoice.payments.filter(status=Payment.Status.SUCCEEDED).aggregate(s=Sum("amount"))["s"] or ZERO


@transaction.atomic
def apply_status(payment: Payment, status: str) -> Payment:
    """RG04 / RG07 — the only place where a payment changes status."""
    payment = Payment.objects.select_for_update().get(pk=payment.pk)
    if status == payment.status or payment.status in {Payment.Status.SUCCEEDED, Payment.Status.REFUNDED} and \
            status != Payment.Status.REFUNDED:
        return payment
    if status not in Payment.Status.values:
        return payment
    payment.status = status
    payment.save(update_fields=["status", "updated_at"])
    invoice = payment.invoice
    if status == Payment.Status.SUCCEEDED and invoice.status == Invoice.Status.OPEN and _paid(invoice) >= invoice.total:
        invoice.status, invoice.paid_at = Invoice.Status.PAID, timezone.now()
        invoice.save(update_fields=["status", "paid_at"])
        events.emit(events.INVOICE_PAID, invoice_id=str(invoice.pk), number=invoice.number,
                    organisation_id=invoice.account.organisation_id)
        _reactivate(invoice.account)
    return payment


def _reactivate(account: BillingAccount) -> None:
    if account.invoices.filter(status=Invoice.Status.OPEN, due_on__lt=timezone.localdate()).exists():
        return
    for sub in account.subscriptions.filter(status__in=[Subscription.Status.PAST_DUE, Subscription.Status.SUSPENDED]):
        was_suspended = sub.status == Subscription.Status.SUSPENDED
        sub.status, sub.suspended_at = Subscription.Status.ACTIVE, None
        sub.save(update_fields=["status", "suspended_at"])
        if was_suspended:
            events.emit(events.REACTIVATED, organisation_id=account.organisation_id)


def handle_notification(*, gateway: str, headers: dict[str, str], body: bytes) -> int:
    """A10 — provider notification: authenticity checked by each configured account, processed once (RG05)."""
    accounts = GatewayAccount.objects.filter(gateway=gateway, is_active=True)
    if not accounts:
        raise SignatureError("no active account for this gateway")
    last: Exception | None = None
    for acc in accounts:
        try:
            notices = gateway_of(acc).parse_notification(headers=headers, body=body)
        except SignatureError as e:
            last = e
            continue
        handled = 0
        for n in notices:
            try:
                with transaction.atomic():
                    ev = PaymentEvent.objects.create(gateway=gateway, event_id=n.event_id[:150], kind=n.kind[:60])
            except IntegrityError:
                continue                                   # already processed
            payment = Payment.objects.filter(gateway__gateway=gateway).filter(
                Q(external_id=n.external_id) | Q(pk__in=_uuid_or_none(n.external_id))).first()
            if payment:
                ev.payment = payment
                ev.save(update_fields=["payment"])
                apply_status(payment, n.status)
                handled += 1
        return handled
    raise last or SignatureError("rejected")


def _uuid_or_none(value: str) -> list[str]:
    import uuid
    try:
        return [str(uuid.UUID(value))]
    except (ValueError, TypeError):
        return []


def confirm_return(*, actor, payment: Payment, params: dict) -> Payment:
    """A09b — the customer is back from the provider: server-side check (never trusted from the browser)."""
    ensure_manage(actor, payment.invoice.account)
    if payment.status != Payment.Status.PENDING:
        return payment
    try:
        status = gateway_of(payment.gateway).confirm_return(payment=payment, params=params)
    except GatewayError as e:
        logger.warning("return check failed for %s: %s", payment.pk, e)
        return payment
    return apply_status(payment, status) if status else payment


@transaction.atomic
def record_transfer(*, actor, invoice: Invoice, reference: str) -> Payment:
    """A12 — the operator records a bank transfer received."""
    ensure_operator(actor)
    if not reference.strip():
        raise ValidationError({"reference": [_("Enter the transfer reference.")]})
    acc = GatewayAccount.objects.filter(gateway="transfer").first() or GatewayAccount.objects.create(
        gateway="transfer", name="Virement bancaire", is_active=False)
    payment = Payment.objects.create(invoice=invoice, gateway=acc, amount=invoice.total - _paid(invoice),
                                     currency=invoice.currency, external_id=reference.strip()[:120], created_by=actor)
    audit.log(actor=actor, action="billing.transfer_recorded", obj=invoice.account,
              data={"invoice": invoice.number, "reference": reference})
    return apply_status(payment, Payment.Status.SUCCEEDED)


@transaction.atomic
def refund(*, actor, payment: Payment, amount: Decimal, reason: str) -> CreditNote:
    """A11 — refund through the provider and credit note."""
    ensure_operator(actor)
    if payment.status != Payment.Status.SUCCEEDED:
        raise ValidationError({"payment": [_("Only a succeeded payment can be refunded.")]})
    amount = money(amount, payment.currency)
    if amount <= 0 or amount > payment.amount:
        raise ValidationError({"amount": [_("The refund cannot exceed the payment.")]})
    if payment.gateway.gateway != "transfer":
        try:
            gateway_of(payment.gateway).refund(payment=payment, amount=amount)
        except GatewayError as e:
            raise ValidationError({"gateway": [str(e)[:300]]}) from None
    note = credit_note(actor=actor, invoice=payment.invoice, amount=amount, reason=reason)
    if amount == payment.amount:
        apply_status(payment, Payment.Status.REFUNDED)
    return note


# ---- dunning and suspension (SD08) --------------------------------------------------------------

def dunning_run(today: dt.date | None = None) -> dict:
    """A13 (nightly) — reminders at the configured days, past due, suspension (read only), cancellation."""
    today = today or timezone.localdate()
    cfg = BillingSettings.get()
    steps = sorted(int(d) for d in cfg.dunning_days)
    out = {"reminded": 0, "suspended": 0, "cancelled": 0}
    for invoice in Invoice.objects.filter(status=Invoice.Status.OPEN, due_on__lt=today).select_related("account"):
        late = (today - invoice.due_on).days
        level = sum(1 for d in steps if late >= d)
        with transaction.atomic():
            if level > invoice.dunning_level:
                invoice.dunning_level = level
                invoice.save(update_fields=["dunning_level"])
                _remind(invoice, late)
                out["reminded"] += 1
            for sub in invoice.account.subscriptions.exclude(status=Subscription.Status.CANCELLED):
                if late >= cfg.cancel_after_days:
                    sub.status = Subscription.Status.CANCELLED
                    out["cancelled"] += 1
                elif late >= cfg.suspend_after_days and sub.status != Subscription.Status.SUSPENDED:
                    sub.status, sub.suspended_at = Subscription.Status.SUSPENDED, timezone.now()
                    events.emit(events.SUSPENDED, organisation_id=invoice.account.organisation_id)
                    out["suspended"] += 1
                elif sub.status in {Subscription.Status.ACTIVE, Subscription.Status.TRIALING}:
                    sub.status = Subscription.Status.PAST_DUE
                sub.save(update_fields=["status", "suspended_at"])
    return out


def _remind(invoice: Invoice, late: int) -> None:
    events.emit(events.OVERDUE, invoice_id=str(invoice.pk), number=invoice.number, days_late=late,
                organisation_id=invoice.account.organisation_id)
    try:
        send_mail(subject=_("Invoice %(number)s is overdue") % {"number": invoice.number},
                  message=_("Invoice %(number)s (%(total)s %(currency)s) is %(days)s days overdue. Pay it from "
                            "Omni → Billing to avoid the suspension of your account.") % {
                      "number": invoice.number, "total": invoice.total, "currency": invoice.currency, "days": late},
                  from_email=None, recipient_list=[invoice.account.email])
    except Exception:  # noqa: BLE001 — the reminder is also visible in the portal
        logger.exception("reminder email failed for %s", invoice.number)


def is_read_only(user) -> bool:
    """RG07 — every organisation of the user is suspended (edition Cloud only)."""
    if not getattr(user, "is_authenticated", False) or user.is_superuser:
        return False
    from omni.core.permissions import accessible_entities
    orgs = set(accessible_entities(user).values_list("organisation_id", flat=True))
    if not orgs:
        return False
    suspended = set(Subscription.objects.filter(account__organisation_id__in=orgs,
                                                status=Subscription.Status.SUSPENDED)
                    .values_list("account__organisation_id", flat=True))
    return orgs <= suspended
