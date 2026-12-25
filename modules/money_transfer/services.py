"""Rules of module 98 (RG01–RG25): see docs/02-fonctionnalites.md."""
from __future__ import annotations

import datetime as dt
import hashlib
import secrets
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Count, F, Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from country_packs.compliance_aml import services as aml
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import assign_number, emit, payload, require

from .models import (Agent, CommissionLine, CommissionStatement, Corridor, Currency, Exchange, ExchangeRate, FeeBand,
                     Float, FloatMovement, FloatRequest, PayoutAttempt, SavedReceiver, Settlement, TillCount,
                     Transfer, TransferAmendment)

M = "money_transfer"
ZERO = Decimal("0")
UNIT = Decimal("1")
LIVE = ["on_hold", "available", "paid"]


def _p(key, e):
    return get_setting(M, key, entity=e)


def _local(e) -> str:
    return str(_p("currency.local", e))


# ── SD04 Prices ─────────────────────────────────────────────────────────────────────────────────
def fee_for(corridor: Corridor, amount: Decimal) -> Decimal:
    """RG01 fee from the corridor grid: the first band whose ceiling covers the amount (fixed + %)."""
    band = FeeBand.objects.filter(corridor=corridor, up_to__gte=amount).order_by("up_to").first()
    require(band is not None, "RG01", _("No fee band for this amount."), "amount")
    return (band.fixed + amount * band.percent / 100).quantize(UNIT, ROUND_HALF_UP)


def rate_for(entity_id: int, base: str, quote: str, side: str = "mid", at=None) -> Decimal:
    """RG03 / RG14 current published rate base→quote; 'buy' / 'sell' apply the bureau's margins; the inverse
    pair is used when only quote→base is published; a rate older than P02 hours is refused."""
    if base == quote:
        return Decimal("1")
    at = at or timezone.now()
    published = ExchangeRate.objects.filter(entity_id=entity_id, valid_from__lte=at, published_by__isnull=False)
    r = published.filter(base=base, quote=quote).first()
    inverse = False
    if r is None:
        r = published.filter(base=quote, quote=base).first()
        inverse = True
    require(r is not None, "RG03", _("No published exchange rate %(b)s/%(q)s.") % {"b": base, "q": quote})
    mid = (Decimal(1) / r.mid) if inverse else r.mid
    max_age = int(_p("rate.max_age_hours", entity_id))
    require(timezone.now() - r.valid_from <= dt.timedelta(hours=max_age), "RG03",
            _("The exchange rate is older than %(h)s h.") % {"h": max_age})
    if side == "buy":            # the bureau buys the base currency: pays less
        return mid * (1 - r.buy_margin / 100)
    if side == "sell":           # the bureau sells the base currency: charges more
        return mid * (1 + r.sell_margin / 100)
    return mid


def validate_rate(r: ExchangeRate) -> None:
    require(r.mid > 0 and r.base != r.quote, "RG14", _("Invalid rate."), "mid")
    if r.pk:
        require(ExchangeRate.objects.get(pk=r.pk).published_by_id is None, "RG14",
                _("A published rate is not modified: publish a new one."))


def publish_rate(r: ExchangeRate, actor, data=None) -> ExchangeRate:
    """RG14 a rate is used only once published by someone with the right; it is then frozen."""
    ensure_perm(actor, f"{M}.publish_rate", entity_id=r.entity_id)
    require(r.published_by_id is None, "RG14", _("Already published."))
    r.published_by = actor
    r.save(update_fields=["published_by"])
    emit("money_transfer.rate.published", payload(r, actor, base=r.base, quote=r.quote, mid=str(r.mid)))
    return r


# ── SD03 Liquidity ──────────────────────────────────────────────────────────────────────────────
def move_float(agent: Agent, cur: str, delta, *, kind: str, reference: str = "", check: bool = True) -> Float:
    """RG04 an agent pays out only from its float; a float never goes negative.
    RG16 every change is journaled with the balance after."""
    delta = Decimal(delta)
    f, _c = Float.objects.select_for_update().get_or_create(entity_id=agent.entity_id, agent=agent, currency=cur)
    if check and delta < 0:
        require(f.balance + delta >= 0, "RG04", _("Insufficient float at %(a)s (%(b)s %(c)s).")
                % {"a": agent.code, "b": f.balance, "c": cur})
    Float.objects.filter(pk=f.pk).update(balance=F("balance") + delta)
    f.refresh_from_db()
    FloatMovement.objects.create(entity_id=f.entity_id, float=f, kind=kind, amount=delta, balance_after=f.balance,
                                 reference=reference[:60])
    if f.low_alert and f.balance < f.low_alert:
        emit("money_transfer.float.low", payload(f, None, agent=agent.code, currency=cur, balance=str(f.balance)))
    if f.high_alert and f.balance > f.high_alert:
        emit("money_transfer.float.high", payload(f, None, agent=agent.code, currency=cur, balance=str(f.balance)))
    return f


def guard_approve_request(r: FloatRequest, actor, data) -> None:
    """RG17 a supply or removal is approved by someone other than the requester."""
    require(r.created_by_id != actor.pk, "RG17", _("The requester cannot approve the request."))
    r.approved_by = actor


def guard_execute_request(r: FloatRequest, actor, data) -> None:
    sign = 1 if r.direction == "supply" else -1
    move_float(r.agent, r.currency, sign * r.amount, kind=r.direction, reference=f"REQ-{r.pk}")


def validate_request(r: FloatRequest) -> None:
    require(r.amount > 0, "RG17", _("The amount must be positive."), "amount")
    require(r.agent.status == "active", "RG17", _("The agent is not active."), "agent")


def validate_count(c: TillCount) -> None:
    """RG18 expected = float balance at the count; difference = counted − expected."""
    if c.pk:
        return
    f = Float.objects.filter(agent=c.agent, currency=c.currency).first()
    c.expected = f.balance if f else ZERO
    c.difference = c.counted - c.expected
    tolerance = Decimal(str(_p("till.tolerance", c.entity_id)))
    require(abs(c.difference) <= tolerance or bool(c.note.strip()), "RG18",
            _("Difference of %(d)s: explain it.") % {"d": c.difference}, "note")


def guard_validate_count(c: TillCount, actor, data) -> None:
    """RG18 validated by someone other than the counter; the difference is booked on the float."""
    require(c.created_by_id != actor.pk, "RG18", _("The person who counted cannot validate."))
    if c.difference:
        move_float(c.agent, c.currency, c.difference, kind="count", reference=f"COUNT-{c.pk}", check=False)


# ── SD02 Network ────────────────────────────────────────────────────────────────────────────────
def validate_agent(a: Agent) -> None:
    require(not a.parent_id or a.parent_id != a.pk, "RG24", _("An agent cannot be its own master agent."), "parent")
    require(not (a.contract_start and a.contract_end) or a.contract_end >= a.contract_start, "RG24",
            _("The contract ends before it starts."), "contract_end")
    require(a.kind != "sub" or bool(a.license_number) or not _p("agent.licence_required", a.entity_id), "RG24",
            _("A sub-agent needs its licence number."), "license_number")


def effect_suspend(a: Agent, actor, data) -> None:
    a.is_active = False


def effect_reactivate(a: Agent, actor, data) -> None:
    a.is_active = True


def guard_terminate(a: Agent, actor, data) -> None:
    """RG24 an agent is terminated once its floats are empty and nothing awaits its payout."""
    require(not a.floats.exclude(balance=0).exists(), "RG24", _("Bring the floats back to zero first."))
    require(not CommissionStatement.objects.filter(agent=a).exclude(status="paid").exists(), "RG24",
            _("Pay the commissions first."))
    a.is_active = False


def _agent_ok(agent: Agent) -> bool:
    return agent.status == "active" and agent.is_active and (
        not agent.contract_end or agent.contract_end >= timezone.localdate())


# ── SD05 Transfers ──────────────────────────────────────────────────────────────────────────────
def validate_transfer(t: Transfer) -> None:
    """RG02 corridor and agent open, limits per transfer, per sender per day and per month, agent daily limit;
    RG23 sender identified (GAFI R16) from P11; payout method offered by the corridor; fee, rate and
    payout amount quoted."""
    if t.status != "draft":
        return
    c, e = t.corridor, t.entity_id
    require(c.is_active and t.send_agent.can_send and _agent_ok(t.send_agent), "RG02",
            _("Corridor or agent not open for sending."))
    require(t.send_agent.country == c.from_country, "RG02", _("The agent is not in the sending country."))
    require(t.payout_method in [m.strip() for m in c.payout_methods.split(",")], "RG02",
            _("This payout method is not offered on this corridor."), "payout_method")
    require(t.payout_method == "cash" or bool(t.payout_account), "RG02", _("Give the mobile number or account."),
            "payout_account")
    if c.max_per_transfer:
        require(t.amount <= c.max_per_transfer, "RG02", _("Above the corridor maximum %(m)s.")
                % {"m": c.max_per_transfer}, "amount")
    today = timezone.localdate()
    mine = Transfer.objects.filter(sender=t.sender, corridor=c, status__in=LIVE).exclude(pk=t.pk)
    if c.max_per_day:
        day = mine.filter(sent_at__date=today).aggregate(s=Sum("amount"))["s"] or ZERO
        require(day + t.amount <= c.max_per_day, "RG02", _("Daily limit of the sender reached."), "amount")
    if c.max_per_month:
        month = mine.filter(sent_at__year=today.year, sent_at__month=today.month).aggregate(
            s=Sum("amount"))["s"] or ZERO
        require(month + t.amount <= c.max_per_month, "RG02", _("Monthly limit of the sender reached."), "amount")
    if t.send_agent.daily_send_limit:
        agent_day = Transfer.objects.filter(send_agent=t.send_agent, sent_at__date=today, status__in=LIVE).exclude(
            pk=t.pk).aggregate(s=Sum("amount"))["s"] or ZERO
        require(agent_day + t.amount <= t.send_agent.daily_send_limit, "RG02",
                _("Daily sending limit of the agent reached."), "amount")
    if t.amount >= Decimal(str(_p("kyc.sender_id_from", e))):
        require(t.sender_id_type_id is not None and bool(t.sender_id_number), "RG23",
                _("Record the sender's identity document."), "sender_id_number")
    if t.purpose_type_id and t.purpose_type.requires_proof:
        require(bool(t.purpose.strip()), "RG23", _("Give the details and keep the proof of the purpose."), "purpose")
    t.receiver_country = t.receiver_country or c.to_country
    t.fee = fee_for(c, t.amount)
    t.rate = rate_for(e, c.send_currency, c.receive_currency, "buy")
    t.payout_amount = (t.amount * t.rate).quantize(UNIT, ROUND_DOWN)


def quote(t: Transfer, actor=None, data=None) -> dict:
    """Price shown to the sender before sending (CPMI principles): fee, rate, amount received, total to pay."""
    return {"amount": t.amount, "fee": t.fee, "total": t.amount + t.fee, "rate": t.rate,
            "payout_amount": t.payout_amount, "receive_currency": t.corridor.receive_currency,
            "expires_after_days": _p("transfer.expiry_days", t.entity_id)}


def _hash(t: Transfer, code: str) -> str:
    return hashlib.sha256(f"{t.number}:{code}".encode()).hexdigest()


@transaction.atomic
def send(t: Transfer, actor, data=None) -> dict:
    """F02 send: the sender pays amount + fee (module 28), AML screening (pack); the transfer becomes
    available or goes on hold. RG05 the secret code is shown once, only its hash is kept; RG19 it expires
    after P10 days; the receiver is saved among the sender's usual receivers."""
    ensure_perm(actor, f"{M}.send_transfer", entity_id=t.entity_id)
    t = Transfer.objects.select_for_update().get(pk=t.pk)
    require(t.status == "draft", "RG05", _("Already sent."))
    validate_transfer(t)
    res = aml.check_operation(entity_id=t.entity_id, contact_id=t.sender_id, contact_name=str(t.sender),
                              amount=t.amount, currency=t.corridor.send_currency, source=M)
    t.aml_alerts = res["alerts"]
    from modules.payments.services import confirm_payment, request_payment
    pay = request_payment(entity_id=t.entity_id, amount=t.amount + t.fee, method_code=(data or {}).get("method", "cash"),
                          actor=actor, source=M, source_ref=str(t.pk), party_id=t.sender_id,
                          currency=t.corridor.send_currency, label=_("Transfer %(n)s") % {"n": t.number})
    confirm_payment(payment=pay, actor=actor, reference=(data or {}).get("reference", ""))
    t.payment_number = pay.number
    move_float(t.send_agent, t.corridor.send_currency, t.amount + t.fee, kind="send", reference=t.number, check=False)
    code = f"{secrets.randbelow(10 ** 8):08d}"
    t.secret_hash, t.sent_at = _hash(t, code), timezone.now()
    t.expires_on = timezone.localdate() + dt.timedelta(days=int(_p("transfer.expiry_days", t.entity_id)))
    t.save(update_fields=["aml_alerts", "payment_number", "secret_hash", "sent_at", "expires_on", "fee", "rate",
                          "payout_amount", "receiver_country"])
    SavedReceiver.objects.get_or_create(entity_id=t.entity_id, sender_id=t.sender_id, phone=t.receiver_phone,
                                        defaults={"name": t.receiver_name, "country": t.receiver_country,
                                                  "relation": t.receiver_relation, "created_by": actor})
    from .workflows import transfer_flow
    hold = not res["allowed"] or (res["alerts"] and _p("aml.hold_on_alert", t.entity_id))
    t = transfer_flow.run(t, "hold" if hold else "release", actor=actor,
                          data={"reason": "; ".join(res["reasons"])} if hold else {})
    return {"number": t.number, "status": t.status, "secret_code": code, "payout_amount": str(t.payout_amount),
            "receive_currency": t.corridor.receive_currency, "expires_on": t.expires_on}


def guard_release(t: Transfer, actor, data) -> None:
    """RG06 a transfer on hold is released by compliance only (perm review_transfer, not its sender)."""
    if t.status == "on_hold":
        ensure_perm(actor, f"{M}.review_transfer", entity_id=t.entity_id)
        require(t.created_by_id != actor.pk, "RG06", _("The person who sent it cannot release it."))


@transaction.atomic
def pay_out(t: Transfer, actor, data):
    """F03 payout: right code (RG07: every try is recorded; a wrong code answers « not paid » with the tries
    left, and blocks the payout after P04 wrong codes), agent in the destination country (RG08), receiver ID
    recorded (RG09), float of the paying agent debited (RG04)."""
    ensure_perm(actor, f"{M}.pay_transfer", entity_id=t.entity_id)
    t = Transfer.objects.select_for_update().get(pk=t.pk)
    require(t.status == "available", "RG07", _("Not available for payout."))
    require(not t.blocked, "RG07", _("Too many wrong codes: payout blocked, contact compliance."))
    agent = Agent.objects.get(pk=data["agent_id"], entity_id=t.entity_id)
    require(agent.can_pay and _agent_ok(agent) and agent.country == t.corridor.to_country, "RG08",
            _("This agent cannot pay this transfer."))
    if _hash(t, str(data.get("secret_code", ""))) != t.secret_hash:
        PayoutAttempt.objects.create(entity_id=t.entity_id, transfer=t, agent=agent, success=False,
                                     detail="wrong code", created_by=actor)
        wrong = t.attempts.filter(success=False).exclude(detail="cleared").count()
        left = max(int(_p("payout.max_attempts", t.entity_id)) - wrong, 0)
        if not left:
            Transfer.objects.filter(pk=t.pk).update(blocked=True)
            emit("money_transfer.transfer.blocked", payload(t, actor, attempts=wrong))
        return {"paid": False, "rule": "RG07", "message": _("Wrong secret code."), "attempts_left": left}
    receiver_id = data.get("receiver_id_number")
    require(bool(receiver_id), "RG09", _("Record the receiver's ID document."), "receiver_id_number")
    move_float(agent, t.corridor.receive_currency, -t.payout_amount, kind="payout", reference=t.number)
    PayoutAttempt.objects.create(entity_id=t.entity_id, transfer=t, agent=agent, success=True, created_by=actor)
    t.pay_agent, t.receiver_id_number, t.paid_at = agent, receiver_id, timezone.now()
    t.save(update_fields=["pay_agent", "receiver_id_number", "paid_at"])
    from .workflows import transfer_flow
    return transfer_flow.run(t, "pay", actor=actor)


def unblock(t: Transfer, actor, data) -> Transfer:
    """Compliance lifts the block after checking the receiver (RG07)."""
    ensure_perm(actor, f"{M}.review_transfer", entity_id=t.entity_id)
    Transfer.objects.filter(pk=t.pk).update(blocked=False)
    PayoutAttempt.objects.filter(transfer=t, success=False).update(detail="cleared")
    return Transfer.objects.get(pk=t.pk)


@transaction.atomic
def mark_paid_abroad(t: Transfer, actor, data) -> Transfer:
    """F03b a transfer of a correspondent corridor is paid on the correspondent's side: its reference is kept."""
    ensure_perm(actor, f"{M}.pay_transfer", entity_id=t.entity_id)
    require(t.corridor.correspondent_id is not None, "RG22", _("This corridor has no correspondent."))
    ref = (data.get("reference") or "").strip()
    require(bool(ref), "RG22", _("Give the correspondent's payment reference."), "reference")
    t.receiver_id_number = ref[:60]
    t.paid_at = timezone.now()
    t.save(update_fields=["receiver_id_number", "paid_at"])
    from .workflows import transfer_flow
    return transfer_flow.run(t, "pay", actor=actor)


def _refund(t: Transfer, actor, reason: str, *, fee_back: bool) -> None:
    from modules.payments.models import Payment
    from modules.payments.services import refund_payment
    back = t.amount + (t.fee if fee_back else ZERO)
    if t.payment_number:
        refund_payment(payment=Payment.objects.get(number=t.payment_number), amount=back, reason=reason, actor=actor)
    move_float(t.send_agent, t.corridor.send_currency, -back, kind="refund", reference=t.number, check=False)
    t.refunded = back


def effect_cancel(t: Transfer, actor, data) -> None:
    """RG10 cancellation refunds the principal; the fee is refunded only if P05 or within P06 minutes."""
    minutes = (timezone.now() - (t.sent_at or timezone.now())).total_seconds() / 60
    _refund(t, actor, data.get("reason", ""), fee_back=bool(_p("cancel.refund_fee", t.entity_id)
                                                           or minutes <= int(_p("cancel.free_minutes", t.entity_id))))


def refund_expired(t: Transfer, actor, data=None) -> Transfer:
    """RG19 an expired transfer is refunded when the sender comes back (principal; fee per P05)."""
    ensure_perm(actor, f"{M}.cancel_transfer", entity_id=t.entity_id)
    with transaction.atomic():
        t = Transfer.objects.select_for_update().get(pk=t.pk)
        require(t.status == "expired" and not t.refunded, "RG19", _("Only an expired transfer not refunded yet."))
        _refund(t, actor, _("Expired"), fee_back=bool(_p("cancel.refund_fee", t.entity_id)))
        t.save(update_fields=["refunded"])
    return t


def expire_transfers(*, entity_id: int, on: dt.date | None = None) -> int:
    """RG19 available transfers not paid by their expiry date become expired (refund at the counter)."""
    on = on or timezone.localdate()
    qs = Transfer.objects.filter(entity_id=entity_id, status="available", expires_on__lt=on)
    ids = list(qs.values_list("pk", flat=True))
    qs.update(status="expired", status_reason=_("Not collected before the expiry date"))
    for pk in ids:
        emit("money_transfer.transfer.expired", {"id": pk, "entity_id": entity_id})
    return len(ids)


def validate_amendment(a: TransferAmendment) -> None:
    """RG20 only an available transfer is amended; the fee P12 is recorded."""
    if a.pk:
        return
    require(a.transfer.status == "available", "RG20", _("Only a transfer available for payout is amended."),
            "transfer")
    require(not a.transfer.amendments.filter(status="requested").exists(), "RG20",
            _("An amendment is already pending."), "transfer")
    a.old_receiver_name = a.transfer.receiver_name
    a.fee = Decimal(str(_p("amend.fee", a.entity_id)))


def guard_apply_amendment(a: TransferAmendment, actor, data) -> None:
    """RG20 compliance applies it (not the requester); the new receiver is screened; the fee goes to the till."""
    require(a.created_by_id != actor.pk, "RG20", _("The requester cannot apply the amendment."))
    t = Transfer.objects.select_for_update().get(pk=a.transfer_id)
    require(t.status == "available", "RG20", _("The transfer is no longer available."))
    hits = aml.screen_name(entity_id=t.entity_id, name=a.new_receiver_name)
    require(not hits, "RG20", _("The new receiver matches a watchlist."))
    t.receiver_name = a.new_receiver_name
    t.receiver_phone = a.new_receiver_phone or t.receiver_phone
    t.save(update_fields=["receiver_name", "receiver_phone"])
    if a.fee:
        move_float(t.send_agent, t.corridor.send_currency, a.fee, kind="send", reference=f"AMD-{a.pk}", check=False)


# ── SD06 Exchange counter ───────────────────────────────────────────────────────────────────────
@transaction.atomic
def validate_exchange(x: Exchange) -> None:
    """F05 RG11 FX operation at the posted rate, margin recorded; RG15 currency traded and within its limits,
    agent authorised; RG12 from P07: identity document, purpose and AML screening; floats move in both
    currencies (RG04)."""
    if x.pk:
        return
    e = x.entity_id
    local = _local(e)
    cur = Currency.objects.filter(entity_id=e, code__iexact=x.foreign_currency, is_active=True).first()
    if Currency.objects.filter(entity_id=e).exists():
        require(cur is not None and cur.for_exchange, "RG15", _("This currency is not traded."), "foreign_currency")
        require(not cur.min_amount or x.foreign_amount >= cur.min_amount, "RG15",
                _("Below the minimum %(m)s.") % {"m": cur.min_amount}, "foreign_amount")
        require(not cur.max_amount or x.foreign_amount <= cur.max_amount, "RG15",
                _("Above the maximum %(m)s.") % {"m": cur.max_amount}, "foreign_amount")
    require(x.agent.can_exchange or x.agent.kind == "branch", "RG15", _("This agent has no exchange counter."),
            "agent")
    require(_agent_ok(x.agent), "RG15", _("The agent is not active."), "agent")
    mid = rate_for(e, x.foreign_currency, local, "mid")
    x.rate = rate_for(e, x.foreign_currency, local, x.side)
    x.local_amount = (x.foreign_amount * x.rate).quantize(UNIT, ROUND_HALF_UP)
    x.margin = abs((x.foreign_amount * mid).quantize(UNIT, ROUND_HALF_UP) - x.local_amount)
    if x.local_amount >= Decimal(str(_p("fx.declaration_threshold", e))):
        require(bool(x.purpose), "RG12", _("State the purpose of the operation."), "purpose")
        require(x.id_document_type_id is not None and bool(x.id_document_number), "RG12",
                _("Record the customer's identity document."), "id_document_number")
        res = aml.check_operation(entity_id=e, contact_id=x.customer_id, contact_name=str(x.customer),
                                  amount=x.local_amount, currency=local, source=M)
        require(res["allowed"], "RG12", _("Blocked by the AML controls: %(r)s") % {"r": ", ".join(res["reasons"])})
    assign_number(x, module=M, setting="numbering.exchange_pattern", name="exchange", on=timezone.localdate())
    if x.side == "buy":
        move_float(x.agent, local, -x.local_amount, kind="fx_out", reference=x.number)
        move_float(x.agent, x.foreign_currency, x.foreign_amount, kind="fx_in", reference=x.number, check=False)
    else:
        move_float(x.agent, x.foreign_currency, -x.foreign_amount, kind="fx_out", reference=x.number)
        move_float(x.agent, local, x.local_amount, kind="fx_in", reference=x.number, check=False)


def guard_cancel_exchange(x: Exchange, actor, data) -> None:
    """RG11 an exchange is cancelled the same day only; floats are reversed."""
    require(x.created_at.date() == timezone.localdate(), "RG11", _("Only an operation of the day is cancelled."))
    local = _local(x.entity_id)
    if x.side == "buy":
        move_float(x.agent, x.foreign_currency, -x.foreign_amount, kind="fx_out", reference=f"ANN-{x.number}")
        move_float(x.agent, local, x.local_amount, kind="fx_in", reference=f"ANN-{x.number}", check=False)
    else:
        move_float(x.agent, local, -x.local_amount, kind="fx_out", reference=f"ANN-{x.number}")
        move_float(x.agent, x.foreign_currency, x.foreign_amount, kind="fx_in", reference=f"ANN-{x.number}",
                   check=False)


# ── SD07 Commissions and settlements ────────────────────────────────────────────────────────────
def commission_rows(agent: Agent, start: dt.date, end: dt.date) -> list[dict]:
    """RG21 the agent earns its share of half the fee net of the correspondent's share, for each transfer it
    sent or paid in the period, and its share of the margin of its exchange operations."""
    rows = []
    paid = Transfer.objects.filter(entity_id=agent.entity_id, status="paid", paid_at__date__range=(start, end))
    for t in paid.filter(send_agent=agent).select_related("corridor__correspondent"):
        rows.append(("send", t, None, _net_fee(t) / 2))
    for t in paid.filter(pay_agent=agent).select_related("corridor__correspondent"):
        rows.append(("pay", t, None, _net_fee(t) / 2))
    for x in Exchange.objects.filter(agent=agent, status="done", created_at__date__range=(start, end)):
        rows.append(("fx", None, x, x.margin))
    return [{"role": r, "transfer": t, "exchange": x, "base": b.quantize(UNIT, ROUND_HALF_UP),
             "amount": (b * agent.commission_share / 100).quantize(UNIT, ROUND_HALF_UP)} for r, t, x, b in rows]


def _net_fee(t: Transfer) -> Decimal:
    share = t.corridor.correspondent.fee_share if t.corridor.correspondent_id else ZERO
    return t.fee * (1 - share / 100)


def validate_statement(s: CommissionStatement) -> None:
    require(s.end >= s.start, "RG21", _("The period ends before it starts."), "end")
    overlap = CommissionStatement.objects.filter(agent=s.agent, start__lte=s.end, end__gte=s.start).exclude(pk=s.pk)
    require(not overlap.exists(), "RG21", _("A statement already covers part of this period."), "start")


@transaction.atomic
def compute_statement(s: CommissionStatement, actor, data=None) -> dict:
    ensure_perm(actor, f"{M}.manage_commissions", entity_id=s.entity_id)
    s = CommissionStatement.objects.select_for_update().get(pk=s.pk)
    require(s.status == "draft", "RG21", _("The statement is approved."))
    s.lines.all().delete()
    rows = commission_rows(s.agent, s.start, s.end)
    CommissionLine.objects.bulk_create([CommissionLine(entity_id=s.entity_id, statement=s, role=r["role"],
                                                       transfer=r["transfer"], exchange=r["exchange"],
                                                       base=r["base"], amount=r["amount"]) for r in rows])
    s.transfers = len([r for r in rows if r["transfer"]])
    s.exchanges = len([r for r in rows if r["exchange"]])
    s.total = sum((r["amount"] for r in rows), ZERO)
    s.save(update_fields=["transfers", "exchanges", "total"])
    return {"lines": len(rows), "total": s.total}


def guard_approve_statement(s: CommissionStatement, actor, data) -> None:
    require(s.lines.exists() or s.total == 0, "RG21", _("Compute the statement first."))
    require(s.created_by_id != actor.pk, "RG21", _("The person who prepared it cannot approve it."))


def agent_commissions(*, entity_id: int, start: dt.date, end: dt.date) -> list[dict]:
    """R01 commissions due per agent over a period (same rule as the statements)."""
    out = []
    for a in Agent.objects.filter(entity_id=entity_id):
        rows = commission_rows(a, start, end)
        if rows:
            out.append({"agent": a.code, "transfers": len([r for r in rows if r["transfer"]]),
                        "exchanges": len([r for r in rows if r["exchange"]]),
                        "commission": sum((r["amount"] for r in rows), ZERO)})
    return out


def validate_settlement(s: Settlement) -> None:
    require(s.end >= s.start, "RG22", _("The period ends before it starts."), "end")


@transaction.atomic
def compute_settlement(s: Settlement, actor, data=None) -> dict:
    """RG22 transfers of the correspondent's corridors paid in the period and not settled yet: principal paid out
    on its side plus its share of the fees."""
    ensure_perm(actor, f"{M}.manage_commissions", entity_id=s.entity_id)
    s = Settlement.objects.select_for_update().get(pk=s.pk)
    require(s.status == "draft", "RG22", _("The settlement is confirmed."))
    Transfer.objects.filter(settlement=s).update(settlement=None)
    qs = Transfer.objects.filter(entity_id=s.entity_id, corridor__correspondent=s.correspondent, status="paid",
                                 paid_at__date__range=(s.start, s.end), settlement__isnull=True)
    agg = qs.aggregate(n=Count("id"), p=Sum("amount"), f=Sum("fee"))
    qs.update(settlement=s)
    s.count, s.principal = agg["n"] or 0, agg["p"] or ZERO
    s.fee_due = ((agg["f"] or ZERO) * s.correspondent.fee_share / 100).quantize(UNIT, ROUND_HALF_UP)
    s.net = s.principal + s.fee_due
    s.save(update_fields=["count", "principal", "fee_due", "net"])
    return {"transfers": s.count, "net": s.net}


def guard_settle(s: Settlement, actor, data) -> None:
    ref = (data.get("reference") or "").strip()
    require(bool(ref), "RG22", _("Give the bank reference of the payment."), "reference")
    s.reference = ref[:60]


# ── SD08 Reports and nightly task ───────────────────────────────────────────────────────────────
def positions(*, entity_id: int) -> dict:
    """R02 float per agent and currency, with alerts; transfers outstanding (available, not paid)."""
    pending = Transfer.objects.filter(entity_id=entity_id, status="available").values(
        "corridor__receive_currency").annotate(s=Sum("payout_amount"))
    return {"floats": [{"agent": f.agent.code, "currency": f.currency, "balance": f.balance,
                        "low": bool(f.low_alert and f.balance < f.low_alert),
                        "high": bool(f.high_alert and f.balance > f.high_alert)}
                       for f in Float.objects.filter(entity_id=entity_id).select_related("agent")],
            "to_pay": {p["corridor__receive_currency"]: p["s"] for p in pending}}


def _range(data) -> tuple[dt.date, dt.date]:
    data = data or {}
    end = dt.date.fromisoformat(data["end_on"]) if data.get("end_on") else timezone.localdate()
    start = dt.date.fromisoformat(data["start_on"]) if data.get("start_on") else end.replace(day=1)
    return start, end


def volumes(*, entity_id: int, start: dt.date, end: dt.date) -> list[dict]:
    """R03 transfers sent per corridor: count, amount, fees, paid, cancelled or expired."""
    qs = Transfer.objects.filter(entity_id=entity_id, sent_at__date__range=(start, end))
    out = []
    for c in Corridor.objects.filter(entity_id=entity_id):
        mine = qs.filter(corridor=c)
        if mine.exists():
            out.append({"corridor": c.code, "count": mine.count(),
                        "amount": mine.aggregate(s=Sum("amount"))["s"] or ZERO,
                        "fees": mine.aggregate(s=Sum("fee"))["s"] or ZERO,
                        "paid": mine.filter(status="paid").count(),
                        "returned": mine.filter(status__in=["cancelled", "expired"]).count()})
    return out


def holds(*, entity_id: int) -> list[dict]:
    """R04 transfers on hold and blocked payouts, oldest first."""
    now = timezone.now()
    return [{"number": t.number, "sender": str(t.sender), "amount": t.amount, "status": t.status,
             "blocked": t.blocked, "alerts": len(t.aml_alerts or []),
             "hours": int((now - t.sent_at).total_seconds() // 3600) if t.sent_at else None}
            for t in Transfer.objects.filter(Q(status="on_hold") | Q(blocked=True, status="available"),
                                             entity_id=entity_id).order_by("sent_at")]


def fx_statement(*, entity_id: int, start: dt.date, end: dt.date) -> list[dict]:
    """R05 exchange operations of the period per currency and side (periodic statement to the central bank)."""
    qs = Exchange.objects.filter(entity_id=entity_id, status="done", created_at__date__range=(start, end))
    return list(qs.values("foreign_currency", "side").annotate(
        count=Count("id"), foreign=Sum("foreign_amount"), local=Sum("local_amount"), margin=Sum("margin")
    ).order_by("foreign_currency", "side"))


def unpaid(*, entity_id: int) -> list[dict]:
    """R06 transfers available not paid and expired not refunded."""
    qs = Transfer.objects.filter(entity_id=entity_id, status__in=["available", "expired"]).exclude(
        status="expired", refunded__gt=0)
    return [{"number": t.number, "status": t.status, "receiver": t.receiver_name, "amount": t.payout_amount,
             "expires_on": t.expires_on} for t in qs.order_by("expires_on")]


def agent_activity(*, entity_id: int, start: dt.date, end: dt.date) -> list[dict]:
    """R07 activity of each agent: transfers sent and paid, exchanges, wrong codes (agent oversight, GAFI R14)."""
    rows = []
    for a in Agent.objects.filter(entity_id=entity_id):
        rows.append({"agent": a.code, "status": a.status,
                     "sent": a.sent.filter(sent_at__date__range=(start, end)).count(),
                     "paid": a.paid.filter(paid_at__date__range=(start, end)).count(),
                     "exchanges": Exchange.objects.filter(agent=a, created_at__date__range=(start, end)).count(),
                     "wrong_codes": PayoutAttempt.objects.filter(agent=a, success=False,
                                                                 created_at__date__range=(start, end)).count()})
    return rows


def large_operations(*, entity_id: int, start: dt.date, end: dt.date) -> list[dict]:
    """R08 transfers and exchanges from the threshold P07 (local currency) in the period."""
    th = Decimal(str(_p("fx.declaration_threshold", entity_id)))
    rows = [{"kind": "transfer", "number": t.number, "customer": str(t.sender), "amount": t.amount,
             "date": t.sent_at.date()} for t in Transfer.objects.filter(
        entity_id=entity_id, amount__gte=th, sent_at__date__range=(start, end))]
    rows += [{"kind": "exchange", "number": x.number, "customer": str(x.customer), "amount": x.local_amount,
              "date": x.created_at.date()} for x in Exchange.objects.filter(
        entity_id=entity_id, local_amount__gte=th, created_at__date__range=(start, end), status="done")]
    return sorted(rows, key=lambda r: r["date"])


REPORTS = {
    "R01": lambda e, d: agent_commissions(entity_id=e, start=_range(d)[0], end=_range(d)[1]),
    "R02": lambda e, d: positions(entity_id=e),
    "R03": lambda e, d: volumes(entity_id=e, start=_range(d)[0], end=_range(d)[1]),
    "R04": lambda e, d: holds(entity_id=e),
    "R05": lambda e, d: fx_statement(entity_id=e, start=_range(d)[0], end=_range(d)[1]),
    "R06": lambda e, d: unpaid(entity_id=e),
    "R07": lambda e, d: agent_activity(entity_id=e, start=_range(d)[0], end=_range(d)[1]),
    "R08": lambda e, d: large_operations(entity_id=e, start=_range(d)[0], end=_range(d)[1]),
}


def run_report(code: str, *, entity_id: int, actor, data: dict | None = None):
    ensure_perm(actor, f"{M}.view_reports", entity_id=entity_id)
    require(code in REPORTS, "R", _("Unknown report."))
    return REPORTS[code](entity_id, data)


def daily(*, entity_id: int, on: dt.date | None = None) -> dict:
    """Nightly: expiry (RG19) and agents whose contract ended are suspended (RG24)."""
    on = on or timezone.localdate()
    ended = Agent.objects.filter(entity_id=entity_id, status="active", contract_end__lt=on)
    n = ended.update(status="suspended", is_active=False, status_reason=_("Contract ended"))
    return {"expired": expire_transfers(entity_id=entity_id, on=on), "agents_suspended": n}
