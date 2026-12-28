"""Group consolidation.

RG01 — a member company appears once per group; the parent entity of the group is not required to be a member.
RG02 — each member's trial balance (primary ledger, posted entries) is converted into the presentation currency at the
       rate of the end date (core rates, module accounting); a missing rate stops the run.
RG03 — method: full = 100 % of the accounts, and the share of the others (100 − ownership) of the equity and the
       result goes to non-controlling interests; proportional = ownership % of every account; equity method = no
       account taken (the share of equity is shown on one line "equity-accounted investments").
RG04 — intragroup operations are eliminated: every entry that has a line whose partner reference is the code of
       another member company is taken out entirely (both sides), and listed by account.
RG05 — the consolidated balance balances (debit = credit) or the run is refused.
"""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

from django.db.models import BooleanField, Case, Q, Sum, Value, When

from omni.sector import RuleError, transition

from .models import Member, Run

ZERO = Decimal("0")
CENT = Decimal("0.01")


def _rate(company, currency: str, on) -> Decimal:
    from modules.accounting.services import primary_ledger, rate_on
    ledger = primary_ledger(company.pk)
    if ledger.currency == currency:
        return Decimal(1)
    try:
        r = rate_on(company.pk, ledger.currency, on)
    except Exception as e:  # noqa: BLE001
        raise RuleError("RG02", f"No exchange rate for {ledger.currency} on {on}.") from e
    return Decimal(r)


def _balances(company, start, end, partners: set[str]):
    from modules.accounting.models import JournalLine
    from modules.accounting.services import primary_ledger
    ledger = primary_ledger(company.pk)
    qs = JournalLine.objects.filter(entry__ledger=ledger, entry__state="posted", entry__date__lte=end)
    intra = set(qs.filter(partner_ref__in=partners).values_list("entry_id", flat=True)) if partners else set()
    qs = qs.annotate(intra=Case(When(entry_id__in=intra, then=Value(True)), default=Value(False),
                                output_field=BooleanField()))
    return ledger, qs.values("account__code", "account__name", "account__kind", "intra").annotate(
        d=Sum("debit"), c=Sum("credit"), pd=Sum("debit", filter=Q(entry__date__lt=start)),
        pc=Sum("credit", filter=Q(entry__date__lt=start)))


def compute(run: Run, *, actor=None, **_):
    members = list(Member.objects.filter(group=run.group).select_related("company"))
    if not members:
        raise RuleError("RG01", "The group has no member company.")
    codes = {m.company.code for m in members if m.company.code}
    totals: dict[str, dict] = {}
    eliminated = defaultdict(Decimal)
    minority = ZERO
    equity_line = ZERO
    for m in members:
        rate = _rate(m.company, run.group.currency, run.end)
        share = Decimal(m.ownership) / 100
        _ledger, rows = _balances(m.company, run.start, run.end, codes - {m.company.code})
        for r in rows:
            bal = ((r["d"] or ZERO) - (r["c"] or ZERO)) * rate
            if m.method == Member.Method.EQUITY:
                if r["account__kind"] == "equity" or r["account__kind"] in ("income", "expense"):
                    equity_line -= bal * share
                continue
            factor = share if m.method == Member.Method.PROPORTIONAL else Decimal(1)
            amount = bal * factor
            if r["intra"]:
                eliminated[r["account__code"]] += amount
                continue
            if m.method == Member.Method.FULL and share < 1 and r["account__kind"] in ("equity", "income",
                                                                                     "expense"):
                minority += -amount * (1 - share)
            row = totals.setdefault(r["account__code"], {"account": r["account__code"], "name": r["account__name"],
                                                          "kind": r["account__kind"], "balance": ZERO})
            row["balance"] += amount
    rows = [{**v, "balance": str(v["balance"].quantize(CENT))} for k, v in sorted(totals.items())]
    total = sum((Decimal(r["balance"]) for r in rows), ZERO)
    if abs(total) > Decimal("1"):
        raise RuleError("RG05", f"The consolidated balance does not balance (difference {total.quantize(CENT)}).")
    if equity_line:
        rows.append({"account": "EQ", "name": "Titres mis en équivalence (quote-part des capitaux propres)",
                     "kind": "asset", "balance": str(equity_line.quantize(CENT))})
    run.rows = rows
    run.eliminated = [{"account": k, "amount": str(v.quantize(CENT))} for k, v in sorted(eliminated.items())]
    run.minority = minority.quantize(CENT)
    transition(run, Run.State.DONE, allowed=(Run.State.DRAFT, Run.State.DONE), action="compute")
    run.save()
    return run
