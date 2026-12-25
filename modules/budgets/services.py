"""Services of module 29 (docs/SPEC.md). Public interface: `check_available`, `commit`, `release`, `consume`.

RG01 lines are edited only while the budget is a draft; a line code is unique in its budget;
RG02 draft → submitted → voted (in force) or rejected; the submitter does not vote (SoD1); one budget in force per
     year: an amending budget replaces the one it amends (superseded), its open commitments follow by line code;
RG03 credit of a line = voted amount + transfers received − transfers given;
     available = credit − open commitments − actual (posted entries, or analytic lines when the line has a section);
RG04 a commitment above the available credit is refused (P01 = block), flagged (warn) or accepted (none);
RG05 crossing P02 % of a line's credit (commitments + actual) publishes budget.threshold_reached once;
RG06 a credit transfer moves credit between two expense lines of the budget in force; the requester does not
     approve it (SoD2); it cannot exceed the available credit of the source nor, in total, P03 % of its voted amount;
RG07 a commitment is settled (consumed: the expense is in the books) or released with a reason; never deleted.
"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.errors import InvalidTransition
from omni.core.models import Entity
from omni.core.permissions import PermissionDenied, ensure_perm, has_perm

from . import events, interop
from . import permissions as P
from . import settings as S
from .models import Budget, BudgetLine, Commitment, CreditTransfer

ZERO = Decimal(0)
HUNDRED = Decimal(100)


def can(actor, entity_id: int) -> list[str]:
    return [p for p in P.ALL if has_perm(actor, p, entity_id=entity_id)]


def _invalid(field: str, message: str) -> ValidationError:
    return ValidationError({field: [message]})


def _money(value, field: str = "amount", positive: bool = True) -> Decimal:
    try:
        v = Decimal(str(value).replace(" ", "").replace(",", ".").strip())
    except (InvalidOperation, AttributeError):
        raise _invalid(field, _("Enter an amount.")) from None
    if v < 0 or (positive and v == 0):
        raise _invalid(field, _("The amount must be positive."))
    return v


# ---- F01 Budgets ---------------------------------------------------------------------------------------------
@transaction.atomic
def create_budget(*, actor, entity_id: int, name: str, year: int, start: dt.date | None = None,
                  end: dt.date | None = None) -> Budget:
    ensure_perm(actor, P.PREPARE, entity_id=entity_id)
    if not name.strip():
        raise _invalid("name", _("Give the budget a name."))
    start, end = start or dt.date(year, 1, 1), end or dt.date(year, 12, 31)
    if end < start:
        raise _invalid("end", _("The end date is before the start date."))
    currency = Entity.objects.filter(pk=entity_id).values_list("currency", flat=True).first() or ""
    b = Budget.objects.create(entity_id=entity_id, name=name.strip(), year=year, start=start, end=end,
                              currency=currency, created_by=actor, updated_by=actor)
    audit.log(actor=actor, action="budgets.created", obj=b, entity_id=entity_id)
    return b


def _draft(budget: Budget) -> None:
    budget.refresh_from_db(fields=["status"])
    if budget.status != Budget.Status.DRAFT:
        raise InvalidTransition(budget.status, "edit")


@transaction.atomic
def save_line(*, actor, budget: Budget, code: str, label: str, account_prefix: str, amount, kind: str = "expense",
              section_code: str = "", note: str = "", line: BudgetLine | None = None) -> BudgetLine:
    """F02 — RG01."""
    ensure_perm(actor, P.PREPARE, entity_id=budget.entity_id)
    _draft(budget)
    code, prefix = code.strip(), account_prefix.strip()
    if not code or not label.strip():
        raise _invalid("code", _("Give the line a code and a label."))
    if not prefix:
        raise _invalid("account_prefix", _("Give the start of the account numbers (for example 62)."))
    if kind not in BudgetLine.Kind.values:
        raise _invalid("kind", _("Choose expense or income."))
    if BudgetLine.objects.filter(budget=budget, code=code).exclude(pk=getattr(line, "pk", None)).exists():
        raise _invalid("code", _("This code is already used in the budget."))
    line = line or BudgetLine(entity_id=budget.entity_id, budget=budget, created_by=actor)
    line.code, line.label, line.account_prefix, line.kind = code, label.strip(), prefix, kind
    line.section_code, line.note, line.amount = section_code.strip(), note.strip(), _money(amount, positive=False)
    line.updated_by = actor
    line.save()
    return line


@transaction.atomic
def delete_line(*, actor, line: BudgetLine) -> None:
    ensure_perm(actor, P.PREPARE, entity_id=line.entity_id)
    _draft(line.budget)
    line.delete()


@transaction.atomic
def submit(*, actor, budget: Budget) -> Budget:
    ensure_perm(actor, P.PREPARE, entity_id=budget.entity_id)
    budget = Budget.objects.select_for_update().get(pk=budget.pk)
    if budget.status != Budget.Status.DRAFT:
        raise InvalidTransition(budget.status, "submit")
    if not budget.lines.exists():
        raise _invalid("lines", _("Add at least one line before submitting."))
    budget.status, budget.submitted_at, budget.submitted_by = Budget.Status.SUBMITTED, timezone.now(), actor
    budget.save()
    audit.log(actor=actor, action="budgets.submitted", obj=budget, entity_id=budget.entity_id)
    events.emit(events.SUBMITTED, entity_id=budget.entity_id, budget_id=str(budget.pk), name=budget.name)
    return budget


@transaction.atomic
def vote(*, actor, budget: Budget, approve: bool, voted_on: dt.date | None = None, reference: str = "",
         note: str = "") -> Budget:
    """F03 — RG02, SoD1."""
    ensure_perm(actor, P.VOTE, entity_id=budget.entity_id)
    budget = Budget.objects.select_for_update().get(pk=budget.pk)
    if budget.status != Budget.Status.SUBMITTED:
        raise InvalidTransition(budget.status, "vote")
    if budget.submitted_by_id == getattr(actor, "pk", None):
        raise PermissionDenied("budgets.vote_own_budget")
    if not approve:
        if not note.strip():
            raise _invalid("note", _("Give the reason of the rejection."))
        budget.status, budget.decision_note = Budget.Status.REJECTED, note.strip()
        budget.save()
        audit.log(actor=actor, action="budgets.rejected", obj=budget, entity_id=budget.entity_id)
        return budget
    in_force = Budget.objects.filter(entity_id=budget.entity_id, year=budget.year, status=Budget.Status.VOTED)
    if budget.amends_id:
        in_force = in_force.exclude(pk=budget.amends_id)
    if in_force.exists():
        raise _invalid("status", _("A budget is already in force for this year: prepare an amending budget."))
    budget.status, budget.voted_on, budget.voted_by = Budget.Status.VOTED, voted_on or timezone.localdate(), actor
    budget.vote_reference, budget.decision_note = reference.strip(), note.strip()
    budget.save()
    if budget.amends_id:                                                          # the amended budget is replaced
        old = Budget.objects.select_for_update().get(pk=budget.amends_id)
        old.status = Budget.Status.SUPERSEDED
        old.save(update_fields=["status", "updated_at"])
        new_lines = {ln.code: ln for ln in budget.lines.all()}
        for c in Commitment.objects.filter(line__budget=old, state=Commitment.State.OPEN).select_related("line"):
            target = new_lines.get(c.line.code)
            if target is not None:
                c.line = target
                c.save(update_fields=["line", "updated_at"])
    audit.log(actor=actor, action="budgets.voted", obj=budget, entity_id=budget.entity_id,
              data={"reference": budget.vote_reference})
    events.emit(events.VOTED, entity_id=budget.entity_id, budget_id=str(budget.pk), year=budget.year,
                kind=budget.kind)
    return budget


@transaction.atomic
def create_amendment(*, actor, budget: Budget, name: str = "") -> Budget:
    """F04 — copy of the budget in force; each line starts from its current credit (RG03)."""
    ensure_perm(actor, P.PREPARE, entity_id=budget.entity_id)
    budget = Budget.objects.select_for_update().get(pk=budget.pk)
    if budget.status != Budget.Status.VOTED:
        raise InvalidTransition(budget.status, "amend")
    if budget.amendments.filter(status__in=[Budget.Status.DRAFT, Budget.Status.SUBMITTED]).exists():
        raise _invalid("status", _("An amending budget is already being prepared."))
    new = Budget.objects.create(
        entity_id=budget.entity_id, name=name.strip() or _("Amending budget %(year)s") % {"year": budget.year},
        year=budget.year, start=budget.start, end=budget.end, kind=Budget.Kind.AMENDING, amends=budget,
        currency=budget.currency, created_by=actor, updated_by=actor)
    BudgetLine.objects.bulk_create([BudgetLine(
        entity_id=budget.entity_id, budget=new, code=ln.code, label=ln.label, kind=ln.kind,
        account_prefix=ln.account_prefix, section_code=ln.section_code, amount=credit(ln), note=ln.note,
        created_by=actor, updated_by=actor) for ln in budget.lines.all()])
    audit.log(actor=actor, action="budgets.amendment_created", obj=new, entity_id=budget.entity_id)
    return new


@transaction.atomic
def close_budget(*, actor, budget: Budget) -> Budget:
    ensure_perm(actor, P.ADMIN, entity_id=budget.entity_id)
    budget = Budget.objects.select_for_update().get(pk=budget.pk)
    if budget.status != Budget.Status.VOTED:
        raise InvalidTransition(budget.status, "close")
    budget.status = Budget.Status.CLOSED
    budget.save(update_fields=["status", "updated_at"])
    Commitment.objects.filter(line__budget=budget, state=Commitment.State.OPEN).update(
        state=Commitment.State.RELEASED, closed_reason=_("Budget closed"))
    audit.log(actor=actor, action="budgets.closed", obj=budget, entity_id=budget.entity_id)
    return budget


# ---- Execution (RG03) ----------------------------------------------------------------------------------------
def credit(line: BudgetLine) -> Decimal:
    done = CreditTransfer.State.DONE
    tin = line.transfers_in.filter(state=done).aggregate(s=Sum("amount"))["s"] or ZERO
    tout = line.transfers_out.filter(state=done).aggregate(s=Sum("amount"))["s"] or ZERO
    return line.amount + tin - tout


def committed(line: BudgetLine) -> Decimal:
    return line.commitments.filter(state=Commitment.State.OPEN).aggregate(s=Sum("amount"))["s"] or ZERO


def actual(line: BudgetLine) -> Decimal:
    b = line.budget
    value = interop.actual(line.entity_id, line.account_prefix, b.start, b.end, line.section_code)
    return value if line.kind == BudgetLine.Kind.EXPENSE else -value


def execution(line: BudgetLine) -> dict:
    c, eng, act = credit(line), committed(line), actual(line)
    available = c - eng - act if line.kind == BudgetLine.Kind.EXPENSE else ZERO
    used = eng + act
    rate = (used / c * HUNDRED).quantize(Decimal("0.1")) if c else ZERO
    return {"voted": line.amount, "credit": c, "committed": eng, "actual": act, "available": available,
            "rate": rate}


def _in_force(entity_id: int, on: dt.date) -> Budget | None:
    return Budget.objects.filter(entity_id=entity_id, status=Budget.Status.VOTED, start__lte=on,
                                 end__gte=on).first()


def line_for(entity_id: int, account_code: str, on: dt.date, section_code: str = "") -> BudgetLine | None:
    budget = _in_force(entity_id, on)
    if budget is None:
        return None
    lines = [ln for ln in budget.lines.filter(kind=BudgetLine.Kind.EXPENSE)
             if account_code.startswith(ln.account_prefix) and (not ln.section_code or ln.section_code == section_code)]
    lines.sort(key=lambda ln: (-len(ln.account_prefix), not ln.section_code))
    return lines[0] if lines else None


def check_available(entity_id: int, account_code: str, amount, on: dt.date, section_code: str = "") -> dict:
    """Public interface — is there credit for this expense? Nothing is saved."""
    line = line_for(entity_id, account_code, on, section_code)
    if line is None:
        return {"line": None, "available": None, "ok": S.control_mode(entity_id) != "block", "mode":
                S.control_mode(entity_id)}
    available = execution(line)["available"]
    amount = _money(amount)
    return {"line": line.code, "line_id": str(line.pk), "available": str(available), "ok": amount <= available or
            S.control_mode(entity_id) != "block", "over": amount > available, "mode": S.control_mode(entity_id)}


def _alert(line: BudgetLine, before: Decimal) -> None:
    """RG05 — publish once, when the consumption crosses P02."""
    ex = execution(line)
    threshold = Decimal(S.alert_threshold(line.entity_id))
    if ex["credit"] and before < threshold <= ex["rate"]:
        events.emit(events.THRESHOLD, entity_id=line.entity_id, budget_id=str(line.budget_id), line=line.code,
                    rate=str(ex["rate"]), threshold=str(threshold))


# ---- F05 Commitments -----------------------------------------------------------------------------------------
@transaction.atomic
def commit(*, actor, line: BudgetLine, amount, label: str, date: dt.date | None = None, reference: str = "",
           supplier: str = "", source: str = "", source_ref: str = "") -> Commitment:
    """Public interface — reserve credit (RG04). Idempotent on (source, source_ref)."""
    if actor is not None:
        ensure_perm(actor, P.COMMIT, entity_id=line.entity_id)
    if source and source_ref:
        existing = Commitment.objects.filter(entity_id=line.entity_id, source=source, source_ref=source_ref).first()
        if existing is not None:
            return existing
    line = BudgetLine.objects.select_for_update().select_related("budget").get(pk=line.pk)
    if line.budget.status != Budget.Status.VOTED:
        raise _invalid("line", _("Commit only on the budget in force."))
    if line.kind != BudgetLine.Kind.EXPENSE:
        raise _invalid("line", _("Commit only on an expense line."))
    date = date or timezone.localdate()
    if not line.budget.start <= date <= line.budget.end:
        raise _invalid("date", _("The date is outside the budget period."))
    if not label.strip():
        raise _invalid("label", _("Describe the commitment."))
    amount = _money(amount)
    ex = execution(line)
    over = amount > ex["available"]
    if over and S.control_mode(line.entity_id) == "block":
        raise _invalid("amount", _("Credit available on %(line)s: %(available)s.") % {
            "line": line.code, "available": ex["available"]})
    c = Commitment.objects.create(
        entity_id=line.entity_id, line=line, date=date, amount=amount, label=label.strip(), reference=reference,
        supplier=supplier, source=source, source_ref=source_ref,
        over_budget=over and S.control_mode(line.entity_id) == "warn", created_by=actor, updated_by=actor)
    audit.log(actor=actor, action="budgets.committed", obj=c, entity_id=line.entity_id,
              data={"line": line.code, "amount": str(amount), "over": over})
    events.emit(events.COMMITTED, entity_id=line.entity_id, commitment_id=str(c.pk), line=line.code,
                amount=str(amount), over_budget=c.over_budget)
    _alert(line, ex["rate"])
    return c


def _close_commitment(actor, commitment: Commitment, state: str, reason: str = "") -> Commitment:
    if actor is not None:
        ensure_perm(actor, P.COMMIT, entity_id=commitment.entity_id)
    c = Commitment.objects.select_for_update().get(pk=commitment.pk)
    if c.state != Commitment.State.OPEN:
        raise InvalidTransition(c.state, state)
    c.state, c.closed_reason, c.updated_by = state, reason.strip(), actor
    c.save(update_fields=["state", "closed_reason", "updated_by", "updated_at"])
    audit.log(actor=actor, action=f"budgets.commitment_{state}", obj=c, entity_id=c.entity_id)
    return c


@transaction.atomic
def consume(*, actor, commitment: Commitment) -> Commitment:
    """Public interface — the expense is now in the books (RG07)."""
    return _close_commitment(actor, commitment, Commitment.State.CONSUMED)


@transaction.atomic
def release(*, actor, commitment: Commitment, reason: str) -> Commitment:
    """Public interface — give the credit back, with a reason (RG07)."""
    if not reason.strip():
        raise _invalid("reason", _("Give the reason."))
    return _close_commitment(actor, commitment, Commitment.State.RELEASED, reason)


# ---- F06 Credit transfers ------------------------------------------------------------------------------------
@transaction.atomic
def request_transfer(*, actor, source: BudgetLine, target: BudgetLine, amount, reason: str) -> CreditTransfer:
    ensure_perm(actor, P.TRANSFER, entity_id=source.entity_id)
    budget = Budget.objects.get(pk=source.budget_id)
    if budget.status != Budget.Status.VOTED or target.budget_id != budget.pk or source.pk == target.pk:
        raise _invalid("target", _("Choose two different lines of the budget in force."))
    if BudgetLine.Kind.INCOME in (source.kind, target.kind):
        raise _invalid("target", _("Credit transfers are between expense lines."))
    if not reason.strip():
        raise _invalid("reason", _("Give the reason."))
    amount = _money(amount)
    _check_transfer(source, amount)
    t = CreditTransfer.objects.create(entity_id=source.entity_id, budget=budget, source=source, target=target,
                                      amount=amount, reason=reason.strip(), created_by=actor, updated_by=actor)
    audit.log(actor=actor, action="budgets.transfer_requested", obj=t, entity_id=source.entity_id)
    return t


def _check_transfer(source: BudgetLine, amount: Decimal) -> None:
    if amount > execution(source)["available"]:
        raise _invalid("amount", _("The source line does not have this much credit available."))
    given = source.transfers_out.filter(state=CreditTransfer.State.DONE).aggregate(s=Sum("amount"))["s"] or ZERO
    limit = source.amount * Decimal(S.transfer_max_percent(source.entity_id)) / HUNDRED
    if given + amount > limit:
        raise _invalid("amount", _("Above %(pct)s %% of the voted credit, a new vote is needed (amending budget).")
                       % {"pct": S.transfer_max_percent(source.entity_id)})


@transaction.atomic
def decide_transfer(*, actor, transfer: CreditTransfer, approve: bool, note: str = "") -> CreditTransfer:
    """RG06, SoD2."""
    ensure_perm(actor, P.VOTE, entity_id=transfer.entity_id)
    t = CreditTransfer.objects.select_for_update().select_related("source", "target").get(pk=transfer.pk)
    if t.state != CreditTransfer.State.PENDING:
        raise InvalidTransition(t.state, "decide")
    if t.created_by_id == getattr(actor, "pk", None):
        raise PermissionDenied("budgets.approve_own_transfer")
    if approve:
        _check_transfer(t.source, t.amount)                       # still possible at decision time
    elif not note.strip():
        raise _invalid("note", _("Give the reason of the rejection."))
    t.state = CreditTransfer.State.DONE if approve else CreditTransfer.State.REJECTED
    t.decided_by, t.decided_at, t.decision_note = actor, timezone.now(), note.strip()
    t.save()
    audit.log(actor=actor, action="budgets.transfer_" + ("done" if approve else "rejected"), obj=t,
              entity_id=t.entity_id)
    if approve:
        events.emit(events.TRANSFERRED, entity_id=t.entity_id, budget_id=str(t.budget_id), source=t.source.code,
                    target=t.target.code, amount=str(t.amount))
    return t
