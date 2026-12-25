"""Field collection agent: snapshot of the agent's members (the ones they follow; all active members for an
agent who follows nobody), their savings accounts and their disbursed loans with the next instalment; and the
two operations noted without network: a deposit and a loan repayment. The value date is the day on the phone.
"""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.utils import timezone

from addons.offline.services import OfflineApp
from addons.offline.services import register as register_app
from modules.microfinance import services as mf
from modules.microfinance.models import Loan, Member, SavingsAccount
from omni.core.models import Entity
from omni.core.permissions import ensure_perm, has_perm

M = "microfinance"
MAX_MEMBERS = 400


def _members(user, entity_id: int):
    qs = Member.objects.filter(entity_id=entity_id, status="active").select_related("contact")
    mine = qs.filter(officer=user)
    return (mine if mine.exists() else qs).order_by("contact__name")[:MAX_MEMBERS]


def snapshot(user, entity_id: int) -> dict:
    today = timezone.localdate()
    members = list(_members(user, entity_id))
    ids = [m.pk for m in members]
    accounts: dict = {}
    live = SavingsAccount.objects.filter(member_id__in=ids, status__in=["active", "dormant"])
    for a in live.select_related("product"):
        accounts.setdefault(a.member_id, []).append(
            {"id": str(a.pk), "number": a.number, "product": str(a.product), "balance": str(a.balance),
             "status": a.status, "term": a.product.kind == "term"})
    loans: dict = {}
    for o in Loan.objects.filter(member_id__in=ids, status="disbursed").prefetch_related("schedule"):
        rows = [i for i in o.schedule.all() if i.due > 0]
        nxt = rows[0] if rows else None
        late = sum((i.due for i in rows if i.due_date < today), 0)
        loans.setdefault(o.member_id, []).append(
            {"id": str(o.pk), "number": o.number, "outstanding": str(sum((i.due for i in rows), 0)),
             "late": str(late), "days_late": (today - nxt.due_date).days if nxt and nxt.due_date < today else 0,
             "next_date": nxt.due_date.isoformat() if nxt else None, "next_amount": str(nxt.due) if nxt else "0"})
    return {
        "entity_name": Entity.objects.get(pk=entity_id).name, "currency": Entity.objects.get(pk=entity_id).currency,
        "session_open": mf.open_session_of(user, entity_id) is not None,
        "session_required": bool(mf._p("cash.require_session", entity_id)),
        "can_deposit": has_perm(user, f"{M}.post_savings", entity_id=entity_id),
        "can_repay": has_perm(user, f"{M}.repay_loan", entity_id=entity_id),
        "members": [{"id": str(m.pk), "number": m.number, "name": str(m.contact), "phone": m.contact.phone or "",
                     "accounts": accounts.get(m.pk, []), "loans": loans.get(m.pk, [])} for m in members],
    }


def _day(at):
    return timezone.localtime(at).date() if at else timezone.localdate()


def op_deposit(user, entity_id: int, data: dict, at) -> dict:
    ensure_perm(user, f"{M}.post_savings", entity_id=entity_id)
    a = SavingsAccount.objects.filter(entity_id=entity_id, pk=data.get("account")).first()
    if a is None:
        raise ValidationError({"account": "Compte inconnu."})
    receipt = str(data.get("receipt") or "")[:40]
    t = mf.post_savings(a, kind="deposit", amount=data.get("amount"), actor=user, date=_day(at), reference=receipt)
    return {"transaction": str(t.pk), "account": a.number, "balance": str(t.balance_after), "receipt": receipt}


def op_repay(user, entity_id: int, data: dict, at) -> dict:
    o = Loan.objects.filter(entity_id=entity_id, pk=data.get("loan")).first()
    if o is None:
        raise ValidationError({"loan": "Prêt inconnu."})
    receipt = str(data.get("receipt") or "")[:40]
    r = mf.repay(o, user, {"amount": data.get("amount"), "channel": "cash", "date": _day(at).isoformat(),
                           "reference": receipt})
    o.refresh_from_db()
    return {"repayment": str(r.pk), "loan": o.number, "status": o.status, "receipt": receipt}


def register() -> None:
    register_app(OfflineApp(name="microfinance", perm=(f"{M}.post_savings", f"{M}.repay_loan"), snapshot=snapshot,
                            handlers={"deposit": op_deposit, "repay": op_repay}))
