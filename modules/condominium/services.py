"""Rules of module 100 (RG01–RG10)."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import assign_number, bill, require

from .models import AllocationKey, Assembly, Budget, CallShare, Expense, FundCall, KeyShare, Lot, Resolution, Vote

M = "condominium"
CENT = Decimal("0.01")
ZERO = Decimal("0")


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def key_shares(key: AllocationKey) -> dict[int, int]:
    """RG01 a general key uses the lots' general shares; another key its own shares."""
    if key.is_general:
        return dict(key.condominium.lots.filter(archived_at__isnull=True).values_list("id", "shares"))
    return dict(KeyShare.objects.filter(key=key).values_list("lot_id", "shares"))


def allocate(amount: Decimal, shares: dict[int, int]) -> dict[int, Decimal]:
    """RG02 amount × lot shares / total shares; the rounding remainder goes to the largest lot (Σ = amount)."""
    total = sum(shares.values())
    require(total > 0, "RG02", _("The allocation key has no shares."))
    out = {lot: (amount * s / total).quantize(CENT, ROUND_HALF_UP) for lot, s in shares.items()}
    out[max(shares, key=shares.get)] += amount - sum(out.values())
    return out


def recompute_budget(budget: Budget) -> None:
    Budget.objects.filter(pk=budget.pk).update(total=budget.lines.aggregate(s=Sum("amount"))["s"] or ZERO)


def guard_vote_budget(b: Budget, actor, data) -> None:
    require(b.lines.exists(), "RG03", _("The budget has no line."))
    recompute_budget(b)


def guard_issue_call(call: FundCall, actor, data) -> None:
    """RG04 budget calls need a voted budget; works calls an adopted resolution (P02)."""
    if call.kind == FundCall.Kind.BUDGET:
        require(call.budget_id and call.budget.status == "voted", "RG04", _("The budget is not voted."))
    else:
        require(call.key_id and call.amount > 0, "RG04", _("Give the allocation key and the amount."))


def effect_issue_call(call: FundCall, actor, data) -> None:
    """RG05 one share per lot (by key); each co-owner receives an invoice (module 17)."""
    per_lot: dict[int, Decimal] = {}
    if call.kind == FundCall.Kind.BUDGET:
        for line in call.budget.lines.select_related("key"):
            portion = (line.amount * call.fraction).quantize(CENT, ROUND_HALF_UP)
            for lot, amount in allocate(portion, key_shares(line.key)).items():
                per_lot[lot] = per_lot.get(lot, ZERO) + amount
    else:
        per_lot = allocate(call.amount, key_shares(call.key))
    assign_number(call, module=M, setting="numbering.call_pattern", name="call", on=call.due_date)
    total = ZERO
    for lot in Lot.objects.filter(pk__in=per_lot):
        amount = per_lot[lot.pk]
        inv = bill(entity_id=call.entity_id, customer=lot.owner, actor=actor, origin=f"{M}.call:{call.pk}",
                   lines=[{"label": f"{call.label} — lot {lot.number}", "quantity": 1, "unit_price": amount,
                           "tax_rate": 0}]) if _p("call.invoice", call.entity_id) else None
        CallShare.objects.create(entity_id=call.entity_id, call=call, lot=lot, owner=lot.owner, amount=amount,
                                 invoice=inv)
        total += amount
    call.total = total


def owner_balances(*, condominium_id: int) -> list[dict]:
    """R01 called and unpaid amount per co-owner (from the module-17 invoices)."""
    from modules.sales.services import outstanding
    rows: dict = {}
    for cs in CallShare.objects.filter(call__condominium_id=condominium_id).select_related("owner"):
        r = rows.setdefault(cs.owner_id, {"owner": str(cs.owner), "called": ZERO})
        r["called"] += cs.amount
    for owner_id, r in rows.items():
        from modules.contacts.models import Contact
        owner = Contact.objects.get(pk=owner_id)
        r["unpaid"] = outstanding(owner.entity, customer=owner)
    return list(rows.values())


@transaction.atomic
def record_expense(e: Expense) -> None:
    """RG06 expenses of a voted budget; optional accounting entry (P03) through module 25."""
    require(e.budget.status == "voted", "RG06", _("Expenses are recorded on a voted budget."), "budget")


def post_expense(e: Expense, actor, data) -> Expense:
    ensure_perm(actor, f"{M}.change_expense", entity_id=e.entity_id)
    require(not e.entry_ref, "RG06", _("Already posted."))
    from modules.accounting.models import Journal
    from modules.accounting.services import LineIn, post_entry, primary_ledger
    code = _p("accounting.journal", e.entity_id)          # P03; empty → purchases journal of the country pack
    if not code:
        journal = Journal.objects.filter(ledger=primary_ledger(e.entity_id), kind=Journal.Kind.PURCHASE,
                                         is_active=True).order_by("id").first()
        require(journal is not None, "RG06", _("No purchases journal: set P03 or configure accounting."))
        code = journal.code
    entry = post_entry(actor=None, entity_id=e.entity_id, journal_code=code,
                       date=e.date, label=e.label, source=M, source_ref=f"expense:{e.pk}",
                       lines=[LineIn(account=e.account, debit=e.amount, label=e.label),
                              LineIn(account="401", credit=e.amount, label=e.label,
                                     partner_name=str(e.supplier) if e.supplier_id else "")])
    e.entry_ref = str(entry.pk)
    e.save(update_fields=["entry_ref"])
    return e


def regularisation(budget: Budget, actor=None, data=None) -> dict:
    """RG07 year end: actual expenses by key and lot − budget calls → balance per lot (+ owes, − refund)."""
    actual: dict[int, Decimal] = {}
    for e in budget.expenses.select_related("key"):
        for lot, amount in allocate(e.amount, key_shares(e.key)).items():
            actual[lot] = actual.get(lot, ZERO) + amount
    called = dict(CallShare.objects.filter(call__budget=budget, call__status="issued").values("lot_id")
                  .annotate(s=Sum("amount")).values_list("lot_id", "s"))
    lots = {lot.pk: lot for lot in Lot.objects.filter(pk__in=set(actual) | set(called))}
    return {"budget": budget.year, "lots": [
        {"lot": lots[k].number, "owner": str(lots[k].owner), "actual": str(actual.get(k, ZERO)),
         "called": str(called.get(k, ZERO)), "balance": str(actual.get(k, ZERO) - called.get(k, ZERO))}
        for k in sorted(lots)]}


# ── General assembly ─────────────────────────────────────────────────────────────────────────

def guard_convene(a: Assembly, actor, data) -> None:
    """RG08 convened at least P01 days before the meeting."""
    days = (a.date.date() - timezone.localdate()).days
    require(days >= int(_p("assembly.notice_days", a.entity_id)), "RG08",
            _("The notice period is too short."))
    a.convened_on = timezone.localdate()


@transaction.atomic
def cast_votes(res: Resolution, actor, data) -> Resolution:
    """Record the votes {lot_id: for|against|abstain} then compute the result (RG09)."""
    ensure_perm(actor, f"{M}.record_vote", entity_id=res.entity_id)
    res = Resolution.objects.select_related("assembly").get(pk=res.pk)
    require(res.assembly.status == "held", "RG09", _("Votes are recorded during a held assembly."))
    for lot_id, choice in (data.get("votes") or {}).items():
        lot = Lot.objects.get(pk=lot_id, condominium_id=res.assembly.condominium_id)
        Vote.objects.update_or_create(resolution=res, lot=lot,
                                      defaults={"choice": choice, "entity_id": res.entity_id})
    return tally(res)


def tally(res: Resolution) -> Resolution:
    """RG09 weighted by general shares: simple (for > against), absolute (for > ½ of all shares),
    double (majority of members and ≥ ⅔ of all shares), unanimity (all shares for)."""
    lots = {lot.pk: lot for lot in Lot.objects.filter(condominium_id=res.assembly.condominium_id)}
    total = sum(lot.shares for lot in lots.values())
    sums = {"for": 0, "against": 0, "abstain": 0}
    members_for = set()
    for v in res.votes.all():
        sums[v.choice] += lots[v.lot_id].shares
        if v.choice == "for":
            members_for.add(lots[v.lot_id].owner_id)
    res.shares_for, res.shares_against, res.shares_abstain = sums["for"], sums["against"], sums["abstain"]
    owners = {lot.owner_id for lot in lots.values()}
    adopted = {
        "simple": sums["for"] > sums["against"],
        "absolute": sums["for"] * 2 > total,
        "double": len(members_for) * 2 > len(owners) and sums["for"] * 3 >= total * 2,
        "unanimity": sums["for"] == total,
    }[res.majority]
    res.result = Resolution.Result.ADOPTED if adopted else Resolution.Result.REJECTED
    res.save(update_fields=["shares_for", "shares_against", "shares_abstain", "result"])
    audit.log(actor=None, action="tally", obj=res, data=sums)
    return res


def guard_hold(a: Assembly, actor, data) -> None:
    a.present_shares = int(data.get("present_shares", a.present_shares))


def guard_approve_works(w, actor, data) -> None:
    """RG10 works are approved by an adopted resolution."""
    require(w.resolution_id is not None and w.resolution.result == "adopted", "RG10",
            _("Works need an adopted resolution."))
