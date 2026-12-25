"""RG01 one entry per closed period (source payroll / period id, posting again returns it); RG02 earnings at the
debit account of their item, employee withholdings at their credit account, employer parts debit → credit; RG03 the
net payable (P02) balances the entry and must equal the sum of net pays; RG04 an item without its account blocks."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db.models import Sum

from modules.accounting import services as acc
from modules.payroll.models import PayItem, PayPeriod, PayslipLine
from modules.payroll.services.references import version_at
from omni.core.activation import is_enabled
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

from .models import Posting

NAME = "accounting_payroll"
Z = Decimal(0)
WITHHELD = ("contribution", "tax", "deduction")


def build(period: PayPeriod) -> tuple[list[acc.LineIn], list[str], Decimal]:
    """Lines of the entry, the items missing an account, the net payable. Amounts are summed per (account,
    partner): the net payable per employee, withholdings and employer parts per agency (for the lettering)."""
    debit: dict[tuple, Decimal] = defaultdict(lambda: Z)
    credit: dict[tuple, Decimal] = defaultdict(lambda: Z)
    missing: set[str] = set()
    items = {i.code: i for i in PayItem.objects.filter(entity_id=period.entity_id).select_related("agency")}
    net = Z
    for t in (
        PayslipLine.objects.filter(payslip__period=period)
        .values("code", "kind")
        .annotate(emp=Sum("amount"), er=Sum("employer_amount"))
    ):
        emp, er = t["emp"] or Z, t["er"] or Z
        item = items.get(t["code"])
        v = version_at(item, period.ends_on) if item else None
        d, c = (v.account_debit, v.account_credit) if v else ("", "")
        who = (item.agency.code, item.agency.name) if item and item.agency_id else ("", "")
        if t["kind"] == "earning" and emp:
            missing.update([t["code"]] if not d else [])
            debit[(d, "", "")] += emp
            net += emp
        elif t["kind"] in WITHHELD and emp:
            missing.update([t["code"]] if not c else [])
            credit[(c, *who)] += emp
            net -= emp
        if er and t["kind"] != "info":
            missing.update([t["code"]] if not (d and c) else [])
            debit[(d, "", "")] += er
            credit[(c, *who)] += er
    net_account = str(get_setting(NAME, "net_account", entity=period.entity_id) or "422")
    for slip in period.payslips.select_related("employee"):
        if slip.net:
            credit[(net_account, slip.employee.number, slip.employee.full_name)] += slip.net
    label = f"Paie {period}"
    lines = []
    for key in sorted(set(debit) | set(credit)):
        acct, ref, name = key
        bal = debit[key] - credit[key]
        kw = {"label": label, "partner_ref": ref, "partner_name": name}
        if bal > 0:
            lines.append(acc.LineIn(acct, debit=bal, **kw))
        elif bal < 0:
            lines.append(acc.LineIn(acct, credit=-bal, **kw))
    return lines, sorted(missing), net


def preview(period: PayPeriod) -> dict:
    lines, missing, net = build(period)
    slips = period.payslips.aggregate(n=Sum("net"))["n"] or Z
    return {
        "lines": [{"account": ln.account, "debit": str(ln.debit), "credit": str(ln.credit)} for ln in lines],
        "missing": missing,
        "net": str(net),
        "net_payslips": str(slips),
        "net_ok": net == slips,
        "total": str(sum((ln.debit for ln in lines), Z)),
    }


def post(period: PayPeriod, *, actor=None) -> Posting:
    if actor is not None:
        ensure_perm(actor, "accounting.post_entries", entity_id=period.entity_id)
    if period.status != PayPeriod.Status.CLOSED:
        raise ValidationError({"period": ["Seul un mois de paie clôturé est comptabilisé."]})
    done = Posting.objects.filter(period=period, state=Posting.State.POSTED).first()
    if done:
        return done
    lines, missing, net = build(period)
    error = ""
    if missing:
        error = "Rubriques sans compte : " + ", ".join(missing) + "."
    elif not lines:
        error = "Aucun montant de paie dans ce mois."
    elif net != (period.payslips.aggregate(n=Sum("net"))["n"] or Z):
        error = "Le net calculé des rubriques diffère de la somme des nets des bulletins."
    elif sum((ln.debit for ln in lines), Z) != sum((ln.credit for ln in lines), Z):
        error = "L'écriture n'est pas équilibrée."
    if error:
        p, _c = Posting.objects.update_or_create(
            period=period,
            defaults={"entity_id": period.entity_id, "state": Posting.State.BLOCKED, "error": error, "amount": net},
        )
        return p
    try:
        entry = acc.post_entry(
            actor=None,
            entity_id=period.entity_id,
            date=period.ends_on,
            lines=lines,
            journal_code=str(get_setting(NAME, "journal", entity=period.entity_id) or "OD"),
            label=f"Salaires {period.starts_on:%m/%Y}",
            source="payroll",
            source_ref=str(period.pk),
        )
    except ValidationError as e:
        p, _c = Posting.objects.update_or_create(
            period=period,
            defaults={
                "entity_id": period.entity_id,
                "state": Posting.State.BLOCKED,
                "amount": net,
                "error": " ".join(m for v in getattr(e, "message_dict", {"": e.messages}).values() for m in v),
            },
        )
        return p
    p, _c = Posting.objects.update_or_create(
        period=period,
        defaults={
            "entity_id": period.entity_id,
            "state": Posting.State.POSTED,
            "error": "",
            "amount": net,
            "entry_id": str(entry.pk),
            "entry_number": entry.number,
        },
    )
    return p


def on_closed(event: str, payload: dict) -> None:
    eid = payload.get("entity_id")
    if not is_enabled(NAME, eid) or not get_setting(NAME, "auto_post", entity=eid):
        return
    period = PayPeriod.objects.filter(pk=payload.get("period_id")).first()
    if period is not None:
        post(period)


def board(entity_id: int) -> list[dict]:
    out = []
    for per in PayPeriod.objects.filter(entity_id=entity_id, status=PayPeriod.Status.CLOSED).order_by("-starts_on")[
        :24
    ]:
        p = Posting.objects.filter(period=per).first()
        out.append(
            {
                "id": str(per.pk),
                "month": f"{per.starts_on:%m/%Y}",
                "state": p.state if p else "pending",
                "state_label": p.get_state_display() if p else "À passer",
                "error": p.error if p else "",
                "entry_id": p.entry_id if p else "",
                "entry_number": p.entry_number if p else "",
                "amount": str(p.amount) if p else None,
            }
        )
    return out
