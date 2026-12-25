"""Rules of module 99 (RG01–RG22): see docs/02-fonctionnalites.md."""
from __future__ import annotations

import datetime as dt
import random
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import add_months, emit, payload, require

from .models import (AidRequest, Attendance, Bid, ClosureLine, Contribution, Debt, FundMovement, HandTransfer, Loan,
                     LoanRepayment, Officer, Payout, Penalty, PenaltyType, RankSwap, Session, Tontine, TontineMember)

M = "tontines"
ZERO = Decimal("0")
UNIT = Decimal("1")


def _p(key, e):
    return get_setting(M, key, entity=e)


def _d(v, default=None) -> dt.date:
    if isinstance(v, dt.date):
        return v
    return dt.date.fromisoformat(v) if v else (default or timezone.localdate())


def _active(t: Tontine):
    return t.members.filter(status="active")


def total_hands(t: Tontine) -> int:
    return sum(_active(t).values_list("hands", flat=True))


def _next_date(t: Tontine, d: dt.date) -> dt.date:
    if t.frequency == "monthly":
        return add_months(d, 1)
    return d + dt.timedelta(days=7 if t.frequency == "weekly" else 14)


def _fund(t, kind, amount, *, member=None, session=None, label="", date=None, actor=None) -> FundMovement:
    return FundMovement.objects.create(entity_id=t.entity_id, tontine=t, date=date or timezone.localdate(), kind=kind,
                                       amount=amount, member=member, session=session, label=label[:200],
                                       created_by=actor)


def fund_balance(t: Tontine) -> Decimal:
    return t.fund.aggregate(x=Sum("amount"))["x"] or ZERO


# ── SD02 Constitution ───────────────────────────────────────────────────────────────────────────
def validate_tontine(t: Tontine) -> None:
    require(t.share_amount > 0, "RG01", _("The contribution per hand must be positive."), "share_amount")
    require(t.max_hands_per_member >= 1, "RG01", _("At least one hand per member."), "max_hands_per_member")
    if t.pk and t.status != "draft":
        old = Tontine.objects.get(pk=t.pk)
        for f in ("share_amount", "frequency", "allocation", "start_date"):
            require(getattr(old, f) == getattr(t, f), "RG01",
                    _("The terms of a running tontine are not changed: close the cycle and start a new one."), f)


def validate_member(m: TontineMember) -> None:
    """RG01 hands within the maximum; members join while the tontine is being formed (or by a hand transfer)."""
    require(1 <= m.hands <= m.tontine.max_hands_per_member, "RG01",
            _("Between 1 and %(n)s hands.") % {"n": m.tontine.max_hands_per_member}, "hands")
    require(m.guarantor_id != m.contact_id or m.guarantor_id is None, "RG07",
            _("A member cannot be its own guarantor."), "guarantor")
    if not m.pk:
        require(m.tontine.status == "draft", "RG01",
                _("Members join while the tontine is being formed; afterwards, through a hand transfer."), "tontine")
        m.joined_on = m.joined_on or timezone.localdate()
    else:
        old = TontineMember.objects.get(pk=m.pk)
        require(m.tontine.status == "draft" or old.hands == m.hands, "RG01",
                _("The number of hands is fixed once the tontine runs."), "hands")


def pay_entry_fee(m: TontineMember, actor, data=None) -> TontineMember:
    """F01b the entry fee goes to the cash box."""
    ensure_perm(actor, f"{M}.collect_session", entity_id=m.entity_id)
    require(not m.entry_fee_paid, "RG01", _("Entry fee already paid."))
    t = Tontine.objects.get(pk=m.tontine_id)
    if t.entry_fee:
        _fund(t, "entry", t.entry_fee, member=m, label=_("Entry fee"), actor=actor)
    TontineMember.objects.filter(pk=m.pk).update(entry_fee_paid=True)
    m.entry_fee_paid = True
    return m


def validate_officer(o: Officer) -> None:
    """RG21 one holder per role at a time; the officer is an active member of the tontine."""
    require(o.member.tontine_id == o.tontine_id and o.member.status == "active", "RG21",
            _("The officer must be an active member of this tontine."), "member")
    clash = Officer.objects.filter(tontine=o.tontine, role=o.role, until__isnull=True).exclude(pk=o.pk)
    require(o.until is not None or not clash.exists(), "RG21", _("This role already has a holder: end it first."),
            "role")


def officer(t: Tontine, role: str):
    o = t.officers.filter(role=role, until__isnull=True).select_related("member").first()
    return o.member if o else None


def guard_start(t: Tontine, actor, data) -> None:
    """F01 RG01 at least P01 members, entry fees paid, a president and a treasurer (P06); in fixed order every
    member has a distinct rank; one session is planned per hand (a member with 2 hands is served twice)."""
    members = list(_active(t))
    e = t.entity_id
    require(len(members) >= int(_p("members.min", e)), "RG01", _("At least %(n)s members.") % {"n": _p("members.min", e)})
    if t.entry_fee:
        late = [str(m) for m in members if not m.entry_fee_paid]
        require(not late, "RG01", _("Entry fee not paid: %(m)s") % {"m": ", ".join(late)})
    if _p("officers.required", e):
        require(officer(t, "president") and officer(t, "treasurer"), "RG21",
                _("Elect a president and a treasurer first."))
    if t.allocation == "order":
        orders = [m.order for m in members]
        require(None not in orders and len(set(orders)) == len(orders), "RG01",
                _("Each member needs a distinct payout order."))
    d = t.start_date
    for n in range(1, total_hands(t) + 1):
        Session.objects.get_or_create(entity_id=e, tontine=t, n=n, defaults={"date": d, "venue": t.venue})
        d = _next_date(t, d)


def guard_close_tontine(t: Tontine, actor, data) -> None:
    """RG20 a cycle closes once every session is closed, every payout paid and no loan is outstanding."""
    require(not t.sessions.exclude(status="closed").exists(), "RG20", _("Some sessions are not closed."))
    require(not Payout.objects.filter(session__tontine=t, status="due").exists(), "RG20", _("Some pots are not paid."))
    require(not t.loans.filter(status__in=["approved", "disbursed"]).exists(), "RG20",
            _("Some loans are outstanding."))


# ── SD03 Sessions ───────────────────────────────────────────────────────────────────────────────
def due_per_member(m: TontineMember) -> Decimal:
    return m.tontine.share_amount * m.hands


def _ptype(t: Tontine, auto: str):
    return PenaltyType.objects.filter(entity_id=t.entity_id, automatic=auto, is_active=True).first()


def _fine(t: Tontine, m: TontineMember, amount: Decimal, *, session=None, auto="", reason="", actor=None,
          paid=False) -> Penalty | None:
    if not amount:
        return None
    p = Penalty.objects.create(entity_id=t.entity_id, tontine=t, session=session, member=m, amount=amount,
                               type=_ptype(t, auto) if auto else None, reason=reason[:200], paid=paid,
                               created_by=actor)
    if paid:
        _fund(t, "penalty", amount, member=m, session=session, label=reason, actor=actor)
    return p


@transaction.atomic
def contribute(session: Session, actor, data) -> Contribution:
    """F02 RG02 one contribution per member and session, the full amount; RG03 paid after the session date
    → late fine (paid with it); the solidarity share goes to the cash box."""
    ensure_perm(actor, f"{M}.collect_session", entity_id=session.entity_id)
    s = Session.objects.select_for_update().get(pk=session.pk)
    require(s.status in ("planned", "open"), "RG02", _("The session is closed: the missing contribution is a debt."))
    m = TontineMember.objects.get(pk=data["member_id"], tontine=s.tontine)
    require(m.status == "active", "RG02", _("This member is no longer active."))
    paid_on = _d(data.get("date"))
    due = due_per_member(m)
    amount = Decimal(str(data.get("amount", due)))
    require(amount == due, "RG02", _("The contribution is %(d)s.") % {"d": due}, "amount")
    require(not s.contributions.filter(member=m).exists(), "RG02", _("Already contributed to this session."))
    t = s.tontine
    late = paid_on > s.date
    c = Contribution.objects.create(entity_id=s.entity_id, session=s, member=m, amount=amount, late=late,
                                    penalty=t.late_penalty if late else ZERO, paid_on=paid_on,
                                    method=data.get("method", "cash"), reference=data.get("reference", ""),
                                    created_by=actor)
    if t.solidarity_amount:
        _fund(t, "solidarity", t.solidarity_amount * m.hands, member=m, session=s, date=paid_on, actor=actor)
    if late:
        _fine(t, m, t.late_penalty, session=s, auto="late", paid=True, actor=actor,
              reason=_("Late, session %(n)s") % {"n": s.n})
    return c


def record_attendance(session: Session, actor, data) -> Attendance:
    """F02b presence of a member (present, represented with the name of the proxy, excused, absent)."""
    ensure_perm(actor, f"{M}.collect_session", entity_id=session.entity_id)
    require(session.status != "closed", "RG22", _("The session is closed."))
    presence = data.get("presence", "present")
    require(presence != "represented" or bool(data.get("proxy")), "RG22", _("Name the proxy."), "proxy")
    a, _c = Attendance.objects.update_or_create(entity_id=session.entity_id, session=session,
                                                member_id=data["member_id"],
                                                defaults={"presence": presence, "proxy": data.get("proxy", "")})
    return a


def validate_penalty(p: Penalty) -> None:
    """RG15 a manual fine: its type's amount by default."""
    if p.pk:
        return
    if p.type_id and not p.amount:
        p.amount = p.type.amount
    require(p.amount > 0, "RG15", _("The fine must be positive."), "amount")
    require(p.member.tontine_id == p.tontine_id, "RG15", _("The member is not in this tontine."), "member")


def pay_penalty(p: Penalty, actor, data=None) -> Penalty:
    ensure_perm(actor, f"{M}.collect_session", entity_id=p.entity_id)
    require(not p.paid and not p.waived, "RG15", _("Already paid or waived."))
    _fund(p.tontine, "penalty", p.amount, member=p.member, session=p.session, label=p.reason, actor=actor)
    Penalty.objects.filter(pk=p.pk).update(paid=True)
    p.paid = True
    return p


def waive_penalty(p: Penalty, actor, data=None) -> Penalty:
    """RG15 only the president (perm close_session) waives a fine, with a reason; never his own."""
    ensure_perm(actor, f"{M}.close_session", entity_id=p.entity_id)
    require(not p.paid, "RG15", _("A paid fine is not waived."))
    require(p.created_by_id != actor.pk or p.session_id is not None, "RG15",
            _("The person who recorded the fine cannot waive it."))
    require(bool((data or {}).get("reason")), "RG15", _("Give the reason."), "reason")
    Penalty.objects.filter(pk=p.pk).update(waived=True, reason=f"{p.reason} — {_('waived')}: {data['reason']}"[:200])
    p.waived = True
    return p


def _eligible(t: Tontine) -> list[TontineMember]:
    """RG06 a member is eligible while it has received fewer pots than its hands; with P08, a member with open
    debts waits until they are settled."""
    out = [m for m in _active(t) if m.hands_received < m.hands]
    if _p("payout.block_debtors", t.entity_id):
        debtors = set(Debt.objects.filter(tontine=t, status="open").values_list("member_id", flat=True))
        clean = [m for m in out if m.pk not in debtors]
        return clean or out
    return out


def bid(session: Session, actor, data) -> Bid:
    """F03 auction: an eligible member offers a discount; RG04 at least P02 % of the pot is kept by the
    beneficiary; a new bid must beat the best one."""
    ensure_perm(actor, f"{M}.collect_session", entity_id=session.entity_id)
    require(session.status != "closed", "RG04", _("The session is closed."))
    m = TontineMember.objects.get(pk=data["member_id"], tontine=session.tontine)
    require(m in _eligible(session.tontine), "RG04", _("This member cannot receive the pot."))
    amount = Decimal(str(data["amount"]))
    pot = session.tontine.share_amount * total_hands(session.tontine)
    require(0 < amount <= pot * (100 - Decimal(str(_p("auction.min_kept_rate", session.entity_id)))) / 100,
            "RG04", _("Bid too high."), "amount")
    best = session.bids.order_by("-amount").first()
    require(best is None or amount > best.amount, "RG04", _("Bid at least %(b)s.") % {"b": best.amount if best else 0},
            "amount")
    return Bid.objects.create(entity_id=session.entity_id, session=session, member=m, amount=amount, created_by=actor)


def _debt(t, m, kind, amount, *, session=None, actor=None, reason=""):
    return Debt.objects.create(entity_id=t.entity_id, tontine=t, member=m, session=session, kind=kind,
                               amount=amount, created_by=actor, status_reason=reason[:200])


def guard_close(s: Session, actor, data) -> None:
    """F04 closing a session: RG22 quorum of P07 % present or represented (when attendance is taken);
    RG05 missing contributions refuse the closing, or with P03 become debts with the absence fine;
    RG06 beneficiary by order / draw / best bid; RG07 the beneficiary gives a guarantor if required, unless it is
    the last hand; RG11 a payout is prepared: pot = contributions − bid − house fee, debts deducted (P09)."""
    t = s.tontine
    e = s.entity_id
    actives = list(_active(t))
    if s.attendance.exists():
        present = s.attendance.filter(presence__in=["present", "represented"]).count()
        s.present = present
        require(present * 100 >= len(actives) * Decimal(str(_p("session.quorum", e))), "RG22",
                _("Quorum not reached (%(p)s of %(n)s).") % {"p": present, "n": len(actives)})
    paid = set(s.contributions.values_list("member_id", flat=True))
    missing = [m for m in actives if m.pk not in paid]
    require(not missing or _p("session.close_with_missing", e), "RG05",
            _("Missing contributions: %(m)s") % {"m": ", ".join(str(m) for m in missing)})
    for m in missing:
        _debt(t, m, "contribution", due_per_member(m), session=s, actor=actor, reason=_("Session %(n)s") % {"n": s.n})
        excused = s.attendance.filter(member=m, presence="excused").exists()
        if t.absence_penalty and not excused:
            p = _fine(t, m, t.absence_penalty, session=s, auto="absence", actor=actor, reason=_("Absent"))
            _debt(t, m, "penalty", p.amount, session=s, actor=actor, reason=_("Absent"))
    eligible = _eligible(t)
    require(eligible, "RG06", _("Everyone has already been paid."))
    if t.allocation == "order":
        ben = sorted(eligible, key=lambda m: (m.hands_received, m.order or 0))[0]
    elif t.allocation == "draw":
        ben = random.SystemRandom().choice(eligible)
    else:
        best = s.bids.filter(member__in=eligible).order_by("-amount", "created_at").first()
        ben = best.member if best else sorted(eligible, key=lambda m: m.order or 0)[0]
        s.winning_bid = best.amount if best else ZERO
    last = sum(m.hands - m.hands_received for m in eligible) == 1
    if t.guarantee_required and not last:
        require(ben.guarantor_id, "RG07", _("%(m)s must name a guarantor before receiving the pot.") % {"m": ben})
    s.collected = s.contributions.aggregate(x=Sum("amount"))["x"] or ZERO
    s.penalties = s.fines.aggregate(x=Sum("amount"))["x"] or ZERO
    s.pot = s.collected - s.winning_bid - t.host_fee
    s.beneficiary = ben
    TontineMember.objects.filter(pk=ben.pk).update(hands_received=ben.hands_received + 1)
    if s.winning_bid:
        _fund(t, "auction", s.winning_bid, member=ben, session=s, date=s.date, actor=actor)
    if t.host_fee:
        _fund(t, "fee", t.host_fee, session=s, date=s.date, actor=actor)
    deductions = ZERO
    if _p("payout.deduct_debts", e):
        deductions = min(sum((d.rest for d in Debt.objects.filter(tontine=t, member=ben, status="open")), ZERO),
                         max(s.pot, ZERO))
    Payout.objects.create(entity_id=e, session=s, member=ben, gross=s.collected, bid=s.winning_bid, fee=t.host_fee,
                          deductions=deductions, net=s.pot - deductions, created_by=actor)


def effect_close(s: Session, actor, data) -> None:
    emit("tontines.session.beneficiary", payload(s, actor, member=str(s.beneficiary), pot=str(s.pot)))


def guard_pay_payout(p: Payout, actor, data) -> None:
    """RG11 the pot is paid with its method and reference (a mobile or bank payment needs the reference);
    the deducted debts are settled, oldest first."""
    require(data.get("method", p.method) == "cash" or bool(data.get("reference")), "RG11",
            _("Give the payment reference."), "reference")
    p.method = data.get("method", p.method)
    p.reference = (data.get("reference") or "")[:60]
    p.paid_on, p.paid_by = timezone.localdate(), actor
    if p.deductions:
        _settle_debts(p.member, p.deductions, actor=actor, label=_("Deducted from the pot of session %(n)s")
                      % {"n": p.session.n})


# ── Debts (RG19) ────────────────────────────────────────────────────────────────────────────────
def _settle_debts(m: TontineMember, amount: Decimal, *, actor, label: str, by_guarantor: bool = False) -> Decimal:
    """Settle open debts oldest first; a missed contribution is paid into the pot of the session concerned (it
    is booked in the cash box, which owes it to that beneficiary), a fine goes to the cash box."""
    left = amount
    for d in Debt.objects.select_for_update().filter(member=m, status__in=["open", "guarantor"]).order_by("created_at"):
        if left <= 0:
            break
        part = min(left, d.rest)
        d.settled += part
        if d.settled >= d.amount:
            d.status = "settled"
        d.save(update_fields=["settled", "status"])
        if d.kind == "penalty":
            Penalty.objects.filter(member=m, session=d.session, paid=False, waived=False).update(paid=True)
        _fund(m.tontine, "debt", part, member=m, session=d.session, actor=actor,
              label=f"{label}{' — ' + _('guarantor') if by_guarantor else ''}")
        left -= part
    return amount - left


def settle_debts(m: TontineMember, actor, data) -> dict:
    """F07 a member (or its guarantor) pays what it owes."""
    ensure_perm(actor, f"{M}.collect_session", entity_id=m.entity_id)
    amount = Decimal(str(data["amount"]))
    owed = debt_of(m)
    require(0 < amount <= owed, "RG19", _("Amount above what is owed (%(o)s).") % {"o": owed}, "amount")
    done = _settle_debts(m, amount, actor=actor, label=_("Debt settled"), by_guarantor=bool(data.get("by_guarantor")))
    return {"settled": done, "rest": debt_of(m)}


def debt_of(m: TontineMember) -> Decimal:
    return sum((d.rest for d in Debt.objects.filter(member=m, status__in=["open", "guarantor"])), ZERO)


def write_off_debt(d: Debt, actor, data) -> Debt:
    ensure_perm(actor, f"{M}.close_session", entity_id=d.entity_id)
    require(d.status in ("open", "guarantor"), "RG19", _("This debt is closed."))
    require(bool(data.get("reason")), "RG19", _("Give the reason."), "reason")
    Debt.objects.filter(pk=d.pk).update(status="written_off", status_reason=data["reason"][:200])
    return Debt.objects.get(pk=d.pk)


# ── Members leaving (RG14) ──────────────────────────────────────────────────────────────────────
def _remaining_contributions(m: TontineMember) -> Decimal:
    open_sessions = m.tontine.sessions.exclude(status="closed").count()
    return due_per_member(m) * open_sessions


def guard_exclude(m: TontineMember, actor, data) -> None:
    """RG14 a member leaves or is excluded: if it has already been served, the contributions still to come are a
    debt carried by its guarantor; if not, its contributions are refunded at the closing (ClosureLine)."""
    if m.hands_received:
        rest = _remaining_contributions(m)
        if rest:
            d = _debt(m.tontine, m, "contribution", rest, actor=actor, reason=_("Remaining contributions after leaving"))
            if m.guarantor_id:
                Debt.objects.filter(pk=d.pk).update(status="guarantor")
    m.is_active = False


# ── SD04 Hand transfers and rank swaps ──────────────────────────────────────────────────────────
def validate_hand_transfer(h: HandTransfer) -> None:
    """RG12 only a hand not yet served is handed over; the member has no open debt."""
    require(h.member.tontine_id == h.tontine_id and h.member.status == "active", "RG12",
            _("The member is not active in this tontine."), "member")
    require(h.member.hands_received < h.member.hands, "RG12", _("Every hand of this member has been served."), "member")
    require(not debt_of(h.member), "RG12", _("Settle the debts first."), "member")
    require(h.to_contact_id != h.member.contact_id, "RG12", _("Choose another person."), "to_contact")


def guard_approve_transfer(h: HandTransfer, actor, data) -> None:
    """RG12 approved by the bureau (not the member): the new holder takes the hand with the same rank; a member
    with one hand left leaves the tontine."""
    require(h.created_by_id != actor.pk, "RG12", _("The requester cannot approve."))
    m = h.member
    new, created = TontineMember.objects.get_or_create(
        entity_id=h.entity_id, tontine=h.tontine, contact=h.to_contact,
        defaults={"hands": 0, "order": m.order, "joined_on": timezone.localdate(), "entry_fee_paid": True,
                  "guarantor": m.guarantor, "created_by": actor})
    TontineMember.objects.filter(pk=new.pk).update(hands=new.hands + 1, status="active", is_active=True)
    if m.hands == 1:
        TontineMember.objects.filter(pk=m.pk).update(hands=0, status="left", is_active=False,
                                                     status_reason=_("Hand transferred"))
    else:
        TontineMember.objects.filter(pk=m.pk).update(hands=m.hands - 1)


def validate_swap(r: RankSwap) -> None:
    """RG13 two different members of the tontine, neither served yet, in fixed order."""
    require(r.tontine.allocation == "order", "RG13", _("Ranks exist only in fixed order."))
    require(r.first_id != r.second_id, "RG13", _("Choose two different members."), "second")
    for m in (r.first, r.second):
        require(m.tontine_id == r.tontine_id and m.status == "active" and m.hands_received == 0, "RG13",
                _("%(m)s has already been served or is not active.") % {"m": m})


def guard_approve_swap(r: RankSwap, actor, data) -> None:
    """RG13 approved by the bureau; the ranks are exchanged; the compensation, if any, is between them."""
    require(r.created_by_id != actor.pk, "RG13", _("The requester cannot approve."))
    validate_swap(r)
    a, b = r.first.order, r.second.order
    TontineMember.objects.filter(pk=r.first_id).update(order=None)
    TontineMember.objects.filter(pk=r.second_id).update(order=a)
    TontineMember.objects.filter(pk=r.first_id).update(order=b)


# ── SD05 Cash box: loans and aid ────────────────────────────────────────────────────────────────
def validate_loan(ln: Loan) -> None:
    """RG16 a member asks within P04 % of the cash box, P10 months at most; one loan at a time; a guarantor
    from P11; the interest P05 % per month is fixed at the request."""
    if ln.pk and ln.status != "requested":
        return
    e = ln.entity_id
    require(ln.member.tontine_id == ln.tontine_id and ln.member.status == "active", "RG16",
            _("Loans are for active members only."), "member")
    bal = fund_balance(ln.tontine)
    require(0 < ln.amount <= bal * Decimal(str(_p("loan.max_rate", e))) / 100, "RG16",
            _("Loan above the allowed share of the cash box (%(b)s).") % {"b": bal}, "amount")
    require(1 <= ln.months <= int(_p("loan.max_months", e)), "RG16",
            _("At most %(n)s months.") % {"n": _p("loan.max_months", e)}, "months")
    busy = Loan.objects.filter(member=ln.member, status__in=["requested", "approved", "disbursed"]).exclude(pk=ln.pk)
    require(not busy.exists(), "RG16", _("This member has a loan in progress."), "member")
    require(ln.amount < Decimal(str(_p("loan.guarantor_from", e))) or ln.guarantor_id is not None, "RG16",
            _("A guarantor is required from %(a)s.") % {"a": _p("loan.guarantor_from", e)}, "guarantor")
    ln.rate = Decimal(str(_p("loan.interest_rate", e))) * ln.months
    ln.interest = (ln.amount * ln.rate / 100).quantize(UNIT, ROUND_HALF_UP)


def guard_approve_loan(ln: Loan, actor, data) -> None:
    require(ln.created_by_id != actor.pk, "RG16", _("The requester cannot approve the loan."))
    ln.approved_by = actor


def guard_disburse(ln: Loan, actor, data) -> None:
    bal = fund_balance(ln.tontine)
    require(ln.amount <= bal, "RG16", _("Insufficient cash box (%(b)s).") % {"b": bal})
    ln.disbursed_on = timezone.localdate()
    ln.due_on = add_months(ln.disbursed_on, ln.months)
    _fund(ln.tontine, "loan", -ln.amount, member=ln.member, label=_("Loan due %(d)s") % {"d": ln.due_on}, actor=actor)


@transaction.atomic
def repay_loan(ln: Loan, actor, data) -> Loan:
    """RG17 repayment up to what is owed; fully repaid → repaid."""
    ensure_perm(actor, f"{M}.lend_tontine", entity_id=ln.entity_id)
    ln = Loan.objects.select_for_update().get(pk=ln.pk)
    require(ln.status == "disbursed", "RG17", _("This loan is not running."))
    amount = Decimal(str(data["amount"]))
    require(0 < amount <= ln.rest, "RG17", _("Amount above what is owed (%(r)s).") % {"r": ln.rest}, "amount")
    LoanRepayment.objects.create(entity_id=ln.entity_id, loan=ln, date=_d(data.get("date")), amount=amount,
                                 by_guarantor=bool(data.get("by_guarantor")), created_by=actor)
    _fund(ln.tontine, "repayment", amount, member=ln.member, actor=actor)
    ln.repaid += amount
    ln.save(update_fields=["repaid"])
    if ln.rest <= 0:
        from .workflows import loan_flow
        ln = loan_flow.run(ln, "repay", actor=actor)
    return ln


def check_loans(*, entity_id: int, on: dt.date | None = None) -> int:
    """RG17 a loan overdue for more than P12 days defaults: its rest becomes a debt carried by the guarantor."""
    on = on or timezone.localdate()
    days = int(_p("loan.default_days", entity_id))
    n = 0
    for ln in Loan.objects.filter(entity_id=entity_id, status="disbursed", due_on__lt=on - dt.timedelta(days=days)):
        d = _debt(ln.tontine, ln.member, "loan", ln.rest, reason=_("Loan in default"))
        if ln.guarantor_id or ln.member.guarantor_id:
            Debt.objects.filter(pk=d.pk).update(status="guarantor")
        Loan.objects.filter(pk=ln.pk).update(status="defaulted", status_reason=_("Overdue"))
        emit("tontines.loan.defaulted", {"id": ln.pk, "entity_id": entity_id})
        n += 1
    return n


def validate_aid(a: AidRequest) -> None:
    """RG18 within the type's maximum and the cash box; member for at least P13 months; document if required."""
    if a.pk and a.status != "requested":
        return
    e = a.entity_id
    require(a.member.tontine_id == a.tontine_id and a.member.status == "active", "RG18",
            _("Aid goes to active members."), "member")
    require(0 < a.amount and (not a.type.max_amount or a.amount <= a.type.max_amount), "RG18",
            _("At most %(m)s for this aid.") % {"m": a.type.max_amount}, "amount")
    require(not a.type.requires_document or bool(a.document), "RG18", _("Attach the supporting document."),
            "document")
    months = int(_p("aid.min_seniority_months", e))
    joined = a.member.joined_on or a.tontine.start_date
    require(add_months(joined, months) <= a.event_date, "RG18",
            _("Aid is open after %(n)s months of membership.") % {"n": months}, "event_date")


def guard_approve_aid(a: AidRequest, actor, data) -> None:
    require(a.created_by_id != actor.pk, "RG18", _("The requester cannot approve."))


def guard_pay_aid(a: AidRequest, actor, data) -> None:
    bal = fund_balance(a.tontine)
    require(a.amount <= bal, "RG18", _("Insufficient cash box (%(b)s).") % {"b": bal})
    _fund(a.tontine, "aid", -a.amount, member=a.member, label=f"{a.type.name} {a.details}", actor=actor)


def record_movement(t: Tontine, actor, data) -> FundMovement:
    """Other cash box movement (gift, expense of the session), signed, with a label; never below zero."""
    ensure_perm(actor, f"{M}.lend_tontine", entity_id=t.entity_id)
    amount = Decimal(str(data["amount"]))
    require(bool(data.get("label")), "RG10", _("Give a label."), "label")
    require(fund_balance(t) + amount >= 0, "RG10", _("Insufficient cash box."), "amount")
    return _fund(t, "other", amount, label=data["label"], actor=actor)


# ── SD06 Closing (RG20) ─────────────────────────────────────────────────────────────────────────
@transaction.atomic
def compute_closing(t: Tontine, actor, data=None) -> dict:
    """RG20 for each member: contributed, received, share of the cash box (pro rata of hands, P14), debts left;
    balance = what the association pays (+) or collects (−). A member not served gets its contributions back."""
    ensure_perm(actor, f"{M}.close_session", entity_id=t.entity_id)
    t.closure.all().delete()
    members = list(t.members.all())
    hands = sum(m.hands for m in members if m.status == "active") or 1
    distribute = _p("closing.distribute_fund", t.entity_id)
    fund = max(fund_balance(t), ZERO) if distribute else ZERO
    lines = []
    for m in members:
        contributed = m.contributions.aggregate(x=Sum("amount"))["x"] or ZERO
        received = Payout.objects.filter(member=m, status="paid").aggregate(x=Sum("net"))["x"] or ZERO
        share = (fund * m.hands / hands).quantize(UNIT, ROUND_DOWN) if m.status == "active" else ZERO
        debts = debt_of(m)
        refund = contributed if m.status != "active" and not m.hands_received else ZERO
        lines.append(ClosureLine(entity_id=t.entity_id, tontine=t, member=m, contributed=contributed,
                                 received=received, fund_share=share, debts=debts,
                                 balance=share + refund - debts, created_by=actor))
    ClosureLine.objects.bulk_create(lines)
    return {"members": len(lines), "fund": fund, "to_pay": sum((ln.balance for ln in lines if ln.balance > 0), ZERO)}


def effect_close_tontine(t: Tontine, actor, data) -> None:
    """The cash box distributed at the closing is booked out."""
    if not t.closure.exists():
        compute_closing(t, actor)
    for ln in t.closure.filter(fund_share__gt=0):
        _fund(t, "closing", -ln.fund_share, member=ln.member, label=_("Closing distribution"), actor=actor)


@transaction.atomic
def renew(t: Tontine, actor, data=None) -> Tontine:
    """F10 a new cycle with the same terms and the active members (ranks reset in fixed order)."""
    ensure_perm(actor, f"{M}.add_tontine", entity_id=t.entity_id)
    require(t.status == "closed", "RG20", _("Close the cycle first."))
    start = _d((data or {}).get("start_date"), _next_date(t, t.sessions.order_by("-n").first().date
                                                           if t.sessions.exists() else t.start_date))
    new = Tontine.objects.create(
        entity_id=t.entity_id, code=t.code, name=t.name, cycle=t.cycle + 1, previous=t, share_amount=t.share_amount,
        frequency=t.frequency, allocation=t.allocation, max_hands_per_member=t.max_hands_per_member,
        entry_fee=ZERO, late_penalty=t.late_penalty, absence_penalty=t.absence_penalty,
        solidarity_amount=t.solidarity_amount, host_fee=t.host_fee, guarantee_required=t.guarantee_required,
        start_date=start, venue=t.venue, rules=t.rules, created_by=actor)
    for m in t.members.filter(status="active"):
        TontineMember.objects.create(entity_id=t.entity_id, tontine=new, contact=m.contact, hands=m.hands,
                                     order=m.order, guarantor=m.guarantor, heir=m.heir, joined_on=m.joined_on,
                                     entry_fee_paid=True, created_by=actor)
    for o in t.officers.filter(until__isnull=True):
        Officer.objects.create(entity_id=t.entity_id, tontine=new, role=o.role, since=start, created_by=actor,
                               member=new.members.get(contact=o.member.contact))
    carry = fund_balance(t)
    if carry > 0:
        _fund(t, "closing", -carry, label=_("Carried to cycle %(n)s") % {"n": new.cycle}, actor=actor)
        _fund(new, "other", carry, label=_("Carried from cycle %(n)s") % {"n": t.cycle}, actor=actor)
    return new


# ── Reports ─────────────────────────────────────────────────────────────────────────────────────
def statement(t: Tontine, actor=None, data=None) -> dict:
    """R01 member statement: contributed, received, fines, debts, loans; cash box balance."""
    rows = []
    for m in t.members.select_related("contact"):
        rows.append({"member": str(m.contact), "hands": m.hands, "status": m.status,
                     "contributed": m.contributions.aggregate(x=Sum("amount"))["x"] or ZERO,
                     "fines": m.penalties.exclude(waived=True).aggregate(x=Sum("amount"))["x"] or ZERO,
                     "received": Payout.objects.filter(member=m, status="paid").aggregate(x=Sum("net"))["x"] or ZERO,
                     "debts": debt_of(m),
                     "loan": sum((ln.rest for ln in m.loans.filter(status="disbursed")), ZERO)})
    return {"fund": fund_balance(t), "members": rows}


def cash_book(t: Tontine, actor=None, data=None) -> dict:
    """R02 cash book: movements with running balance, totals per kind."""
    bal, rows = ZERO, []
    for f in t.fund.order_by("date", "id"):
        bal += f.amount
        rows.append({"date": f.date, "kind": f.kind, "member": str(f.member) if f.member_id else "",
                     "amount": f.amount, "balance": bal, "label": f.label})
    kinds = {k["kind"]: k["s"] for k in t.fund.values("kind").annotate(s=Sum("amount"))}
    return {"balance": bal, "by_kind": kinds, "movements": rows}


def calendar(t: Tontine, actor=None, data=None) -> list[dict]:
    """R03 calendar: date of each session, its beneficiary (or the expected one in fixed order), pot."""
    queue = []
    if t.allocation == "order":
        for m in sorted(_active(t), key=lambda m: m.order or 0):
            queue += [m] * (m.hands - m.hands_received)
    rows = []
    for s in t.sessions.order_by("n"):
        expected = s.beneficiary if s.beneficiary_id else (queue.pop(0) if queue else None)
        rows.append({"n": s.n, "date": s.date, "status": s.status, "beneficiary": str(expected or ""),
                     "pot": s.pot if s.status == "closed" else t.share_amount * total_hands(t) - t.host_fee})
    return rows


def debts_report(t: Tontine, actor=None, data=None) -> list[dict]:
    """R04 open debts per member with the guarantor who answers for them."""
    return [{"member": str(d.member), "kind": d.kind, "session": d.session.n if d.session_id else None,
             "rest": d.rest, "status": d.status, "guarantor": str(d.member.guarantor or "")}
            for d in Debt.objects.filter(tontine=t, status__in=["open", "guarantor"]).select_related("member")]


def attendance_report(t: Tontine, actor=None, data=None) -> list[dict]:
    """R05 attendance rate per member."""
    rows = []
    for m in _active(t):
        att = m.attendance.all()
        n = att.count()
        ok = att.filter(presence__in=["present", "represented"]).count()
        rows.append({"member": str(m), "sessions": n, "present": ok, "rate": round(ok * 100 / n) if n else None})
    return rows


REPORTS = {"R01": statement, "R02": cash_book, "R03": calendar, "R04": debts_report, "R05": attendance_report}


def report(t: Tontine, actor, data) -> object:
    ensure_perm(actor, f"{M}.view_reports", entity_id=t.entity_id)
    code = str((data or {}).get("code", "R01")).upper()
    require(code in REPORTS, "R", _("Unknown report."), "code")
    return REPORTS[code](t)


def daily(*, entity_id: int, on: dt.date | None = None) -> dict:
    """Nightly: loans in default (RG17), reminder of the sessions of tomorrow."""
    on = on or timezone.localdate()
    tomorrow = Session.objects.filter(entity_id=entity_id, status="planned", date=on + dt.timedelta(days=1))
    for s in tomorrow:
        emit("tontines.session.reminder", payload(s, None, date=str(s.date), tontine=str(s.tontine)))
    return {"defaulted_loans": check_loans(entity_id=entity_id, on=on), "reminders": tomorrow.count()}
