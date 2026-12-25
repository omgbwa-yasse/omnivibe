"""Rules of module 66 (RG01–RG37): see docs/02-fonctionnalites.md for the catalogue.

Prudential rules (loan classification, provisions, TEG, usury, PAR) come from the compliance_finance pack,
customer due diligence from the compliance_aml pack, postings go to accounting (25) when it is installed:
this module only calls their public interfaces."""
from __future__ import annotations

import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

from django.apps import apps
from django.db import transaction
from django.db.models import F, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from country_packs.compliance_aml import services as aml
from country_packs.compliance_finance import services as prudential
from omni.core import audit
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import add_months, assign_number, emit, payload, require

from .models import (AccountingRule, CashSession, CashTransfer, CommitteeDecision, CommitteeSession,
                     CreditAnalysis, GroupMembership, Guarantee, Installment, Loan, Member, ProvisionLine, ProvisionRun,
                     RecoveryAction, Repayment, Rescheduling, SavingsAccount, SavingsTransaction, ShareTransaction,
                     StandingOrder)

M = "microfinance"
ZERO = Decimal("0")
LIVE = ("draft", "submitted", "approved", "disbursed")
KYC_ORDER = ["none", "simplified", "standard", "enhanced"]
PER_YEAR = {"monthly": 12, "biweekly": 26, "weekly": 52}


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def _r(x) -> Decimal:
    """Amounts are rounded to P05 decimals (0 for XAF)."""
    q = Decimal(1).scaleb(-int(_p("rounding.decimals", None) or 0))
    return Decimal(x).quantize(q, ROUND_HALF_UP)


def _d(value, default: dt.date | None = None) -> dt.date:
    if not value:
        return default or timezone.localdate()
    return value if isinstance(value, dt.date) else dt.date.fromisoformat(str(value))


def _dec(value) -> Decimal:
    return Decimal(str(value or 0))


# ── SD13 Accounting ─────────────────────────────────────────────────────────────────────────────
def post_ledger(*, entity_id: int, operation: str, amount, date: dt.date, ref: str, label: str):
    """RG31 one balanced entry per operation when accounting (25) is installed and the operation has a
    complete rule; idempotent on (source, ref). Nothing is posted otherwise."""
    amount = _dec(amount)
    if amount <= 0 or not apps.is_installed("modules.accounting"):
        return None
    rule = AccountingRule.objects.filter(entity_id=entity_id, operation=operation, is_active=True,
                                         archived_at__isnull=True).first()
    if rule is None or not (rule.debit_account and rule.credit_account):
        return None
    from modules.accounting import services as acc
    return acc.post_entry(actor=None, entity_id=entity_id, journal_code=rule.journal_code, date=date,
                          label=label[:200], source=M, source_ref=f"{operation}:{ref}"[:100],
                          lines=[acc.LineIn(account=rule.debit_account, debit=amount),
                                 acc.LineIn(account=rule.credit_account, credit=amount)])


# ── SD04 Cash ───────────────────────────────────────────────────────────────────────────────────
def open_session_of(actor, entity_id: int) -> CashSession | None:
    if actor is None:
        return None
    return CashSession.objects.filter(entity_id=entity_id, teller=actor, status="open").first()


def _cash_session(actor, entity_id: int, channel: str = "cash") -> CashSession | None:
    """RG15 a cash operation is made inside the teller's open cash session (P16)."""
    if channel != "cash":
        return None
    s = open_session_of(actor, entity_id)
    require(s is not None or not _p("cash.require_session", entity_id), "RG15",
            _("Open your cash session before a cash operation."))
    return s


def _cash(session: CashSession | None, signed) -> None:
    """Cash in (+) or out (−) of a session."""
    if session is None or not signed:
        return
    signed = _dec(signed)
    if signed > 0:
        CashSession.objects.filter(pk=session.pk).update(cash_in=F("cash_in") + signed)
    else:
        s = CashSession.objects.select_for_update().get(pk=session.pk)
        require(s.expected_cash + signed >= 0, "RG17", _("Not enough cash in the till (%(c)s).")
                % {"c": s.expected_cash})
        CashSession.objects.filter(pk=session.pk).update(cash_out=F("cash_out") - signed)


def validate_session(s: CashSession) -> None:
    """RG15 one open session per desk and per teller."""
    if s.pk:
        return
    require(not CashSession.objects.filter(entity_id=s.entity_id, teller=s.teller_id, status="open").exists(),
            "RG15", _("This teller already has an open cash session."), "teller")
    require(not s.desk.is_vault or s.opening_cash >= 0, "RG15", _("Invalid opening cash."))


def guard_close_session(s: CashSession, actor, data) -> None:
    """RG16 counted cash − expected cash = difference; above the tolerance (P17) a reason is required."""
    s.counted_cash = _dec(data["counted_amount"])
    s.difference = s.counted_cash - s.expected_cash
    tolerance = _dec(_p("cash.tolerance", s.entity_id))
    if abs(s.difference) > tolerance:
        reason = (data.get("reason") or "").strip()
        require(bool(reason), "RG16", _("Difference of %(d)s: give a reason.") % {"d": s.difference}, "reason")
        s.status_reason = reason
    require(not s.transfers_out.filter(status="sent").exists(), "RG17",
            _("A cash transfer sent from this session is not received yet."))


def guard_validate_session(s: CashSession, actor, data) -> None:
    """RG16 the session is validated by someone other than the teller (four eyes)."""
    require(s.teller_id != actor.pk, "RG16", _("The teller cannot validate their own session."))
    s.validated_by = actor


def validate_transfer(t: CashTransfer) -> None:
    """RG17 the sending session is open and holds the cash; the amount leaves the till at once."""
    if t.pk:
        return
    require(t.amount > 0, "RG17", _("The amount must be positive."), "amount")
    require(t.from_session.status == "open", "RG17", _("The sending session is not open."), "from_session")
    require(t.to_desk_id != t.from_session.desk_id, "RG17", _("Choose another desk."), "to_desk")
    _cash(t.from_session, -t.amount)


def guard_receive_transfer(t: CashTransfer, actor, data) -> None:
    s = CashSession.objects.filter(desk=t.to_desk, status="open").first()
    require(s is not None, "RG17", _("The receiving desk has no open session."))
    t.to_session = s
    _cash(s, t.amount)
    post_ledger(entity_id=t.entity_id, operation="cash_transfer", amount=t.amount, date=timezone.localdate(),
                ref=f"T{t.pk}", label=_("Cash transfer %(a)s → %(b)s") % {"a": t.from_session.desk, "b": t.to_desk})


def guard_cancel_transfer(t: CashTransfer, actor, data) -> None:
    require(t.from_session.status == "open", "RG17", _("The sending session is closed."))
    _cash(t.from_session, t.amount)


# ── SD02 Members ────────────────────────────────────────────────────────────────────────────────
def validate_member(m: Member) -> None:
    if not m.pk:
        assign_number(m, module=M, setting="numbering.member_pattern", name="member", on=m.joined_on)
        m.officer_id = m.officer_id or (m.branch.manager_id if m.branch_id else None)


def guard_admit(m: Member, actor, data) -> None:
    """RG19 admission: no watchlist hit, due diligence level ≥ P23, at least P11 shares paid."""
    hits = aml.screen_name(entity_id=m.entity_id, name=str(m.contact), kinds=("sanctions",))
    require(not hits, "RG19", _("The name matches a sanctions list (%(l)s): refer to the compliance officer.")
            % {"l": hits[0]["list"] if hits else ""})
    from country_packs.compliance_aml.models import CustomerDueDiligence
    cdd = CustomerDueDiligence.objects.filter(entity_id=m.entity_id, contact_id=m.contact_id).first()
    level = cdd.level if cdd else "none"
    need = str(_p("kyc.min_level", m.entity_id))
    require(KYC_ORDER.index(level) >= KYC_ORDER.index(need), "RG19",
            _("Customer due diligence %(l)s below the required level %(n)s.") % {"l": level, "n": need})
    shares = m.share_moves.aggregate(n=Sum("count"))["n"] or 0
    require(shares >= int(_p("shares.min_count", m.entity_id)), "RG19",
            _("Subscribe at least %(n)s shares before admission.") % {"n": _p("shares.min_count", m.entity_id)})
    if m.kind == "group":
        n = m.group_members.filter(left_on__isnull=True).count()
        require(n >= int(_p("group.min_members", m.entity_id)), "RG34",
                _("A solidarity group needs at least %(n)s members.") % {"n": _p("group.min_members", m.entity_id)})


@transaction.atomic
def subscribe_shares(m: Member, actor, data) -> ShareTransaction:
    """F02 shares are paid at the unit price P12 (cash through the session, or from savings)."""
    ensure_perm(actor, f"{M}.admit_member", entity_id=m.entity_id)
    require(m.status in ("candidate", "active"), "RG19", _("Shares are subscribed by candidates and members."))
    count = int(data["count"])
    require(count > 0, "RG19", _("The number of shares must be positive."), "count")
    amount = _r(count * _dec(_p("shares.unit_price", m.entity_id)))
    on = _d(data.get("date"))
    _cash(_cash_session(actor, m.entity_id), amount)
    t = ShareTransaction.objects.create(entity_id=m.entity_id, member=m, date=on, kind="subscription", count=count,
                                        amount=amount, created_by=actor)
    Member.objects.filter(pk=m.pk).update(share_capital=F("share_capital") + amount)
    post_ledger(entity_id=m.entity_id, operation="share_subscription", amount=amount, date=on, ref=f"S{t.pk}",
                label=_("Shares %(n)s") % {"n": m.number})
    return t


def guard_leave(m: Member, actor, data) -> None:
    """RG20 exit: no live loan, no guarantee given on a live loan, every savings account closed;
    the shares are refunded."""
    exit_kind = data.get("exit_kind") or "resigned"
    require(exit_kind in ("resigned", "deceased", "excluded"), "RG20", _("Unknown exit."), "exit_kind")
    require(not m.loans.filter(status__in=LIVE).exists(), "RG20", _("The member has a loan in progress."))
    require(not Guarantee.objects.filter(entity_id=m.entity_id, guarantor_id=m.contact_id, status="held",
                                         loan__status__in=LIVE).exists(),
            "RG20", _("The member guarantees a loan in progress."))
    require(not m.savings.exclude(status="closed").exists(), "RG20", _("Close the savings accounts first."))
    m.exit_kind, m.left_on = exit_kind, timezone.localdate()
    shares = m.share_moves.aggregate(n=Sum("count"))["n"] or 0
    refunded = m.share_moves.filter(kind="refund").aggregate(n=Sum("count"))["n"] or 0
    count = shares - 2 * refunded
    if m.share_capital > 0:
        _cash(_cash_session(actor, m.entity_id), -m.share_capital)
        t = ShareTransaction.objects.create(entity_id=m.entity_id, member=m, date=m.left_on, kind="refund",
                                            count=max(count, 0), amount=m.share_capital, created_by=actor)
        post_ledger(entity_id=m.entity_id, operation="share_refund", amount=m.share_capital, date=m.left_on,
                    ref=f"S{t.pk}", label=_("Shares refunded %(n)s") % {"n": m.number})
        m.share_capital = ZERO


def validate_group_membership(g: GroupMembership) -> None:
    require(g.group.kind == "group", "RG34", _("Choose a solidarity group."), "group")
    require(g.member.kind == "individual" and g.member_id != g.group_id, "RG34",
            _("A group gathers individual members."), "member")


def validate_beneficiary(b) -> None:
    others = b.member.beneficiaries.exclude(pk=b.pk).aggregate(s=Sum("share"))["s"] or ZERO
    require(0 < b.share and others + b.share <= 100, "RG20", _("The shares of the beneficiaries exceed 100 %."),
            "share")


# ── SD03 Savings ────────────────────────────────────────────────────────────────────────────────
def validate_savings(a: SavingsAccount) -> None:
    """RG01 the holder is an active member; a term deposit gets its maturity; number from P02."""
    if a.pk:
        return
    require(a.member.entity_id == a.entity_id, "RG01", _("Member of another entity."), "member")
    require(a.member.status == "active", "RG01", _("Only an admitted member opens an account."), "member")
    require(not a.co_holder_id or (a.co_holder.status == "active" and a.co_holder_id != a.member_id), "RG01",
            _("The joint holder must be another active member."), "co_holder")
    if a.product.kind == "term":
        require(a.product.term_months > 0, "RG01", _("The term product has no term."), "product")
        a.maturity = add_months(a.opened_on, a.product.term_months)
    a.last_activity = a.opened_on
    assign_number(a, module=M, setting="numbering.account_pattern", name="account", on=a.opened_on)


def _move(a: SavingsAccount, *, kind: str, signed, actor, date: dt.date, reference: str = "",
          session: CashSession | None = None, reversal_of=None) -> SavingsTransaction:
    """Low-level movement of a locked account: balance, journal line, event."""
    signed = _dec(signed)
    a.balance += signed
    fields = ["balance"]
    if kind in ("deposit", "withdrawal"):
        a.last_activity = date
        fields.append("last_activity")
    a.save(update_fields=fields)
    t = SavingsTransaction.objects.create(entity_id=a.entity_id, account=a, date=date, kind=kind, amount=signed,
                                          balance_after=a.balance, reference=reference, session=session,
                                          reversal_of=reversal_of, created_by=actor)
    emit("microfinance.savings.posted", payload(t, actor, account=a.number, kind=kind, amount=str(signed)))
    return t


OPERATION_OF = {"deposit": "deposit", "withdrawal": "withdrawal", "interest": "savings_interest",
                "fee": "savings_fee"}


@transaction.atomic
def post_savings(account: SavingsAccount, *, kind: str, amount, actor, date=None, reference: str = "",
                 check: bool = True, channel: str = "cash") -> SavingsTransaction:
    """F03 deposit or withdrawal. RG02 a withdrawal keeps the minimum balance plus the pledged amount;
    RG03 a term deposit cannot be withdrawn before maturity; RG04 blocked or closed accounts do not move;
    RG21 a dormant account takes deposits (which wake it) but no withdrawal; RG05 cash screened by the
    AML pack; RG15 cash goes through the teller's session."""
    a = SavingsAccount.objects.select_for_update().select_related("product", "member__contact").get(pk=account.pk)
    amount, date = _dec(amount), _d(date)
    require(amount > 0, "RG02", _("The amount must be positive."), "amount")
    require(a.status in ("active", "dormant"), "RG04", _("The account is not active."))
    if a.status == "dormant":
        require(kind != "withdrawal", "RG21", _("Dormant account: reactivate it before a withdrawal."))
        if kind == "deposit":
            a.status = "active"
            a.save(update_fields=["status"])
    sign = 1 if kind in ("deposit", "interest", "disbursement") else -1
    if kind == "withdrawal":
        require(a.product.kind != "term" or (a.maturity and date >= a.maturity), "RG03",
                _("A term deposit cannot be withdrawn before %(d)s.") % {"d": a.maturity})
        free = a.balance - a.product.min_balance - a.pledged - a.product.withdrawal_fee
        require(amount <= free, "RG02", _("Available balance: %(f)s.") % {"f": max(free, ZERO)}, "amount")
    elif sign < 0:
        require(amount <= a.balance - a.pledged, "RG02", _("Insufficient available balance."), "amount")
    if check and kind in ("deposit", "withdrawal") and channel == "cash":
        res = aml.check_operation(entity_id=a.entity_id, contact_id=a.member.contact_id,
                                  contact_name=str(a.member.contact), amount=amount, currency="XAF", source=M)
        require(res["allowed"], "RG05", _("Operation blocked by the anti-money-laundering controls: %(r)s")
                % {"r": "; ".join(res["reasons"])})
    session = _cash_session(actor, a.entity_id, channel) if kind in ("deposit", "withdrawal") else None
    _cash(session, sign * amount)
    t = _move(a, kind=kind, signed=sign * amount, actor=actor, date=date, reference=reference, session=session)
    if kind in OPERATION_OF:
        post_ledger(entity_id=a.entity_id, operation=OPERATION_OF[kind], amount=amount, date=date, ref=f"E{t.pk}",
                    label=f"{t.get_kind_display()} {a.number}")
    if kind == "withdrawal" and a.product.withdrawal_fee > 0:
        _move(a, kind="fee", signed=-a.product.withdrawal_fee, actor=actor, date=date, reference=f"FEE-{t.pk}")
        post_ledger(entity_id=a.entity_id, operation="savings_fee", amount=a.product.withdrawal_fee, date=date,
                    ref=f"W{t.pk}", label=_("Withdrawal fee %(n)s") % {"n": a.number})
    return t


def deposit(a, actor, data):
    ensure_perm(actor, f"{M}.post_savings", entity_id=a.entity_id)
    return post_savings(a, kind="deposit", amount=data["amount"], actor=actor, reference=data.get("reference", ""))


def withdraw(a, actor, data):
    ensure_perm(actor, f"{M}.post_savings", entity_id=a.entity_id)
    return post_savings(a, kind="withdrawal", amount=data["amount"], actor=actor,
                        reference=data.get("reference", ""))


@transaction.atomic
def break_deposit(a: SavingsAccount, actor, data=None) -> SavingsTransaction:
    """F03.4 early withdrawal of a term deposit: the penalty (share of the interest earned) is charged,
    then the free balance is paid out."""
    ensure_perm(actor, f"{M}.post_savings", entity_id=a.entity_id)
    a = SavingsAccount.objects.select_for_update().select_related("product").get(pk=a.pk)
    require(a.product.kind == "term" and a.status == "active", "RG03", _("Only an active term deposit is broken."))
    on = timezone.localdate()
    earned = a.transactions.filter(kind="interest").aggregate(s=Sum("amount"))["s"] or ZERO
    penalty = min(_r(earned * a.product.early_withdrawal_penalty / 100), a.balance - a.pledged)
    if penalty > 0:
        _move(a, kind="fee", signed=-penalty, actor=actor, date=on, reference="EARLY")
        post_ledger(entity_id=a.entity_id, operation="savings_fee", amount=penalty, date=on, ref=f"B{a.pk}",
                    label=_("Early withdrawal penalty %(n)s") % {"n": a.number})
    free = a.balance - a.pledged
    require(free > 0, "RG02", _("Nothing to withdraw."))
    session = _cash_session(actor, a.entity_id)
    _cash(session, -free)
    t = _move(a, kind="withdrawal", signed=-free, actor=actor, date=on, reference="EARLY", session=session)
    post_ledger(entity_id=a.entity_id, operation="withdrawal", amount=free, date=on, ref=f"E{t.pk}",
                label=_("Early withdrawal %(n)s") % {"n": a.number})
    return t


@transaction.atomic
def reverse_transaction(t: SavingsTransaction, actor, data) -> SavingsTransaction:
    """RG29 a deposit, withdrawal or fee entered by mistake is reversed by a mirror line, the same day
    (P24), once, with a reason; cash goes back through the session."""
    ensure_perm(actor, f"{M}.reverse_operation", entity_id=t.entity_id)
    reason = (data.get("reason") or "").strip()
    require(bool(reason), "RG29", _("Give the reason of the reversal."), "reason")
    require(t.kind in ("deposit", "withdrawal", "fee"), "RG29", _("This operation cannot be reversed."))
    require(t.reversal_of_id is None and not SavingsTransaction.objects.filter(reversal_of=t).exists(), "RG29",
            _("Already reversed."))
    today = timezone.localdate()
    require(not _p("reversal.same_day_only", t.entity_id) or t.date == today, "RG29",
            _("Only an operation of the day is reversed."))
    a = SavingsAccount.objects.select_for_update().get(pk=t.account_id)
    require(a.balance - t.amount >= a.pledged or t.amount < 0, "RG29", _("The balance no longer allows it."))
    session = None
    if t.session_id:
        session = _cash_session(actor, t.entity_id)
        _cash(session, -t.amount)
    r = _move(a, kind="reversal", signed=-t.amount, actor=actor, date=today, reference=reason[:60],
              session=session, reversal_of=t)
    mirror = {"deposit": "withdrawal", "withdrawal": "deposit"}.get(t.kind)
    if mirror:                                  # the opposite operation reverses the entry
        post_ledger(entity_id=t.entity_id, operation=mirror, amount=abs(t.amount), date=today, ref=f"R{r.pk}",
                    label=_("Reversal %(n)s") % {"n": a.number})
    audit.log(actor=actor, action="microfinance.reversal", obj=r, data={"of": t.pk, "reason": reason})
    return r


def accrue_interest(*, entity_id: int, on: dt.date, actor=None) -> int:
    """F04 monthly interest on savings: balance × annual rate / 12, then the monthly fee; idempotent."""
    n = 0
    for a in SavingsAccount.objects.filter(entity_id=entity_id, status__in=["active", "dormant"]).select_related(
            "product"):
        ref = f"INT-{on:%Y%m}"
        if a.transactions.filter(reference=ref).exists():
            continue
        with transaction.atomic():
            a = SavingsAccount.objects.select_for_update().select_related("product").get(pk=a.pk)
            interest = _r(a.balance * a.product.annual_rate / 100 / 12)
            if interest > 0:
                t = _move(a, kind="interest", signed=interest, actor=actor, date=on, reference=ref)
                post_ledger(entity_id=entity_id, operation="savings_interest", amount=interest, date=on,
                            ref=f"E{t.pk}", label=f"{ref} {a.number}")
                n += 1
            fee = min(a.product.monthly_fee, a.balance - a.pledged)
            if fee > 0:
                t = _move(a, kind="fee", signed=-fee, actor=actor, date=on, reference=f"FEE-{on:%Y%m}")
                post_ledger(entity_id=entity_id, operation="savings_fee", amount=fee, date=on, ref=f"E{t.pk}",
                            label=f"FEE-{on:%Y%m} {a.number}")
    return n


def guard_close_account(a: SavingsAccount, actor, data) -> None:
    """RG02 a pledged account is not closed; the remaining balance (minimum balance included) is paid out
    through the teller's session."""
    require(a.pledged == 0, "RG02", _("Savings pledged for a loan."))
    if a.balance > 0:
        session = _cash_session(actor, a.entity_id)
        _cash(session, -a.balance)
        amount, on = a.balance, timezone.localdate()
        t = _move(a, kind="withdrawal", signed=-amount, actor=actor, date=on, reference="CLOSE", session=session)
        post_ledger(entity_id=a.entity_id, operation="withdrawal", amount=amount, date=on, ref=f"E{t.pk}",
                    label=_("Closing %(n)s") % {"n": a.number})


def validate_standing_order(o: StandingOrder) -> None:
    require(o.account.member_id == o.loan.member_id or o.account.co_holder_id == o.loan.member_id, "RG32",
            _("The account must belong to the borrower."), "account")
    require(o.loan.status in ("approved", "disbursed"), "RG32", _("The loan is not in progress."), "loan")


# ── SD05 Credit: schedule ───────────────────────────────────────────────────────────────────────
def periods_of(term_months: int, frequency: str) -> int:
    return max(1, round(term_months * PER_YEAR[frequency or "monthly"] / 12))


def due_date(first: dt.date, k: int, frequency: str) -> dt.date:
    if frequency == "weekly":
        return first + dt.timedelta(days=7 * k)
    if frequency == "biweekly":
        return first + dt.timedelta(days=14 * k)
    return add_months(first, k)


def build_schedule(*, amount, annual_rate, months: int, method: str, frequency: str = "monthly",
                   grace: int = 0) -> list[tuple]:
    """RG06 / RG18 amortisation per period (weekly, every two weeks, monthly). The first `grace` periods
    pay interest only; declining balance gives constant instalments after the grace, flat rate charges
    interest on the initial amount; the last instalment absorbs the rounding. Returns (principal, interest)."""
    amount = Decimal(amount)
    n = periods_of(months, frequency)
    grace = min(grace, n - 1)
    i = Decimal(annual_rate) / 100 / PER_YEAR[frequency or "monthly"]
    rows, left, k = [], amount, n - grace
    for _g in range(grace):
        rows.append((ZERO, _r(amount * i)))
    if method == "flat":
        interest, principal = _r(amount * i), _r(amount / k)
        for j in range(1, k + 1):
            p = left if j == k else principal
            rows.append((p, interest))
            left -= p
        return rows
    pay = _r(amount / k) if i == 0 else _r(amount * i / (1 - (1 + i) ** -k))
    for j in range(1, k + 1):
        interest = _r(left * i)
        p = left if j == k else pay - interest
        rows.append((p, interest))
        left -= p
    return rows


def _schedule_of(o: Loan) -> list[tuple]:
    return build_schedule(amount=o.amount, annual_rate=o.annual_rate or o.product.annual_rate,
                          months=o.term_months, method=o.product.method,
                          frequency=o.frequency or o.product.frequency, grace=o.grace_periods)


def first_instalment(o: Loan) -> Decimal:
    rows = _schedule_of(o)
    return max(p + i for p, i in rows)


def validate_loan(o: Loan) -> None:
    """RG07 amount, term and grace within the product, borrower active and of the right kind; an application
    is modified only before submission; the product rate, fees (RG36 insurance) are frozen on the draft."""
    pr = o.product
    if o.pk:
        before = Loan.objects.get(pk=o.pk)
        require(before.status == "draft", "RG07", _("Only an application in preparation is modified."))
    require(pr.min_amount <= o.amount and (not pr.max_amount or o.amount <= pr.max_amount), "RG07",
            _("Amount outside the product range %(a)s – %(b)s.") % {"a": pr.min_amount, "b": pr.max_amount},
            "amount")
    require(1 <= o.term_months <= pr.max_term_months, "RG07",
            _("Term above the product maximum (%(m)s months).") % {"m": pr.max_term_months}, "term_months")
    require(o.grace_periods <= pr.max_grace_periods, "RG18",
            _("At most %(n)s grace periods.") % {"n": pr.max_grace_periods}, "grace_periods")
    require(o.member.entity_id == o.entity_id, "RG07", _("Member of another entity."), "member")
    require(o.member.status == "active", "RG07", _("The borrower is not an active member."), "member")
    require(pr.target == "any" or (pr.target == "group") == (o.member.kind == "group"), "RG34",
            _("This product is not open to this kind of borrower."), "product")
    o.frequency = o.frequency or pr.frequency
    o.branch_id = o.branch_id or o.member.branch_id
    o.officer_id = o.officer_id or o.member.officer_id
    o.annual_rate = pr.annual_rate
    o.fees = _r(o.amount * pr.fee_rate / 100)
    o.insurance = _r(o.amount * pr.insurance_rate / 100)


def validate_analysis(a: CreditAnalysis) -> None:
    """RG22 capacity = (revenue − business expenses − household expenses − other debts) × P14 %."""
    require(a.loan.status in ("draft", "submitted"), "RG22", _("The application is already decided."), "loan")
    surplus = a.business_revenue - a.business_expenses - a.household_expenses - a.other_debts
    a.capacity = _r(max(surplus, ZERO) * _dec(_p("analysis.capacity_ratio", a.entity_id)) / 100)


def exposure(member: Member, exclude: Loan | None = None) -> Decimal:
    """Principal outstanding plus loans approved and not disbursed yet, for one member."""
    total = ZERO
    for o in member.loans.filter(status__in=["approved", "disbursed"]).exclude(pk=getattr(exclude, "pk", None)):
        total += outstanding(o) if o.status == "disbursed" else o.amount
    return total


def guard_submit(o: Loan, actor, data) -> None:
    """RG22 analysis done and instalment ≤ capacity (P18); RG26 guarantees ≥ product ratio;
    RG10 max loans; RG25 exposure ≤ P15."""
    pr, e = o.product, o.entity_id
    if _p("analysis.required", e):
        a = CreditAnalysis.objects.filter(loan=o).first()
        require(a is not None, "RG22", _("Record the credit analysis first."))
        inst = first_instalment(o)
        require(inst <= a.capacity, "RG22", _("Instalment %(i)s above the repayment capacity %(c)s.")
                % {"i": inst, "c": a.capacity})
    need = o.amount * pr.guarantee_ratio / 100
    got = o.guarantees.filter(status="held").aggregate(s=Sum("retained_value"))["s"] or ZERO
    require(got >= need, "RG26", _("Guarantees %(g)s below the required %(n)s.") % {"g": got, "n": _r(need)})
    active = Loan.objects.filter(member=o.member, status__in=["approved", "disbursed"]).exclude(pk=o.pk).count()
    require(active < int(_p("loan.max_active", e)), "RG10", _("The member already has the maximum number of loans."))
    cap = _dec(_p("exposure.max_per_member", e))
    require(not cap or exposure(o.member, o) + o.amount <= cap, "RG25",
            _("Total exposure on this member above %(c)s.") % {"c": cap})


def needs_committee(o: Loan) -> bool:
    """RG23 above the delegation amount (P19), RG24 always for insiders."""
    return o.member.is_insider or o.amount > _dec(_p("credit.delegation_amount", o.entity_id))


def guard_approve(o: Loan, actor, data) -> None:
    """RG12 the maker cannot approve (P07); RG23/RG24 committee decision when required; RG09 compulsory
    savings available; RG11 instalment ≤ P04 % of declared income; RG13 TEG ≤ usury rate (pack)."""
    pr, e = o.product, o.entity_id
    if _p("approval.four_eyes", e):
        require(o.created_by_id != actor.pk, "RG12", _("The person who entered the application cannot approve it."))
    if needs_committee(o):
        d = CommitteeDecision.objects.filter(pk=data.get("decision_id"), loan=o, decision="approved").first()
        require(d is not None, "RG23", _("This application must be decided by the credit committee."))
        o.committee_decision = d
    if pr.savings_ratio:
        need_s = o.amount * pr.savings_ratio / 100
        free = sum((a.balance - a.pledged for a in o.member.savings.filter(status="active")), ZERO)
        require(free >= need_s, "RG09", _("Compulsory savings %(n)s not available (%(f)s).")
                % {"n": _r(need_s), "f": free})
    if o.member.monthly_income:
        cap = o.member.monthly_income * _dec(_p("loan.max_debt_ratio", e)) / 100
        per_month = first_instalment(o) * PER_YEAR[o.frequency or "monthly"] / 12
        require(per_month <= cap, "RG11", _("Instalment %(i)s above %(p)s %% of the declared income.")
                % {"i": _r(per_month), "p": _p("loan.max_debt_ratio", e)})
    o.effective_rate = teg(o, timezone.localdate())
    prudential.check_usury(entity_id=e, rate=o.effective_rate)
    o.approved_by = actor


def teg(o: Loan, start: dt.date) -> Decimal:
    rows = _schedule_of(o)
    freq = o.frequency or o.product.frequency
    first = o.first_due or due_date(start, 1, freq)
    return prudential.effective_annual_rate(
        disbursed_on=start, net_amount=o.amount - o.fees - o.insurance,
        repayments=[(due_date(first, n, freq), p + i) for n, (p, i) in enumerate(rows)])


# ── SD06 Committee ──────────────────────────────────────────────────────────────────────────────
def validate_committee(c: CommitteeSession) -> None:
    if not c.pk:
        assign_number(c, module=M, setting="numbering.committee_pattern", name="committee", on=c.date)


@transaction.atomic
def decide(c: CommitteeSession, actor, data) -> CommitteeDecision:
    """F09 decision of the committee on one submitted application: approved (amount and term at most those
    requested, RG35), rejected or adjourned. Approval then runs the loan approval (RG12, RG09, RG11, RG13)."""
    from .workflows import loan_flow
    ensure_perm(actor, f"{M}.approve_loan", entity_id=c.entity_id)
    require(c.status == "open", "RG35", _("The committee session is closed."))
    o = Loan.objects.select_for_update().get(pk=data["loan_id"], entity_id=c.entity_id)
    require(o.status == "submitted", "RG35", _("Only a submitted application is decided."))
    decision = data["decision"]
    require(decision in ("approved", "rejected", "adjourned"), "RG35", _("Unknown decision."), "decision")
    amount = _dec(data.get("approved_amount") or o.amount)
    term = int(data.get("approved_term") or o.term_months)
    require(amount <= o.amount and term <= o.term_months or decision != "approved", "RG35",
            _("The committee grants at most the amount and term requested."))
    d = CommitteeDecision.objects.create(entity_id=c.entity_id, session=c, loan=o, decision=decision,
                                         approved_amount=amount if decision == "approved" else None,
                                         approved_term=term if decision == "approved" else None,
                                         conditions=data.get("conditions", ""), created_by=actor)
    if decision == "approved":
        if (amount, term) != (o.amount, o.term_months):
            o.amount, o.term_months = amount, term
            o.fees = _r(amount * o.product.fee_rate / 100)
            o.insurance = _r(amount * o.product.insurance_rate / 100)
            o.save(update_fields=["amount", "term_months", "fees", "insurance"])
        loan_flow.run(o, "approve", actor=actor, data={"decision_id": d.pk})
    elif decision == "rejected":
        loan_flow.run(o, "reject", actor=actor, data={"reason": data.get("conditions") or _("Committee decision")})
    return d


def guard_close_committee(c: CommitteeSession, actor, data) -> None:
    require(bool(c.minutes.strip()), "RG35", _("Write the minutes before closing the session."))
    require(c.decisions.exists(), "RG35", _("The session has no decision."))


# ── SD07 Guarantees ─────────────────────────────────────────────────────────────────────────────
def validate_guarantee(g: Guarantee) -> None:
    """RG26 value retained = declared value × (1 − haircut); RG27 the borrower is not their own guarantor;
    guarantees are added before the decision."""
    if g.pk:
        return
    require(g.loan.status in ("draft", "submitted"), "RG26", _("Guarantees are given before the decision."), "loan")
    if g.type_id:
        g.kind = g.type.behaviour
        haircut = g.type.haircut
    else:
        haircut = ZERO
    require(bool(g.kind), "RG26", _("Choose the guarantee type."), "type")
    g.retained_value = _r(g.value * (1 - haircut / 100))
    if g.kind == "guarantor":
        require(g.guarantor_id is not None, "RG27", _("Name the guarantor."), "guarantor")
        require(g.guarantor_id != g.loan.member.contact_id, "RG27", _("The borrower cannot guarantee their own loan."),
                "guarantor")
    if g.kind == "savings":
        require(g.savings_account_id is not None, "RG26", _("Choose the pledged account."), "savings_account")
        free = g.savings_account.balance - g.savings_account.pledged
        require(g.value <= free, "RG26", _("Only %(f)s available on this account.") % {"f": free}, "value")


def _pledge(o: Loan) -> None:
    """At disbursement, savings guarantees then compulsory savings (RG09) are pledged; recorded on the loan."""
    pledges: list[dict] = []
    for g in o.guarantees.filter(kind="savings", status="held", savings_account__isnull=False):
        SavingsAccount.objects.filter(pk=g.savings_account_id).update(pledged=F("pledged") + g.value)
        pledges.append({"account": g.savings_account_id, "amount": str(g.value)})
    need = _r(o.amount * o.product.savings_ratio / 100) - sum((Decimal(p["amount"]) for p in pledges), ZERO)
    for a in o.member.savings.filter(status="active").order_by("-balance"):
        if need <= 0:
            break
        take = min(need, a.balance - a.pledged)
        if take > 0:
            SavingsAccount.objects.filter(pk=a.pk).update(pledged=F("pledged") + take)
            pledges.append({"account": a.pk, "amount": str(take)})
            need -= take
    o.pledges = pledges


def _release_pledges(o: Loan) -> None:
    for p in o.pledges or []:
        SavingsAccount.objects.filter(pk=p["account"]).update(pledged=F("pledged") - Decimal(p["amount"]))
    o.pledges = []


def guard_release(g: Guarantee, actor, data) -> None:
    require(g.loan.status in ("closed", "rejected", "cancelled", "draft", "submitted"), "RG26",
            _("A guarantee is released when the loan is repaid, refused or before the decision."))
    if g.kind == "savings" and g.loan.pledges:
        left = []
        for p in g.loan.pledges:
            if p["account"] == g.savings_account_id and Decimal(p["amount"]) == g.value:
                SavingsAccount.objects.filter(pk=p["account"]).update(pledged=F("pledged") - g.value)
            else:
                left.append(p)
        Loan.objects.filter(pk=g.loan_id).update(pledges=left)


def guard_realize(g: Guarantee, actor, data) -> None:
    """F14 a guarantee is realized when the loan is P26 days past due or written off; the proceeds repay it."""
    o = g.loan
    require(o.status == "written_off" or (o.status == "disbursed" and days_past_due(o) >= int(
        _p("guarantee.realize_days", o.entity_id))), "RG26",
            _("The loan is not late enough to realize its guarantees."))
    amount = _dec(data["amount"])
    require(0 < amount, "RG26", _("Enter the amount realized."), "amount")
    if g.kind == "savings":
        require(amount <= g.value, "RG26", _("At most the pledged amount."), "amount")
        p = next((x for x in o.pledges if x["account"] == g.savings_account_id), None)
        if p:
            SavingsAccount.objects.filter(pk=p["account"]).update(pledged=F("pledged") - Decimal(p["amount"]))
            Loan.objects.filter(pk=o.pk).update(pledges=[x for x in o.pledges if x is not p])
        acc = SavingsAccount.objects.select_for_update().get(pk=g.savings_account_id)
        _move(acc, kind="repayment", signed=-amount, actor=actor, date=timezone.localdate(), reference=o.number)
        channel = "savings"
    else:
        channel = "mobile"            # proceeds of a sale: no cash through the till
    g.realized_amount = amount
    repay(Loan.objects.get(pk=o.pk), actor, {"amount": amount, "channel": channel, "_kind": "guarantee",
                                             "_no_savings_debit": True})


# ── SD08 Disbursement and repayment ─────────────────────────────────────────────────────────────
def guard_disburse(o: Loan, actor, data) -> None:
    """F06 / RG37 disbursement of the net amount (amount − fees − insurance) in cash through the session or
    to a savings account; the schedule is frozen and savings are pledged."""
    o.disbursed_on = _d(data.get("date"))
    freq = o.frequency or o.product.frequency
    o.first_due = o.first_due or due_date(o.disbursed_on, 1, freq)
    o.effective_rate = teg(o, o.disbursed_on)
    rows = _schedule_of(o)
    o.schedule.all().delete()
    Installment.objects.bulk_create([
        Installment(entity_id=o.entity_id, loan=o, n=n + 1, due_date=due_date(o.first_due, n, freq), principal=p,
                    interest=i) for n, (p, i) in enumerate(rows)])
    _pledge(o)
    net = o.amount - o.fees - o.insurance
    if data.get("savings_account_id"):
        acc = SavingsAccount.objects.select_for_update().get(pk=data["savings_account_id"], member=o.member)
        require(acc.status == "active", "RG37", _("The account is not active."), "savings_account_id")
        _move(acc, kind="disbursement", signed=net, actor=actor, date=o.disbursed_on, reference=o.number)
        o.disbursement_account = acc
    else:
        res = aml.check_operation(entity_id=o.entity_id, contact_id=o.member.contact_id,
                                  contact_name=str(o.member.contact), amount=net, currency="XAF", source=M)
        require(res["allowed"], "RG05", _("Operation blocked by the anti-money-laundering controls: %(r)s")
                % {"r": "; ".join(res["reasons"])})
        _cash(_cash_session(actor, o.entity_id), -net)
    for op, amt in (("disbursement", o.amount), ("loan_fee", o.fees), ("insurance", o.insurance)):
        post_ledger(entity_id=o.entity_id, operation=op, amount=amt, date=o.disbursed_on, ref=o.number,
                    label=f"{o.number} {o.member.contact}")


def days_past_due(o: Loan, on: dt.date | None = None) -> int:
    on = on or timezone.localdate()
    late = next((i for i in o.schedule.order_by("n") if i.due > 0 and i.due_date < on), None)
    return (on - late.due_date).days if late else 0


def outstanding(o: Loan) -> Decimal:
    s = o.schedule.aggregate(p=Sum("principal"), pp=Sum("paid_principal"))
    return (s["p"] or ZERO) - (s["pp"] or ZERO)


def penalty_of(o: Loan, inst: Installment, on: dt.date) -> Decimal:
    """RG14 late penalty still owed on one instalment: due × daily rate × days late − penalties paid."""
    late = max((on - inst.due_date).days, 0)
    if not late or inst.due <= 0:
        return ZERO
    return max(_r(inst.due * o.product.late_daily_rate / 100 * late) - inst.paid_penalty, ZERO)


def amount_due(o: Loan, on: dt.date | None = None) -> Decimal:
    """Instalments fallen due on `on` plus their penalties: what a standing order takes."""
    on = on or timezone.localdate()
    return sum((i.due + penalty_of(o, i, on) for i in o.schedule.filter(due_date__lte=on, paid_on__isnull=True)),
               ZERO)


def arrears(o: Loan, on: dt.date | None = None) -> Decimal:
    on = on or timezone.localdate()
    return sum((i.due for i in o.schedule.filter(due_date__lt=on)), ZERO)


@transaction.atomic
def repay(loan: Loan, actor, data) -> Repayment:
    """F07 repayment. RG14 allocation order (P08) over the oldest instalments; late penalties = due ×
    daily rate × days late; prepayment only if P09. On a written-off loan the amount is a recovery.
    Closes the loan when nothing remains."""
    if actor is not None:                       # None: standing order of the nightly task
        ensure_perm(actor, f"{M}.repay_loan", entity_id=loan.entity_id)
    o = Loan.objects.select_for_update().get(pk=loan.pk)
    on = _d(data.get("date"))
    amount = _dec(data["amount"])
    channel = data.get("channel") or "cash"
    require(amount > 0, "RG14", _("The amount must be positive."), "amount")
    session = _cash_session(actor, o.entity_id, channel)
    if channel == "savings" and not data.get("_no_savings_debit"):
        acc = SavingsAccount.objects.get(pk=data["savings_account_id"], member=o.member)
        post_savings(acc, kind="repayment", amount=amount, actor=actor, date=on, reference=o.number, check=False,
                     channel="savings")
    _cash(session, amount)
    if o.status == "written_off":                       # F15 recovery after write-off
        r = Repayment.objects.create(entity_id=o.entity_id, loan=o, date=on, amount=amount, kind="recovery",
                                     channel=channel, session=session, created_by=actor)
        Loan.objects.filter(pk=o.pk).update(recovered=F("recovered") + amount)
        post_ledger(entity_id=o.entity_id, operation="recovery", amount=amount, date=on, ref=f"P{r.pk}",
                    label=_("Recovery %(n)s") % {"n": o.number})
        emit("microfinance.loan.repaid", payload(r, actor, loan=o.number, amount=str(amount)))
        return r
    require(o.status == "disbursed", "RG14", _("Only a disbursed loan is repaid."))
    left, totals, alloc = amount, {"penalty": ZERO, "interest": ZERO, "principal": ZERO}, []
    order = str(_p("repayment.order", o.entity_id)).split(",")
    for inst in o.schedule.order_by("n"):
        if left <= 0:
            break
        if inst.due <= 0:
            continue
        if on < inst.due_date and alloc and not _p("repayment.allow_prepayment", o.entity_id):
            break
        parts = {"penalty": penalty_of(o, inst, on), "interest": inst.interest - inst.paid_interest,
                 "principal": inst.principal - inst.paid_principal}
        line = {"n": inst.n, "penalty": "0", "interest": "0", "principal": "0"}
        for key in order:
            take = min(left, parts[key])
            if take <= 0:
                continue
            left -= take
            totals[key] += take
            line[key] = str(take)
            setattr(inst, f"paid_{key}", getattr(inst, f"paid_{key}") + take)
        if inst.due <= 0:
            inst.paid_on = on
        inst.save()
        alloc.append(line)
    require(left <= 0, "RG14", _("%(l)s exceeds what may be paid now.") % {"l": left})
    kind = data.get("_kind") or "normal"
    r = Repayment.objects.create(entity_id=o.entity_id, loan=o, date=on, amount=amount, kind=kind,
                                 penalty=totals["penalty"], interest=totals["interest"],
                                 principal=totals["principal"], channel=channel, session=session, allocation=alloc,
                                 created_by=actor)
    for key, op in (("principal", "repayment_principal"), ("interest", "repayment_interest"),
                    ("penalty", "repayment_penalty")):
        post_ledger(entity_id=o.entity_id, operation=op, amount=totals[key], date=on, ref=f"P{r.pk}",
                    label=f"{o.number} {o.member.contact}")
    if outstanding(o) <= 0 and not o.schedule.filter(paid_on__isnull=True).exists():
        from .workflows import loan_flow
        loan_flow.run(o, "close", actor=actor)
    emit("microfinance.loan.repaid", payload(r, actor, loan=o.number, amount=str(amount)))
    return r


@transaction.atomic
def reverse_repayment(r: Repayment, actor, data) -> Repayment:
    """RG29 a repayment of the day is reversed once, with a reason, while the loan is still disbursed."""
    ensure_perm(actor, f"{M}.reverse_operation", entity_id=r.entity_id)
    reason = (data.get("reason") or "").strip()
    require(bool(reason), "RG29", _("Give the reason of the reversal."), "reason")
    require(r.kind == "normal" and r.reversal_of_id is None and not Repayment.objects.filter(reversal_of=r).exists(),
            "RG29", _("This repayment cannot be reversed."))
    require(not _p("reversal.same_day_only", r.entity_id) or r.date == timezone.localdate(), "RG29",
            _("Only an operation of the day is reversed."))
    o = Loan.objects.select_for_update().get(pk=r.loan_id)
    require(o.status == "disbursed", "RG29", _("The loan is no longer in progress."))
    for line in r.allocation:
        inst = o.schedule.get(n=line["n"])
        for key in ("penalty", "interest", "principal"):
            setattr(inst, f"paid_{key}", getattr(inst, f"paid_{key}") - Decimal(line[key]))
        inst.paid_on = None
        inst.save()
    if r.session_id:
        _cash(_cash_session(actor, r.entity_id), -r.amount)
    if r.channel == "savings":
        acc = o.member.savings.filter(transactions__reference=o.number, transactions__kind="repayment").first()
        if acc:
            _move(SavingsAccount.objects.select_for_update().get(pk=acc.pk), kind="reversal", signed=r.amount,
                  actor=actor, date=timezone.localdate(), reference=reason[:60])
    rev = Repayment.objects.create(entity_id=r.entity_id, loan=o, date=timezone.localdate(), amount=-r.amount,
                                   kind="reversal", penalty=-r.penalty, interest=-r.interest, principal=-r.principal,
                                   channel=r.channel, reversal_of=r, created_by=actor)
    audit.log(actor=actor, action="microfinance.reversal", obj=rev, data={"of": r.pk, "reason": reason})
    return rev


def effect_release(o: Loan, actor, data) -> None:
    """Repaid loan: pledged savings and guarantees are released."""
    _release_pledges(o)
    o.guarantees.filter(status="held").update(status="released", status_reason=_("Loan repaid"))


def effect_write_off(o: Loan, actor, data) -> None:
    """Written-off loan: pledges released (guarantees stay held to be realized), loss posted."""
    _release_pledges(o)
    post_ledger(entity_id=o.entity_id, operation="write_off", amount=outstanding(o), date=timezone.localdate(),
                ref=o.number, label=_("Write-off %(n)s") % {"n": o.number})


def effect_refused(o: Loan, actor, data) -> None:
    o.guarantees.filter(status="held").update(status="released", status_reason=o.status_reason[:200])


def guard_write_off(o: Loan, actor, data) -> None:
    """RG13 a loan is written off only from P10 days past due."""
    d = days_past_due(o)
    require(d >= int(_p("write_off.min_days", o.entity_id)), "RG13",
            _("Write-off allowed from %(n)s days past due.") % {"n": _p("write_off.min_days", o.entity_id)})


# ── SD09 Restructuring and recovery ─────────────────────────────────────────────────────────────
@transaction.atomic
def reschedule(o: Loan, actor, data) -> Rescheduling:
    """F12 / RG28 new schedule for what remains: paid instalments are kept, the unpaid interest already
    due is capitalized (P20) or added to the first new instalment; at most P21 restructurings."""
    ensure_perm(actor, f"{M}.reschedule_loan", entity_id=o.entity_id)
    o = Loan.objects.select_for_update().get(pk=o.pk)
    require(o.status == "disbursed", "RG28", _("Only a disbursed loan is restructured."))
    require(o.restructured_count < int(_p("reschedule.max_count", o.entity_id)), "RG28",
            _("Maximum number of restructurings reached."))
    reason = (data.get("reason") or "").strip()
    require(bool(reason), "RG28", _("Give the reason of the restructuring."), "reason")
    months = int(data["term_months"])
    require(1 <= months <= 120, "RG28", _("Invalid term."), "term_months")
    on = timezone.localdate()
    dpd = days_past_due(o, on)
    unpaid_interest = sum((i.interest - i.paid_interest for i in o.schedule.filter(due_date__lt=on)), ZERO)
    principal = outstanding(o)
    capitalize = bool(_p("reschedule.capitalize_interest", o.entity_id))
    base = principal + (unpaid_interest if capitalize else ZERO)
    for inst in o.schedule.filter(paid_on__isnull=True):
        if inst.paid_principal or inst.paid_interest:
            inst.principal, inst.interest, inst.paid_on = inst.paid_principal, inst.paid_interest, on
            inst.save()
        else:
            inst.delete()
    freq = o.frequency or o.product.frequency
    first = _d(data.get("first_due"), due_date(on, 1, freq))
    rows = build_schedule(amount=base, annual_rate=o.annual_rate, months=months, method=o.product.method,
                          frequency=freq)
    start = (o.schedule.order_by("-n").values_list("n", flat=True).first() or 0) + 1
    Installment.objects.bulk_create([
        Installment(entity_id=o.entity_id, loan=o, n=start + k, due_date=due_date(first, k, freq), principal=p,
                    interest=i + (unpaid_interest if k == 0 and not capitalize else ZERO))
        for k, (p, i) in enumerate(rows)])
    o.restructured_count += 1
    o.save(update_fields=["restructured_count"])
    r = Rescheduling.objects.create(entity_id=o.entity_id, loan=o, date=on, reason=reason, days_past_due=dpd,
                                    outstanding_principal=principal,
                                    capitalized_interest=unpaid_interest if capitalize else ZERO,
                                    new_term_months=months, first_due=first, created_by=actor)
    emit("microfinance.loan.rescheduled", payload(o, actor, days_past_due=dpd))
    return r


def validate_recovery(a: RecoveryAction) -> None:
    require(a.loan.status in ("disbursed", "written_off"), "RG14", _("The loan is not in recovery."), "loan")
    require(not a.promise_on or a.promise_on >= a.date, "RG14", _("The promise is after the action."), "promise_on")


# ── SD10 Provisions ─────────────────────────────────────────────────────────────────────────────
def validate_provision_run(r: ProvisionRun) -> None:
    if r.pk:
        return
    last = ProvisionRun.objects.filter(entity_id=r.entity_id, status="validated").order_by("-date").first()
    require(last is None or r.date > last.date, "RG30", _("A later closing is already validated."), "date")


@transaction.atomic
def compute_provisions(r: ProvisionRun, actor=None, data=None) -> dict:
    """F16 classify every disbursed loan with the pack scale (restructured loans flagged) and compute the
    provisions required and the change against the last validated closing."""
    if actor is not None:
        ensure_perm(actor, f"{M}.validate_provisions", entity_id=r.entity_id)
    r = ProvisionRun.objects.select_for_update().get(pk=r.pk)
    require(r.status == "draft", "RG30", _("This closing is validated."))
    r.lines.all().delete()
    lines, pairs = [], []
    for o in Loan.objects.filter(entity_id=r.entity_id, status="disbursed"):
        d, out = days_past_due(o, r.date), outstanding(o)
        cls = prudential.classify_loan(entity_id=r.entity_id, days_past_due=d, outstanding=out)
        lines.append(ProvisionLine(entity_id=r.entity_id, run=r, loan=o, days_past_due=d, loan_class=cls["class"],
                                   restructured=o.restructured_count > 0, outstanding=out, rate=cls["rate"],
                                   provision=cls["provision"]))
        pairs.append((d, out))
    ProvisionLine.objects.bulk_create(lines)
    par = prudential.portfolio_at_risk(entity_id=r.entity_id, loans=pairs)
    last = ProvisionRun.objects.filter(entity_id=r.entity_id, status="validated", date__lt=r.date).order_by(
        "-date").first()
    r.outstanding, r.at_risk = par["outstanding"], par["at_risk"]
    r.provisions = sum((x.provision for x in lines), ZERO)
    r.previous = last.provisions if last else ZERO
    r.change = r.provisions - r.previous
    r.save()
    return {"loans": len(lines), "provisions": r.provisions, "change": r.change, "par": par["rate"]}


def guard_validate_provisions(r: ProvisionRun, actor, data) -> None:
    """RG30 a closing is validated once, after its computation; the change is posted (charge or reversal)."""
    require(r.lines.exists() or not Loan.objects.filter(entity_id=r.entity_id, status="disbursed").exists(), "RG30",
            _("Compute the closing first."))
    later = ProvisionRun.objects.filter(entity_id=r.entity_id, status="validated", date__gte=r.date).exists()
    require(not later, "RG30", _("A later closing is already validated."))
    if r.change:
        post_ledger(entity_id=r.entity_id, operation="provision_charge" if r.change > 0 else "provision_reversal",
                    amount=abs(r.change), date=r.date, ref=f"PR{r.pk}", label=_("Provisions at %(d)s") % {"d": r.date})


# ── SD12 Nightly processing ─────────────────────────────────────────────────────────────────────
@transaction.atomic
def run_standing_orders(*, entity_id: int, on: dt.date) -> int:
    """RG32 each active standing order pays the instalments due from the available savings, never below
    the minimum balance plus the pledged amount. Run by the nightly task: rights were checked when the
    order was created."""
    n = 0
    for so in StandingOrder.objects.filter(entity_id=entity_id, status="active", loan__status="disbursed"):
        o = so.loan
        due = amount_due(o, on)
        acc = SavingsAccount.objects.select_related("product").get(pk=so.account_id)
        take = _r(min(due, acc.balance - acc.pledged - acc.product.min_balance))
        if take <= 0 or acc.status != "active":
            continue
        repay(o, None, {"amount": take, "channel": "savings", "savings_account_id": acc.pk, "date": on})
        StandingOrder.objects.filter(pk=so.pk).update(last_run=on)
        n += 1
    return n


def mark_dormant(*, entity_id: int, on: dt.date) -> int:
    """RG21 an account without customer operation for P13 months becomes dormant."""
    months = int(_p("savings.dormant_months", entity_id))
    if not months:
        return 0
    limit = add_months(on, -months)
    qs = SavingsAccount.objects.filter(entity_id=entity_id, status="active", last_activity__lt=limit,
                                       product__kind="demand")
    ids = list(qs.values_list("pk", flat=True))
    qs.update(status="dormant", status_reason=_("No customer operation since %(d)s") % {"d": limit})
    for pk in ids:
        emit("microfinance.savings.dormant", {"id": pk, "entity_id": entity_id})
    return len(ids)


def renew_term_deposits(*, entity_id: int, on: dt.date) -> int:
    """RG33 at maturity a renewable term deposit starts a new term; otherwise it becomes withdrawable."""
    n = 0
    for a in SavingsAccount.objects.filter(entity_id=entity_id, status="active", product__kind="term",
                                           product__auto_renew=True, maturity__lte=on).select_related("product"):
        a.maturity = add_months(a.maturity, a.product.term_months)
        a.save(update_fields=["maturity"])
        n += 1
    return n


def check_promises(*, entity_id: int, on: dt.date) -> int:
    """Promises whose date passed are marked kept or broken (paid between the action and the promise)."""
    n = 0
    for a in RecoveryAction.objects.filter(entity_id=entity_id, promise_on__lt=on, promise_kept__isnull=True):
        paid = a.loan.repayments.filter(date__gte=a.date, date__lte=a.promise_on).exclude(kind="reversal").aggregate(
            s=Sum("amount"))["s"] or ZERO
        a.promise_kept = paid >= a.promise_amount
        a.save(update_fields=["promise_kept"])
        n += 1
    return n


def daily(*, entity_id: int, on: dt.date | None = None) -> dict:
    on = on or timezone.localdate()
    out = {"dormant": mark_dormant(entity_id=entity_id, on=on),
           "renewed": renew_term_deposits(entity_id=entity_id, on=on),
           "standing_orders": run_standing_orders(entity_id=entity_id, on=on),
           "promises": check_promises(entity_id=entity_id, on=on)}
    for o in Loan.objects.filter(entity_id=entity_id, status="disbursed"):
        d = days_past_due(o, on)
        if d in (1, 30, 90):
            emit("microfinance.loan.overdue", payload(o, None, days_past_due=d))
    return out


def reactivate(a: SavingsAccount, actor, data) -> None:
    a.last_activity = timezone.localdate()


# ── SD11 Reports ────────────────────────────────────────────────────────────────────────────────
BUCKETS = [(0, 0, "current"), (1, 30, "1-30"), (31, 60, "31-60"), (61, 90, "61-90"), (91, 180, "91-180"),
           (181, 360, "181-360"), (361, None, "360+")]


def _loans(entity_id: int, branch_id=None):
    qs = Loan.objects.filter(entity_id=entity_id, status="disbursed").select_related(
        "member__contact", "product", "branch")
    return qs.filter(branch_id=branch_id) if branch_id else qs


def portfolio(*, entity_id: int, on: dt.date | None = None, branch_id=None) -> dict:
    """R01 portfolio: outstanding, PAR (pack), class and provision per loan (pack)."""
    rows, pairs = [], []
    for o in _loans(entity_id, branch_id):
        d, out = days_past_due(o, on), outstanding(o)
        cls = prudential.classify_loan(entity_id=entity_id, days_past_due=d, outstanding=out)
        rows.append({"loan": o.number, "member": str(o.member.contact), "days_past_due": d, "outstanding": out,
                     "class": cls["class"], "provision": cls["provision"], "restructured": o.restructured_count > 0})
        pairs.append((d, out))
    par = prudential.portfolio_at_risk(entity_id=entity_id, loans=pairs)
    return {"par": par, "provisions": sum((r["provision"] for r in rows), ZERO), "loans": rows}


def aging(*, entity_id: int, on: dt.date | None = None, branch_id=None, by: str = "branch") -> list[dict]:
    """R03 portfolio aging by branch, officer or product: outstanding per bucket of days past due."""
    groups: dict[str, dict] = {}
    for o in _loans(entity_id, branch_id):
        key = {"branch": str(o.branch or "—"), "product": str(o.product), "officer": str(o.officer or "—")}[by]
        g = groups.setdefault(key, {by: key, "loans": 0, "outstanding": ZERO, "restructured": ZERO,
                                    **{b[2]: ZERO for b in BUCKETS}})
        d, out = days_past_due(o, on), outstanding(o)
        bucket = next(b[2] for b in BUCKETS if d >= b[0] and (b[1] is None or d <= b[1]))
        g[bucket] += out
        g["loans"] += 1
        g["outstanding"] += out
        if o.restructured_count:
            g["restructured"] += out
    for g in groups.values():
        late = g["outstanding"] - g["current"] - g["1-30"]
        g["par30"] = (late / g["outstanding"] * 100).quantize(Decimal("0.01")) if g["outstanding"] else ZERO
    return sorted(groups.values(), key=lambda g: g[by])


def cash_report(*, entity_id: int, start: dt.date, end: dt.date) -> list[dict]:
    """R04 cash sessions of the period with their difference."""
    return [{"desk": str(s.desk), "date": s.date, "teller": str(s.teller), "opening": s.opening_cash,
             "in": s.cash_in, "out": s.cash_out, "counted": s.counted_cash, "difference": s.difference,
             "status": s.status}
            for s in CashSession.objects.filter(entity_id=entity_id, date__range=(start, end)).select_related(
                "desk", "teller").order_by("date", "desk__name")]


def deposits(*, entity_id: int) -> list[dict]:
    """R05 savings by product: accounts, balance, pledged, dormant."""
    out = []
    for a in SavingsAccount.objects.filter(entity_id=entity_id).exclude(status="closed").values(
            "product__name").annotate(balance=Sum("balance"), pledged=Sum("pledged")).order_by("product__name"):
        qs = SavingsAccount.objects.filter(entity_id=entity_id, product__name=a["product__name"]).exclude(
            status="closed")
        out.append({"product": a["product__name"], "accounts": qs.count(), "balance": a["balance"],
                    "pledged": a["pledged"], "dormant": qs.filter(status="dormant").count()})
    return out


def disbursements(*, entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R06 disbursements of the period by product, sector and gender of the borrower."""
    qs = Loan.objects.filter(entity_id=entity_id, disbursed_on__range=(start, end)).select_related(
        "product", "member__sector")
    out: dict[str, dict] = {"product": {}, "sector": {}, "gender": {}}
    for o in qs:
        for axis, key in (("product", str(o.product)), ("sector", str(o.member.sector or "—")),
                          ("gender", o.member.get_gender_display() or "—")):
            row = out[axis].setdefault(key, {"count": 0, "amount": ZERO})
            row["count"] += 1
            row["amount"] += o.amount
    return {"count": qs.count(), "amount": qs.aggregate(s=Sum("amount"))["s"] or ZERO, **out}


def recovery(*, entity_id: int, on: dt.date | None = None) -> list[dict]:
    """R07 loans in arrears with the last recovery action and broken promises."""
    rows = []
    for o in _loans(entity_id):
        d = days_past_due(o, on)
        if not d:
            continue
        last = o.recovery_actions.first()
        rows.append({"loan": o.number, "member": str(o.member.contact), "officer": str(o.officer or "—"),
                     "days_past_due": d, "arrears": arrears(o, on), "outstanding": outstanding(o),
                     "last_action": last.get_kind_display() if last else None,
                     "last_action_on": last.date if last else None,
                     "broken_promises": o.recovery_actions.filter(promise_kept=False).count()})
    return sorted(rows, key=lambda r: -r["days_past_due"])


def concentration(*, entity_id: int, top: int = 20) -> list[dict]:
    """R08 largest exposures per member."""
    by: dict[int, dict] = {}
    for o in _loans(entity_id):
        row = by.setdefault(o.member_id, {"member": str(o.member), "loans": 0, "outstanding": ZERO})
        row["loans"] += 1
        row["outstanding"] += outstanding(o)
    total = sum((r["outstanding"] for r in by.values()), ZERO)
    rows = sorted(by.values(), key=lambda r: -r["outstanding"])[:top]
    for r in rows:
        r["share"] = (r["outstanding"] / total * 100).quantize(Decimal("0.01")) if total else ZERO
    return rows


def insiders(*, entity_id: int) -> list[dict]:
    """R09 loans to directors, officers and staff."""
    return [{"loan": o.number, "member": str(o.member), "amount": o.amount, "status": o.status,
             "outstanding": outstanding(o) if o.status == "disbursed" else ZERO,
             "committee": str(o.committee_decision.session) if o.committee_decision_id else None}
            for o in Loan.objects.filter(entity_id=entity_id, member__is_insider=True).exclude(
                status__in=["rejected", "cancelled"]).select_related("member__contact", "committee_decision__session")]


def regulatory(*, entity_id: int, on: dt.date | None = None) -> dict:
    """R10 periodic statement: members by gender and kind, savings, credit, PAR, provisions, write-offs."""
    on = on or timezone.localdate()
    members = Member.objects.filter(entity_id=entity_id, status="active")
    p = portfolio(entity_id=entity_id, on=on)
    return {"date": on,
            "members": {"total": members.count(), "women": members.filter(gender="f").count(),
                        "men": members.filter(gender="m").count(), "groups": members.filter(kind="group").count(),
                        "companies": members.filter(kind="company").count()},
            "share_capital": members.aggregate(s=Sum("share_capital"))["s"] or ZERO,
            "savings": SavingsAccount.objects.filter(entity_id=entity_id).exclude(status="closed").aggregate(
                s=Sum("balance"))["s"] or ZERO,
            "loans": len(p["loans"]), "outstanding": p["par"]["outstanding"], "par": p["par"],
            "provisions": p["provisions"],
            "restructured": sum((r["outstanding"] for r in p["loans"] if r["restructured"]), ZERO),
            "written_off_year": Loan.objects.filter(entity_id=entity_id, status="written_off",
                                                    updated_at__year=on.year).count(),
            "insider_loans": len([x for x in insiders(entity_id=entity_id) if x["status"] == "disbursed"])}


def member_position(m: Member, actor=None, data=None) -> dict:
    """R02 member statement: shares, savings, pledged, loans outstanding, guarantees given."""
    return {"member": m.number, "status": m.status, "share_capital": m.share_capital,
            "savings": sum((a.balance for a in m.savings.exclude(status="closed")), ZERO),
            "pledged": sum((a.pledged for a in m.savings.all()), ZERO),
            "loans": [{"number": o.number, "status": o.status, "outstanding": outstanding(o),
                       "days_past_due": days_past_due(o)} for o in m.loans.filter(status="disbursed")],
            "guarantees_given": Guarantee.objects.filter(entity_id=m.entity_id, guarantor_id=m.contact_id,
                                                         status="held").count()}


def schedule_view(o: Loan, actor=None, data=None) -> dict:
    """Offer to the borrower before signature (client protection): schedule, total cost and TEG."""
    if o.status in ("draft", "submitted", "approved") or not o.schedule.exists():
        freq = o.frequency or o.product.frequency
        first = o.first_due or due_date(timezone.localdate(), 1, freq)
        rows = [{"n": n + 1, "due_date": due_date(first, n, freq), "principal": p, "interest": i}
                for n, (p, i) in enumerate(_schedule_of(o))]
        return {"teg": teg(o, timezone.localdate()), "fees": o.fees, "insurance": o.insurance,
                "total_interest": sum((r["interest"] for r in rows), ZERO), "rows": rows}
    return {"teg": o.effective_rate, "fees": o.fees, "insurance": o.insurance,
            "rows": [{"n": i.n, "due_date": i.due_date, "principal": i.principal, "interest": i.interest,
                      "paid": i.paid_principal + i.paid_interest, "penalties": i.paid_penalty, "left": i.due}
                     for i in o.schedule.all()]}


def _period(data) -> tuple[dt.date, dt.date]:
    end = _d((data or {}).get("end_on"))
    return _d((data or {}).get("start_on"), end.replace(day=1)), end


def branch_portfolio(b, actor, data=None):
    ensure_perm(actor, f"{M}.view_reports", entity_id=b.entity_id)
    return portfolio(entity_id=b.entity_id, branch_id=b.pk)


def branch_aging(b, actor, data=None):
    ensure_perm(actor, f"{M}.view_reports", entity_id=b.entity_id)
    return aging(entity_id=b.entity_id, branch_id=b.pk, by="officer")


REPORTS = {
    "R01": lambda e, d: portfolio(entity_id=e),
    "R03": lambda e, d: aging(entity_id=e, by=(d or {}).get("by") or "branch"),
    "R04": lambda e, d: cash_report(entity_id=e, start=_period(d)[0], end=_period(d)[1]),
    "R05": lambda e, d: deposits(entity_id=e),
    "R06": lambda e, d: disbursements(entity_id=e, start=_period(d)[0], end=_period(d)[1]),
    "R07": lambda e, d: recovery(entity_id=e),
    "R08": lambda e, d: concentration(entity_id=e),
    "R09": lambda e, d: insiders(entity_id=e),
    "R10": lambda e, d: regulatory(entity_id=e),
}


def run_report(code: str, *, entity_id: int, actor, data: dict | None = None):
    ensure_perm(actor, f"{M}.view_reports", entity_id=entity_id)
    require(code in REPORTS, "R", _("Unknown report."))
    return REPORTS[code](entity_id, data)
