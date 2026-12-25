"""RG01 statements N and N-1 from the pack layouts; RG02 checks: trial balance balanced, assets = liabilities,
net result of the balance sheet = income − expenses; RG03 freeze needs passing checks, the identification and (P02)
a closed year — the snapshot is never recomputed; RG04 filing after freezing."""

from __future__ import annotations

import csv
import datetime as dt
import io
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from modules.accounting import permissions as P
from modules.accounting import reports
from modules.accounting.models import FiscalYear
from omni.core import audit
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

from .models import Package

NAME = "accounting_dsf_cm"
IDENTITY = ("niu", "rccm", "activity", "tax_centre", "regime")
D = Decimal


def package(fy: FiscalYear) -> Package:
    return Package.objects.get_or_create(fiscal_year=fy, defaults={"entity_id": fy.entity_id})[0]


def previous(fy: FiscalYear) -> FiscalYear | None:
    return FiscalYear.objects.filter(ledger=fy.ledger, end__lt=fy.start).order_by("-end").first()


def _merge(cur: dict, prev: dict | None) -> list[dict]:
    before = {ln["code"]: ln["amount"] for ln in (prev or {}).get("lines", [])}
    return [ln | {"previous": before.get(ln["code"], "0")} for ln in cur.get("lines", [])]


def compute(fy: FiscalYear) -> dict:
    led, prev = fy.ledger, previous(fy)
    bs = reports.statement(led, "balance_sheet", fy.start, fy.end)
    inc = reports.statement(led, "income_statement", fy.start, fy.end)
    bs_p = reports.statement(led, "balance_sheet", prev.start, prev.end) if prev else None
    inc_p = reports.statement(led, "income_statement", prev.start, prev.end) if prev else None
    tb = reports.trial_balance(led, fy.start, fy.end)
    tol = D(int(get_setting(NAME, "tolerance", entity=fy.entity_id) or 0))
    t, it = bs.get("totals", {}), inc.get("totals", {})
    result_bs = next((D(ln["amount"]) for ln in bs.get("lines", []) if ln["code"] == "CJ"), D(0))
    result_is = D(it.get("income", 0)) - D(it.get("expense", 0))
    checks = [
        {"code": "C1", "label": "Balance générale équilibrée (débit = crédit)", "ok": bool(tb["balanced"])},
        {
            "code": "C2",
            "label": "Total actif = total passif",
            "ok": abs(D(t.get("asset", 0)) - D(t.get("liability", 0))) <= tol,
            "detail": f"{t.get('asset', 0)} / {t.get('liability', 0)}",
        },
        {
            "code": "C3",
            "label": "Résultat du bilan = résultat du compte de résultat",
            "ok": abs(result_bs - result_is) <= tol,
            "detail": f"{result_bs} / {result_is}",
        },
        {
            "code": "C4",
            "label": "Mises en page du pack pays disponibles",
            "ok": bool(bs.get("lines")) and bool(inc.get("lines")),
        },
    ]
    return {
        "year": fy.name,
        "start": fy.start.isoformat(),
        "end": fy.end.isoformat(),
        "currency": led.currency,
        "previous": prev.name if prev else None,
        "balance_sheet": _merge(bs, bs_p),
        "income_statement": _merge(inc, inc_p),
        "totals": {"balance_sheet": t, "income_statement": it, "result": str(result_is)},
        "checks": checks,
        "ok": all(c["ok"] for c in checks),
    }


def view(fy: FiscalYear) -> dict:
    p = package(fy)
    data = p.snapshot if p.state != Package.State.DRAFT else compute(fy)
    return data | {
        "id": str(fy.pk),
        "state": p.state,
        "state_label": p.get_state_display(),
        "identity": {k: getattr(p, k) for k in IDENTITY},
        "year_state": fy.state,
        "frozen_at": p.frozen_at.isoformat() if p.frozen_at else None,
        "reference": p.reference,
        "filed_on": p.filed_on.isoformat() if p.filed_on else None,
    }


def set_identity(*, actor, fy: FiscalYear, data: dict) -> Package:
    ensure_perm(actor, P.CLOSE, entity_id=fy.entity_id)
    p = package(fy)
    if p.state != Package.State.DRAFT:
        raise ValidationError({"state": ["La liasse est figée : l'identification ne change plus."]})
    for k in IDENTITY:
        if k in data:
            setattr(p, k, str(data[k] or "").strip())
    p.full_clean(exclude=["fiscal_year", "entity", "snapshot"])
    p.save()
    return p


@transaction.atomic
def freeze(*, actor, fy: FiscalYear) -> Package:
    ensure_perm(actor, P.CLOSE, entity_id=fy.entity_id)
    p = Package.objects.select_for_update().get(pk=package(fy).pk)
    if p.state != Package.State.DRAFT:
        raise ValidationError({"state": ["La liasse est déjà figée."]})
    if get_setting(NAME, "require_closed_year", entity=fy.entity_id) and fy.state != FiscalYear.State.CLOSED:
        raise ValidationError({"fiscal_year": ["Clôturez l'exercice avant de figer la liasse."]})
    if not p.niu:
        raise ValidationError({"niu": ["Renseignez le numéro d'identifiant unique (NIU)."]})
    data = compute(fy)
    if not data["ok"]:
        bad = ", ".join(c["label"] for c in data["checks"] if not c["ok"])
        raise ValidationError({"checks": [f"Contrôles non satisfaits : {bad}."]})
    p.snapshot, p.state, p.frozen_at, p.frozen_by = data, Package.State.FROZEN, timezone.now(), actor
    p.save()
    audit.log(
        actor=actor,
        action="accounting_dsf_cm.frozen",
        obj=fy,
        entity_id=fy.entity_id,
        data={"result": data["totals"]["result"]},
    )
    return p


def file(*, actor, fy: FiscalYear, reference: str, filed_on=None) -> Package:
    ensure_perm(actor, P.CLOSE, entity_id=fy.entity_id)
    p = package(fy)
    if p.state != Package.State.FROZEN:
        raise ValidationError({"state": ["Figez la liasse avant de la déclarer déposée."]})
    if not (reference or "").strip():
        raise ValidationError({"reference": ["Indiquez le numéro de dépôt."]})
    try:
        p.filed_on = dt.date.fromisoformat(filed_on) if filed_on else timezone.localdate()
    except ValueError:
        raise ValidationError({"filed_on": ["Date invalide (AAAA-MM-JJ)."]}) from None
    p.reference, p.filed_by, p.state = reference.strip(), actor, Package.State.FILED
    p.save()
    audit.log(
        actor=actor, action="accounting_dsf_cm.filed", obj=fy, entity_id=fy.entity_id, data={"reference": p.reference}
    )
    return p


def export_csv(fy: FiscalYear) -> str:
    v = view(fy)
    out = io.StringIO()
    w = csv.writer(out, delimiter=";")
    w.writerow(["DSF", v["year"], v["start"], v["end"], v["currency"]])
    for k, val in v["identity"].items():
        w.writerow([k, val])
    for title, key in (("BILAN", "balance_sheet"), ("COMPTE DE RÉSULTAT", "income_statement")):
        w.writerow([])
        w.writerow([title, "Réf.", "Rubrique", "Exercice N", "Exercice N-1"])
        for ln in v[key]:
            w.writerow(["", ln["code"], ln["label"], ln["amount"], ln["previous"]])
    w.writerow([])
    for c in v["checks"]:
        w.writerow([c["code"], c["label"], "OK" if c["ok"] else "ÉCART"])
    return "\ufeff" + out.getvalue()
