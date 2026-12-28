"""Provisions for risks of legal matters (SYSCOHADA: 194 / 6911 / 7911, IAS 37), posted on every change.

RG01 — on legal.provision_changed, the difference (new − previous) is posted in journal OD:
       increase → Dr allocation account (P02, 6911) / Cr provision account (P01, 194);
       decrease or closing → Dr provision account / Cr reversal account (P03, 7911).
RG02 — the three accounts are created in the entity's chart when missing (under classes 1, 6 and 7).
RG03 — a failed posting (closed period, no books) is kept with its error and can be retried (`retry`);
       the matter itself is never blocked.
RG04 — `balance(matter)` = sum of the postings that went through: what the books hold for the matter.
"""
from __future__ import annotations

from decimal import Decimal

from django.apps import apps
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import RuleError, emit

from .models import Posting

DEFAULTS = {"provision_account": ("194", "Provisions pour litiges", "liability", "1"),
            "allocation_account": ("6911", "Dotations aux provisions pour risques", "expense", "6"),
            "reversal_account": ("7911", "Reprises de provisions pour risques", "income", "7")}


def _accounts(entity_id: int) -> dict[str, str]:
    from modules.accounting.models import Account, Ledger
    ledger = Ledger.objects.filter(entity_id=entity_id, code="main").first()
    out = {}
    for key, (code, name, kind, parent) in DEFAULTS.items():
        try:
            code = str(get_setting("legal_accounting", key, entity=entity_id) or code)
        except Exception:  # noqa: BLE001
            pass
        out[key] = code
        if ledger and not Account.objects.filter(ledger=ledger, code=code).exists():
            Account.objects.create(entity_id=entity_id, ledger=ledger, code=code, name=name, kind=kind,
                                   nature="other", parent=Account.objects.filter(ledger=ledger, code=parent).first())
    return out


def _post(p: Posting) -> Posting:
    from modules.accounting.services import LineIn, post_entry
    acc = _accounts(p.entity_id)
    amt = abs(p.amount)
    if p.amount > 0:
        lines = [LineIn(acc["allocation_account"], debit=amt), LineIn(acc["provision_account"], credit=amt)]
        label = f"Dotation provision litige {p.matter.number}"
    else:
        lines = [LineIn(acc["provision_account"], debit=amt), LineIn(acc["reversal_account"], credit=amt)]
        label = f"Reprise provision litige {p.matter.number}"
    try:
        entry = post_entry(actor=None, entity_id=p.entity_id, journal_code="OD", date=p.date, label=label,
                           source="legal_accounting", source_ref=str(p.pk), lines=lines)
        p.entry_id, p.state, p.error = str(getattr(entry, "pk", "")), Posting.State.POSTED, ""
        emit("legal_accounting.posted", p, amount=str(p.amount), matter=p.matter.number)
    except Exception as e:  # noqa: BLE001 — RG03
        p.state, p.error = Posting.State.FAILED, str(e)[:300]
        emit("legal_accounting.posting_failed", p, error=p.error)
    p.save()
    return p


def on_provision_changed(event: str, payload: dict) -> None:
    if not apps.is_installed("modules.accounting"):
        return
    from modules.legal.models import Matter
    m = Matter.objects.filter(pk=payload.get("id")).first()
    if m is None:
        return
    new, prev = Decimal(payload.get("provision") or "0"), Decimal(payload.get("previous") or "0")
    if new == prev:
        return
    p = Posting.objects.create(entity_id=m.entity_id, matter=m, date=timezone.localdate(), previous=prev,
                               provision=new, amount=new - prev)
    _post(p)


def retry(p: Posting, *, actor=None, **_):
    if p.state != Posting.State.FAILED:
        raise RuleError("RG03", "Only a failed posting is retried.")
    p.date = timezone.localdate()
    return _post(p)


def balance(matter) -> Decimal:
    return sum((p.amount for p in Posting.objects.filter(matter=matter, state=Posting.State.POSTED)), Decimal("0"))
