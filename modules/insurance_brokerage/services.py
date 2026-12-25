"""Rules of module 67 (RG01–RG22): see docs/02-fonctionnalites.md."""
from __future__ import annotations

import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Count, F, Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import add_months, assign_number, bill, collect, emit, payload, require

from .models import (Certificate, Claim, ClaimDocument, ClaimDocumentType, ClaimPayment, CommissionRate, Complaint,
                     CoverageType, Endorsement, InsuredItem, IntroducerCommission, Mandate, Offer, Policy,
                     PolicyCover, PremiumInstallment, PremiumPayment, Quote, Remittance)

M = "insurance_brokerage"
ZERO = Decimal("0")


def _p(key, e):
    return get_setting(M, key, entity=e)


def _r(x) -> Decimal:
    return Decimal(x).quantize(Decimal("1"), ROUND_HALF_UP)


def commission_rate(policy: Policy) -> Decimal:
    """RG01 commission from the brokerage agreement (insurer × branch); renewals may use another rate.
    No agreement → refused (a broker never places a risk without a signed agreement, P03)."""
    rate = CommissionRate.objects.filter(insurer=policy.insurer, branch=policy.branch).first()
    if rate is None:
        require(not _p("agreement.required", policy.entity_id), "RG01",
                _("No brokerage agreement with this insurer for this branch."), "insurer")
        return Decimal(str(_p("commission.default_rate", policy.entity_id)))
    if policy.previous_id and rate.renewal_rate is not None:
        return rate.renewal_rate
    return rate.rate


def price(p: Policy) -> None:
    """RG02 total premium = net premium + policy fees + tax (branch rate on net + fees); RG13 when the policy
    lists its covers, the net premium is their sum."""
    if p.pk and p.covers.exists():
        p.net_premium = p.covers.aggregate(s=Sum("premium"))["s"] or ZERO
    p.tax = _r((p.net_premium + p.fees) * p.branch.tax_rate / 100)
    p.total_premium = p.net_premium + p.fees + p.tax
    p.commission = _r(p.net_premium * commission_rate(p) / 100)


def active_mandate(entity_id: int, client, branch, on: dt.date) -> Mandate | None:
    for m in Mandate.objects.filter(entity_id=entity_id, client=client, status="active", signed_on__lte=on):
        if (m.expires_on is None or m.expires_on >= on) and (not m.branches.exists()
                                                              or m.branches.filter(pk=branch.pk).exists()):
            return m
    return None


def validate_policy(p: Policy) -> None:
    """RG02 dates; RG01 active insurer; RG12 the client has signed a brokerage mandate covering the branch (P11);
    RG14 between 1 and P12 instalments."""
    require(p.end > p.start, "RG02", _("The end must follow the start."), "end")
    require(p.insurer.entity_id == p.entity_id and p.insurer.is_active, "RG01", _("Inactive insurer."), "insurer")
    require(1 <= p.installments <= int(_p("premium.max_installments", p.entity_id)), "RG14",
            _("Between 1 and %(n)s instalments.") % {"n": _p("premium.max_installments", p.entity_id)},
            "installments")
    if p.status == "draft":
        if _p("mandate.required", p.entity_id):
            require(active_mandate(p.entity_id, p.client, p.branch, p.start) is not None, "RG12",
                    _("The client has no brokerage mandate for this branch."), "client")
        price(p)


def validate_mandate(m: Mandate) -> None:
    require(m.expires_on is None or m.expires_on > m.signed_on, "RG12", _("The mandate expires before it starts."),
            "expires_on")


def validate_cover(c: PolicyCover) -> None:
    """RG13 a cover of the policy's branch, added while the policy is a draft."""
    require(c.coverage.branch_id == c.policy.branch_id, "RG13", _("This cover belongs to another branch."),
            "coverage")
    require(c.policy.status == "draft", "RG13", _("Covers change by endorsement once the policy is issued."),
            "policy")
    require(c.premium >= 0 and c.limit >= 0, "RG13", _("Amounts cannot be negative."), "premium")


def guard_issue(p: Policy, actor, data) -> None:
    """F04 RG13 every compulsory cover of the branch is present (when covers are listed); RG14 the premium plan
    is drawn: equal instalments, the first due at the start, the others spread over the period."""
    covers = set(p.covers.values_list("coverage_id", flat=True))
    if covers:
        missing = CoverageType.objects.filter(branch=p.branch, compulsory=True, is_active=True).exclude(pk__in=covers)
        require(not missing.exists(), "RG13", _("Compulsory cover missing: %(c)s")
                % {"c": ", ".join(c.name for c in missing)})
        price(p)
        Policy.objects.filter(pk=p.pk).update(net_premium=p.net_premium, tax=p.tax, total_premium=p.total_premium,
                                              commission=p.commission)
    p.plan.all().delete()
    n = p.installments
    step = max(int(((p.end - p.start).days + 1) / n), 1)
    base = (p.total_premium / n).quantize(Decimal("1"), ROUND_HALF_UP)
    for i in range(n):
        amount = base if i < n - 1 else p.total_premium - base * (n - 1)
        PremiumInstallment.objects.create(entity_id=p.entity_id, policy=p, n=i + 1, amount=amount,
                                          due_on=p.start + dt.timedelta(days=step * i), created_by=actor)
    if p.introducer_id and p.introducer.share:
        IntroducerCommission.objects.get_or_create(
            entity_id=p.entity_id, introducer=p.introducer, policy=p, status="due",
            defaults={"base": p.commission, "amount": _r(p.commission * p.introducer.share / 100),
                      "created_by": actor})


def compare(q: Quote, actor=None, data=None) -> list[dict]:
    """F02 comparison of the insurers' offers: total premium, commission, deductible, ranked by total."""
    out = []
    for o in q.offers.select_related("insurer"):
        tmp = Policy(entity_id=q.entity_id, insurer=o.insurer, branch=q.branch, net_premium=o.net_premium,
                     fees=o.fees)
        price(tmp)
        out.append({"offer": o.pk, "insurer": o.insurer.code, "total": tmp.total_premium,
                    "commission": tmp.commission, "deductible": o.deductible, "terms": o.terms})
    return sorted(out, key=lambda r: r["total"])


@transaction.atomic
def accept_offer(q: Quote, actor, data) -> Policy:
    """F03 the client chooses an offer: the quote is accepted and a draft policy is created."""
    ensure_perm(actor, f"{M}.add_policy", entity_id=q.entity_id)
    require(q.status == "open", "RG03", _("The quote is closed."))
    o = Offer.objects.get(pk=data["offer_id"], quote=q)
    q.offers.update(chosen=False)
    o.chosen = True
    o.save(update_fields=["chosen"])
    from .workflows import quote_flow
    quote_flow.run(q, "accept", actor=actor)
    pol = Policy(entity_id=q.entity_id, client=q.client, insurer=o.insurer, branch=q.branch, quote=q,
                 risk=q.risk, sum_insured=q.sum_insured, start=q.start,
                 end=add_months(q.start, int(_p("policy.default_months", q.entity_id))) - dt.timedelta(days=1),
                 net_premium=o.net_premium, fees=o.fees, created_by=actor)
    validate_policy(pol)
    assign_number(pol, module=M, setting="numbering.policy_pattern", name="policy", on=pol.start)
    pol.save()
    return pol


def effect_issue(p: Policy, actor, data) -> None:
    """F04 issue: the premium is invoiced to the client through module 17."""
    inv = bill(entity_id=p.entity_id, customer=p.client, actor=actor, origin=f"{M}:{p.number}", lines=[
        {"label": _("Net premium %(b)s — %(n)s") % {"b": p.branch.name, "n": p.number}, "quantity": 1,
         "unit_price": p.net_premium, "tax_rate": 0},
        {"label": _("Policy fees"), "quantity": 1, "unit_price": p.fees, "tax_rate": 0},
        {"label": _("Insurance tax"), "quantity": 1, "unit_price": p.tax, "tax_rate": 0},
    ])
    Policy.objects.filter(pk=p.pk).update(invoice_number=inv.number)
    p.invoice_number = inv.number


def _invoice(number: str):
    from modules.sales.models import SalesDocument
    return SalesDocument.objects.get(number=number, kind="invoice")


@transaction.atomic
def collect_premium(p: Policy, actor, data) -> Policy:
    """F05 premium collection. RG04 (CIMA art. 13) the cover takes effect only once the premium is paid in
    full, unless the insurer grants credit (P04 days): the policy becomes active automatically when paid."""
    ensure_perm(actor, f"{M}.collect_policy", entity_id=p.entity_id)
    p = Policy.objects.select_for_update().get(pk=p.pk)
    require(p.status in ("issued", "active", "suspended"), "RG04", _("Issue the policy first."))
    amount = Decimal(str(data["amount"]))
    require(0 < amount <= p.total_premium - p.paid, "RG04", _("Amount above what is due."), "amount")
    collect(_invoice(p.invoice_number), amount=amount, actor=actor, method=data.get("method", "cash"),
            reference=data.get("reference", ""))
    PremiumPayment.objects.create(entity_id=p.entity_id, policy=p, date=timezone.localdate(), amount=amount,
                                  method=data.get("method", "cash"), reference=data.get("reference", ""),
                                  created_by=actor)
    left = amount                                                    # RG15 oldest instalment first
    for i in p.plan.order_by("n"):
        if left <= 0:
            break
        part = min(left, i.amount - i.paid)
        if part > 0:
            PremiumInstallment.objects.filter(pk=i.pk).update(paid=i.paid + part)
            left -= part
    p.paid += amount
    p.save(update_fields=["paid"])
    from .workflows import policy_flow
    if p.status in ("issued", "suspended") and _covered(p):
        p = policy_flow.run(p, "activate", actor=actor)
    return p


def _night(p: Policy, status: str, reason: str, actor) -> None:
    """Transition made by the nightly task (no user): same states and events as the workflow."""
    Policy.objects.filter(pk=p.pk).update(status=status, status_reason=reason)
    emit(f"insurance_brokerage.policy.{status}", payload(p, None, number=p.number))


def _covered(p: Policy, on: dt.date | None = None) -> bool:
    """RG04 / RG14 paid in full, or every instalment due so far paid (the first one at least)."""
    if p.paid >= p.total_premium:
        return True
    on = on or timezone.localdate()
    plan = list(p.plan.order_by("n"))
    if len(plan) < 2:
        return False
    due = [i for i in plan if i.due_on <= max(on, p.start)] or plan[:1]
    return all(i.paid >= i.amount for i in due)


def guard_activate(p: Policy, actor, data) -> None:
    grace = int(_p("premium.credit_days", p.entity_id))
    on = timezone.localdate()
    require(_covered(p) or (grace and on <= p.start + dt.timedelta(days=grace)), "RG04",
            _("No cover before the premium is paid (CIMA art. 13)."))


@transaction.atomic
def endorse(p: Policy, actor, data) -> Endorsement:
    """F06 endorsement: change of cover; the premium delta (prorated to the remaining period) is invoiced
    or credited. RG05 only a policy in force is endorsed."""
    ensure_perm(actor, f"{M}.change_policy", entity_id=p.entity_id)
    require(p.status == "active", "RG05", _("Only a policy in force is endorsed."))
    date = dt.date.fromisoformat(data["date"])
    require(p.start <= date <= p.end, "RG05", _("Date outside the policy period."), "date")
    annual = Decimal(str(data["annual_premium_delta"]))
    delta = _r(annual * (p.end - date).days / (p.end - p.start).days)
    e = Endorsement.objects.create(entity_id=p.entity_id, policy=p, date=date, description=data["description"],
                                   premium_delta=delta, created_by=actor)
    if delta > 0:
        tax = _r(delta * p.branch.tax_rate / 100)
        inv = bill(entity_id=p.entity_id, customer=p.client, actor=actor, origin=f"{M}:{p.number}:end{e.pk}",
                   lines=[{"label": data["description"], "quantity": 1, "unit_price": delta + tax, "tax_rate": 0}])
        e.invoice_number = inv.number
        e.save(update_fields=["invoice_number"])
    Policy.objects.filter(pk=p.pk).update(net_premium=p.net_premium + delta,
                                          commission=p.commission + _r(delta * commission_rate(p) / 100))
    return e


@transaction.atomic
def renew(p: Policy, actor, data=None) -> Policy:
    """F07 renewal: new policy for the next period at the same premium (or the one given), the old one
    becomes « renewed »."""
    ensure_perm(actor, f"{M}.add_policy", entity_id=p.entity_id)
    require(p.status in ("active", "expired"), "RG06", _("Only a policy in force or just expired is renewed."))
    data = data or {}
    months = round((p.end - p.start).days / 30.4)
    new = Policy(entity_id=p.entity_id, client=p.client, insurer=p.insurer, branch=p.branch, previous=p,
                 risk=p.risk, sum_insured=p.sum_insured, start=p.end + dt.timedelta(days=1),
                 end=add_months(p.end + dt.timedelta(days=1), months) - dt.timedelta(days=1),
                 net_premium=Decimal(str(data.get("net_premium", p.net_premium))), fees=p.fees,
                 tacit_renewal=p.tacit_renewal, insurer_number=p.insurer_number, created_by=actor)
    validate_policy(new)
    assign_number(new, module=M, setting="numbering.policy_pattern", name="policy", on=new.start)
    new.save()
    from .workflows import policy_flow
    if p.status == "active":
        policy_flow.run(p, "mark_renewed", actor=actor)
    return new


def due_renewals(*, entity_id: int, on: dt.date | None = None) -> list[dict]:
    """R01 policies expiring within P05 days (renewal notices)."""
    on = on or timezone.localdate()
    limit = on + dt.timedelta(days=int(_p("renewal.notice_days", entity_id)))
    return [{"policy": p.number, "client": str(p.client), "insurer": p.insurer.code, "end": p.end,
             "tacit": p.tacit_renewal}
            for p in Policy.objects.filter(entity_id=entity_id, status="active", end__lte=limit)
            .select_related("client", "insurer").order_by("end")]


def expire_policies(*, entity_id: int, on: dt.date, actor=None) -> int:
    """Nightly: expired policies close; policies unpaid after P04 days are suspended."""
    from .workflows import policy_flow
    n = 0
    for p in Policy.objects.filter(entity_id=entity_id, status="active", end__lt=on):
        _night(p, "expired", "", actor) if actor is None else policy_flow.run(p, "expire", actor=actor)
        n += 1
    grace = int(_p("premium.credit_days", entity_id))
    for p in Policy.objects.filter(entity_id=entity_id, status="active", start__lt=on - dt.timedelta(days=grace)):
        if not _covered(p, on - dt.timedelta(days=grace)):
            if actor is None:
                _night(p, "suspended", _("Premium unpaid"), actor)
            else:
                policy_flow.run(p, "suspend", actor=actor, data={"reason": _("Premium unpaid")})
            Certificate.objects.filter(policy=p, status="valid").update(status="cancelled",
                                                                        status_reason=_("Policy suspended"))
            n += 1
    return n


# ── Remittance to insurers ──────────────────────────────────────────────────────────────────────
def validate_remittance(r: Remittance) -> None:
    if r.pk:
        return
    assign_number(r, module=M, setting="numbering.remittance_pattern", name="remittance", on=r.period_end)


def effect_send(r: Remittance, actor, data) -> None:
    """F08 RG07 the slip lists the policies whose premium is fully collected and not yet remitted;
    the broker keeps its commission (net = gross − commission)."""
    done = Remittance.objects.filter(insurer=r.insurer).exclude(pk=r.pk).values_list("policies", flat=True)
    qs = Policy.objects.filter(insurer=r.insurer, paid__gte=1, start__lte=r.period_end,
                               status__in=["active", "expired", "renewed"]).exclude(pk__in=[x for x in done if x])
    pols = [p for p in qs if p.paid >= p.total_premium]
    require(pols, "RG07", _("No collected premium to remit."))
    r.policies.set(pols)
    r.gross = sum((p.total_premium for p in pols), ZERO)
    r.commission = sum((p.commission for p in pols), ZERO)
    r.net = r.gross - r.commission
    Remittance.objects.filter(pk=r.pk).update(gross=r.gross, commission=r.commission, net=r.net)


def premiums_held(*, entity_id: int, on: dt.date | None = None) -> list[dict]:
    """R02 premiums collected for insurers and not yet remitted, with the remittance deadline (RG08)."""
    on = on or timezone.localdate()
    sent = set(Remittance.objects.filter(entity_id=entity_id).values_list("policies", flat=True))
    out: dict = {}
    for p in Policy.objects.filter(entity_id=entity_id, paid__gt=0).select_related("insurer"):
        if p.pk in sent:
            continue
        r = out.setdefault(p.insurer.code, {"insurer": p.insurer.code, "gross": ZERO, "commission": ZERO,
                                             "oldest": p.start, "overdue": False})
        r["gross"] += p.paid
        r["commission"] += p.commission
        r["oldest"] = min(r["oldest"], p.start)
        r["overdue"] = r["overdue"] or (on - p.start).days > p.insurer.remittance_days
    return list(out.values())


# ── Claims ──────────────────────────────────────────────────────────────────────────────────────
def validate_claim(c: Claim) -> None:
    """RG09 a claim needs a policy in force at the date of loss; RG10 a declaration later than the branch
    deadline (P06 working days, CIMA art. 12: 5 days, 2 for theft) is flagged."""
    if c.pk:
        return
    p = c.policy
    require(p.start <= c.occurred_on <= p.end and p.status in ("active", "expired", "renewed"), "RG09",
            _("The policy did not cover this date."), "occurred_on")
    require(c.declared_on >= c.occurred_on, "RG09", _("Declared before it occurred."), "declared_on")
    c.late_declaration = (c.declared_on - c.occurred_on).days > int(_p("claim.declaration_days", c.entity_id))
    assign_number(c, module=M, setting="numbering.claim_pattern", name="claim", on=c.declared_on)


def guard_send_claim(c: Claim, actor, data) -> None:
    """F09 the file is sent to the insurer: the list of expected documents of the branch is drawn."""
    for t in ClaimDocumentType.objects.filter(entity_id=c.entity_id, is_active=True).filter(
            Q(branch__isnull=True) | Q(branch=c.policy.branch_id)):
        ClaimDocument.objects.get_or_create(entity_id=c.entity_id, claim=c, type=t, defaults={"created_by": actor})


def receive_document(c: Claim, actor, data) -> ClaimDocument:
    ensure_perm(actor, f"{M}.change_claim", entity_id=c.entity_id)
    d = ClaimDocument.objects.get(claim=c, type_id=data["type_id"])
    d.received_on = dt.date.fromisoformat(data["date"]) if data.get("date") else timezone.localdate()
    d.reference = (data.get("reference") or "")[:100]
    d.save(update_fields=["received_on", "reference"])
    return d


def guard_settle(c: Claim, actor, data) -> None:
    """RG11 the settlement cannot exceed the sum insured; RG19 every required document is received."""
    missing = c.documents.filter(type__required=True, received_on__isnull=True)
    require(not missing.exists(), "RG19", _("Documents missing: %(d)s")
            % {"d": ", ".join(d.type.name for d in missing.select_related("type"))})
    amount = Decimal(str(data["amount"]))
    require(0 < amount <= c.policy.sum_insured, "RG11", _("Settlement above the sum insured."), "amount")
    c.settled_amount = amount


def loss_ratio(*, entity_id: int, year: int) -> list[dict]:
    """R03 loss ratio per insurer and branch: claims settled / premiums of the year."""
    out = []
    pols = Policy.objects.filter(entity_id=entity_id, start__year=year)
    for key in pols.values("insurer__code", "branch__code").distinct():
        sub = pols.filter(insurer__code=key["insurer__code"], branch__code=key["branch__code"])
        prem = sub.aggregate(s=Sum("net_premium"))["s"] or ZERO
        claims = Claim.objects.filter(policy__in=sub).aggregate(s=Sum("settled_amount"))["s"] or ZERO
        out.append({"insurer": key["insurer__code"], "branch": key["branch__code"], "premiums": prem,
                    "claims": claims, "ratio": (claims / prem * 100).quantize(Decimal("0.1")) if prem else None})
    return out


# ── v0.2: payments of claims, certificates, cancellation, introducers, complaints ───────────────────
@transaction.atomic
def claim_payment(c: Claim, actor, data) -> ClaimPayment:
    """F10 RG20 the indemnity received from the insurer (up to the settlement) is paid to the client (up to what
    was received); the broker never advances funds."""
    ensure_perm(actor, f"{M}.change_claim", entity_id=c.entity_id)
    c = Claim.objects.select_for_update().get(pk=c.pk)
    require(c.status == "settled", "RG20", _("The claim is not settled by the insurer."))
    direction, amount = data["direction"], Decimal(str(data["amount"]))
    if direction == "in":
        require(0 < amount <= c.settled_amount - c.received, "RG20", _("Above the settlement."), "amount")
        c.received += amount
    else:
        require(0 < amount <= c.received - c.paid_to_client, "RG20", _("Above what was received."), "amount")
        c.paid_to_client += amount
    c.save(update_fields=["received", "paid_to_client"])
    return ClaimPayment.objects.create(entity_id=c.entity_id, claim=c, direction=direction, amount=amount,
                                       date=dt.date.fromisoformat(data["date"]) if data.get("date")
                                       else timezone.localdate(), reference=data.get("reference", ""),
                                       created_by=actor)


def guard_close_claim(c: Claim, actor, data) -> None:
    """RG20 a settled claim closes once the indemnity is received and paid to the client."""
    if c.status == "settled":
        require(c.received >= c.settled_amount and c.paid_to_client >= c.received, "RG20",
                _("The indemnity is not fully received and paid to the client."))


def issue_certificate(p: Policy, actor, data) -> Certificate:
    """F11 RG16 a certificate is issued for a policy in force, for an insured item, valid until the end of the
    period paid; one valid certificate per item."""
    ensure_perm(actor, f"{M}.issue_policy", entity_id=p.entity_id)
    require(p.status == "active", "RG16", _("The policy is not in force."))
    item = InsuredItem.objects.get(pk=data["item_id"], policy=p) if data.get("item_id") else None
    require(item is None or item.removed_on is None, "RG16", _("This item is no longer insured."), "item_id")
    require(not Certificate.objects.filter(policy=p, item=item, status="valid").exists(), "RG16",
            _("A valid certificate already exists: cancel it first."))
    until = p.end
    unpaid = p.plan.filter(paid__lt=F("amount")).order_by("n").first()
    if unpaid:
        until = unpaid.due_on - dt.timedelta(days=1)
    require(until >= timezone.localdate(), "RG16", _("The period paid is over."))
    number = (data.get("number") or "").strip()
    require(bool(number), "RG16", _("Give the certificate number."), "number")
    return Certificate.objects.create(entity_id=p.entity_id, policy=p, item=item, number=number,
                                      issued_on=timezone.localdate(), valid_until=until, created_by=actor)


def validate_item(i: InsuredItem) -> None:
    require(i.policy.status in ("draft", "issued", "active"), "RG13", _("The policy is closed."), "policy")
    require(i.removed_on is None or i.added_on is None or i.removed_on >= i.added_on, "RG13",
            _("Removed before being added."), "removed_on")
    if i.removed_on:
        Certificate.objects.filter(item_id=i.pk, status="valid").update(status="cancelled",
                                                                        status_reason=_("Item removed"))


def effect_cancel(p: Policy, actor, data) -> None:
    """RG17 cancellation: the net premium of the unexpired period is refunded to the client (within what was
    paid), unless a claim was settled and P13; the commission is reversed in proportion; certificates and the
    introducer's commission not paid are cancelled."""
    on = timezone.localdate()
    p.cancelled_on = on
    if p.paid:                                                         # the workflow only cancels active or suspended policies
        claimed = Claim.objects.filter(policy=p, status__in=["settled", "closed"], settled_amount__gt=0).exists()
        if not (claimed and _p("cancel.no_refund_after_claim", p.entity_id)):
            ratio = Decimal(max((p.end - on).days, 0)) / Decimal((p.end - p.start).days or 1)
            p.refund = min(_r(p.net_premium * ratio), p.paid)
            p.commission = p.commission - _r(p.commission * ratio)
    Certificate.objects.filter(policy=p, status="valid").update(status="cancelled",
                                                                status_reason=_("Policy cancelled"))
    IntroducerCommission.objects.filter(policy=p, status="due").update(status="cancelled",
                                                                       status_reason=_("Policy cancelled"))


def pay_introducer(ic: IntroducerCommission, actor, data=None) -> IntroducerCommission:
    """RG18 an introducer's commission is paid once the premium is fully collected."""
    ensure_perm(actor, f"{M}.send_remittance", entity_id=ic.entity_id)
    require(ic.status == "due", "RG18", _("Not due."))
    pol = Policy.objects.get(pk=ic.policy_id)
    require(pol.paid >= pol.total_premium, "RG18", _("The premium is not fully collected."))
    IntroducerCommission.objects.filter(pk=ic.pk).update(status="paid", paid_on=timezone.localdate())
    return IntroducerCommission.objects.get(pk=ic.pk)


def guard_acknowledge(c: Complaint, actor, data) -> None:
    c.acknowledged_on = timezone.localdate()


def guard_answer(c: Complaint, actor, data) -> None:
    """RG21 a complaint is answered in writing."""
    answer = (data.get("answer") or c.answer or "").strip()
    require(bool(answer), "RG21", _("Write the answer."), "answer")
    c.answer, c.answered_on = answer, timezone.localdate()
    c.acknowledged_on = c.acknowledged_on or c.answered_on


def complaints(*, entity_id: int, on: dt.date | None = None) -> list[dict]:
    """R07 open complaints with their deadlines (acknowledgement P15 days, answer P16 days)."""
    on = on or timezone.localdate()
    ack, ans = int(_p("complaint.ack_days", entity_id)), int(_p("complaint.answer_days", entity_id))
    return [{"client": str(c.client), "subject": c.subject, "received_on": c.received_on, "status": c.status,
             "ack_late": c.acknowledged_on is None and (on - c.received_on).days > ack,
             "answer_late": c.answered_on is None and (on - c.received_on).days > ans}
            for c in Complaint.objects.filter(entity_id=entity_id).exclude(status="closed").order_by("received_on")]


def unpaid_installments(*, entity_id: int, on: dt.date | None = None) -> list[dict]:
    """R04 instalments due and not paid."""
    on = on or timezone.localdate()
    return [{"policy": i.policy.number, "client": str(i.policy.client), "n": i.n, "due_on": i.due_on,
             "rest": i.amount - i.paid, "days": (on - i.due_on).days}
            for i in PremiumInstallment.objects.filter(entity_id=entity_id, due_on__lte=on, paid__lt=F("amount"),
                                                       policy__status__in=["issued", "active", "suspended"])
            .select_related("policy__client").order_by("due_on")]


def introducer_statement(*, entity_id: int, on: dt.date | None = None) -> list[dict]:
    """R05 commissions of the introducers: due (payable or waiting for the premium) and paid."""
    out: dict = {}
    for ic in IntroducerCommission.objects.filter(entity_id=entity_id).exclude(status="cancelled").select_related(
            "introducer", "policy"):
        r = out.setdefault(ic.introducer.code, {"introducer": ic.introducer.code, "payable": ZERO, "waiting": ZERO,
                                                "paid": ZERO})
        if ic.status == "paid":
            r["paid"] += ic.amount
        elif ic.policy.paid >= ic.policy.total_premium:
            r["payable"] += ic.amount
        else:
            r["waiting"] += ic.amount
    return list(out.values())


def indemnities_held(*, entity_id: int, on: dt.date | None = None) -> list[dict]:
    """R06 indemnities received from insurers and not yet paid to clients; late after P14 days."""
    on = on or timezone.localdate()
    days = int(_p("claim.payout_days", entity_id))
    rows = []
    for c in Claim.objects.filter(entity_id=entity_id, received__gt=F("paid_to_client")):
        last = c.payments.filter(direction="in").order_by("-date").first()
        rows.append({"claim": c.number, "client": str(c.policy.client), "held": c.received - c.paid_to_client,
                     "since": last.date if last else None, "late": bool(last and (on - last.date).days > days)})
    return rows


def production(*, entity_id: int, year: int | None = None) -> list[dict]:
    """R08 production per insurer and branch: policies, net premiums, commissions of the year."""
    year = year or timezone.localdate().year
    qs = Policy.objects.filter(entity_id=entity_id, start__year=year).exclude(status__in=["draft", "cancelled"])
    return list(qs.values("insurer__code", "branch__code").annotate(
        policies=Count("id"), premiums=Sum("net_premium"), commissions=Sum("commission")).order_by("insurer__code"))


REPORTS = {
    "R01": lambda e, d: due_renewals(entity_id=e), "R02": lambda e, d: premiums_held(entity_id=e),
    "R03": lambda e, d: loss_ratio(entity_id=e, year=int(d.get("year") or timezone.localdate().year)),
    "R04": lambda e, d: unpaid_installments(entity_id=e), "R05": lambda e, d: introducer_statement(entity_id=e),
    "R06": lambda e, d: indemnities_held(entity_id=e), "R07": lambda e, d: complaints(entity_id=e),
    "R08": lambda e, d: production(entity_id=e, year=int(d["year"]) if d.get("year") else None),
}


def run_report(code: str, *, entity_id: int, actor, data: dict | None = None):
    ensure_perm(actor, f"{M}.view_reports", entity_id=entity_id)
    require(code in REPORTS, "R", _("Unknown report."))
    return REPORTS[code](entity_id, data or {})


def report_action(p, actor, data) -> object:
    return run_report(str((data or {}).get("code", "R01")).upper(), entity_id=p.entity_id, actor=actor, data=data)


def daily(*, entity_id: int, on: dt.date | None = None) -> dict:
    """Nightly: expiry and suspension (RG04, RG14), expired mandates revoked, certificates past their date."""
    on = on or timezone.localdate()
    Certificate.objects.filter(entity_id=entity_id, status="valid", valid_until__lt=on).update(
        status="cancelled", status_reason=_("Expired"))
    Mandate.objects.filter(entity_id=entity_id, status="active", expires_on__lt=on).update(
        status="revoked", status_reason=_("Expired"))
    return {"policies": expire_policies(entity_id=entity_id, on=on), "renewals": len(due_renewals(entity_id=entity_id,
                                                                                                    on=on))}
