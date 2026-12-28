"""RG01 balances by account (P&L over the period, balance sheet to the closing date); RG02 intermediate
management balances (SIG, SYSCOHADA accounts); RG03 ratios; RG04 year N against N-1; RG05 import of an
external trial balance (CSV, simulation first). The account grouping is the SYSCOHADA one by default and can
be replaced by the country pack (FINANCIAL_ANALYSIS)."""

from __future__ import annotations

import csv
import datetime as dt
import io
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import Q, Sum
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.vertical import require

from .models import BalanceImport, BalanceImportLine

M = "accounting_analysis"
ZERO = Decimal("0")
CENT = Decimal("0.01")

# Sign convention: balance = debit − credit. Income is credit (negative balance), so it is negated.
SIG = [  # (code, label, [(prefixes, sign)]) — sign +1 adds the income (−balance), −1 subtracts the expense.
    ("MC", "Marge commerciale", [(["701"], 1), (["601", "6031"], -1)]),
    ("PE", "Production de l'exercice", [(["702", "703", "704", "705", "706", "707", "72", "73"], 1)]),
    ("CI", "Consommations intermédiaires", [(["602", "6032", "604", "605", "608", "61", "62", "63"], 1)]),
    ("VA", "Valeur ajoutée", None),
    ("EBE", "Excédent brut d'exploitation", None),
    ("RE", "Résultat d'exploitation", None),
    ("RF", "Résultat financier", None),
    ("RAO", "Résultat des activités ordinaires", None),
    ("HAO", "Résultat hors activités ordinaires", None),
    ("RN", "Résultat net", None),
]


def _income(b: dict, prefixes) -> Decimal:
    return -sum((v for k, v in b.items() if any(k.startswith(p) for p in prefixes)), ZERO)


def _expense(b: dict, prefixes) -> Decimal:
    return sum((v for k, v in b.items() if any(k.startswith(p) for p in prefixes)), ZERO)


def _sum(b: dict, prefixes, side: str = "") -> Decimal:
    """Balance of the accounts; side « debit » keeps debit balances only, « credit » the credit ones."""
    total = ZERO
    for k, v in b.items():
        if any(k.startswith(p) for p in prefixes):
            if side == "debit" and v > 0 or side == "credit" and v < 0 or not side:
                total += v
    return total


def sig(b: dict) -> dict:
    """RG02 SIG from balances {account: debit − credit}."""
    sales = _income(b, ["70"])
    mc = _income(b, ["701"]) - _expense(b, ["601", "6031"])
    production = _income(b, ["702", "703", "704", "705", "706", "707", "72", "73"])
    consumption = _expense(b, ["602", "6032", "604", "605", "608", "61", "62", "63"])
    va = mc + production - consumption
    ebe = va + _income(b, ["71"]) - _expense(b, ["64", "66"])
    re = ebe + _income(b, ["75", "781", "791"]) - _expense(b, ["65", "681", "691"])
    rf = _income(b, ["77", "786", "797"]) - _expense(b, ["67", "687", "697"])
    rao = re + rf
    hao = _income(b, ["82", "84", "86", "88"]) - _expense(b, ["81", "83", "85"])
    rn = rao + hao - _expense(b, ["87", "89"])
    values = {
        "CA": sales,
        "MC": mc,
        "PE": production,
        "CI": consumption,
        "VA": va,
        "EBE": ebe,
        "RE": re,
        "RF": rf,
        "RAO": rao,
        "HAO": hao,
        "RN": rn,
    }
    labels = {"CA": "Chiffre d'affaires", **{c: label for c, label, _ in SIG}}
    return {k: {"label": labels[k], "amount": v.quantize(CENT)} for k, v in values.items()}


def _pct(a: Decimal, b: Decimal):
    return (a / b * 100).quantize(Decimal("0.1")) if b else None


def _ratio(a: Decimal, b: Decimal):
    return (a / b).quantize(CENT) if b else None


def ratios(b: dict, s: dict | None = None) -> dict:
    """RG03 structure, liquidity, profitability and activity ratios (balance sheet at the closing date)."""
    s = s or sig(b)
    equity = -_sum(b, ["10", "11", "12", "13", "14", "15"]) - _sum(b, ["6", "7", "8"])  # result not yet closed
    debt = -_sum(b, ["16", "17"])
    fixed = _sum(b, ["2"])
    stocks = _sum(b, ["3"])
    receivables = _sum(b, ["41"], "debit") + _sum(b, ["42", "43", "44", "45", "46", "47"], "debit")
    cash = _sum(b, ["5"], "debit")
    short = -_sum(b, ["40", "42", "43", "44", "45", "46", "47"], "credit") - _sum(b, ["5"], "credit")
    customers = _sum(b, ["411"], "debit")
    suppliers = -_sum(b, ["401"], "credit")
    ca = s["CA"]["amount"]
    purchases = _expense(b, ["60"])
    current = stocks + receivables + cash
    working_capital = equity + debt - fixed
    need = stocks + receivables - (short + _sum(b, ["5"], "credit"))
    return {
        "liquidite_generale": {"label": "Liquidité générale", "value": _ratio(current, short), "unit": "x"},
        "liquidite_reduite": {"label": "Liquidité réduite", "value": _ratio(receivables + cash, short), "unit": "x"},
        "liquidite_immediate": {"label": "Liquidité immédiate", "value": _ratio(cash, short), "unit": "x"},
        "autonomie": {
            "label": "Autonomie financière (capitaux propres / ressources)",
            "value": _pct(equity, equity + debt + short),
            "unit": "%",
        },
        "endettement": {
            "label": "Endettement (dettes financières / capitaux propres)",
            "value": _ratio(debt, equity),
            "unit": "x",
        },
        "fonds_roulement": {"label": "Fonds de roulement", "value": working_capital.quantize(CENT), "unit": "money"},
        "bfr": {"label": "Besoin en fonds de roulement", "value": need.quantize(CENT), "unit": "money"},
        "tresorerie_nette": {
            "label": "Trésorerie nette",
            "value": (working_capital - need).quantize(CENT),
            "unit": "money",
        },
        "marge_nette": {"label": "Marge nette (résultat / CA)", "value": _pct(s["RN"]["amount"], ca), "unit": "%"},
        "taux_va": {"label": "Taux de valeur ajoutée (VA / CA)", "value": _pct(s["VA"]["amount"], ca), "unit": "%"},
        "taux_ebe": {"label": "Taux d'EBE (EBE / CA)", "value": _pct(s["EBE"]["amount"], ca), "unit": "%"},
        "rentabilite_financiere": {
            "label": "Rentabilité financière (résultat / capitaux propres)",
            "value": _pct(s["RN"]["amount"], equity),
            "unit": "%",
        },
        "delai_clients": {
            "label": "Délai moyen de paiement des clients (jours)",
            "value": (customers / ca * 360).quantize(Decimal("1")) if ca else None,
            "unit": "j",
        },
        "delai_fournisseurs": {
            "label": "Délai moyen de paiement des fournisseurs (jours)",
            "value": (suppliers / purchases * 360).quantize(Decimal("1")) if purchases else None,
            "unit": "j",
        },
    }


def _dump(d: dict) -> dict:
    return {k: {kk: (str(vv) if isinstance(vv, Decimal) else vv) for kk, vv in v.items()} for k, v in d.items()}


def analyse(current: dict, previous: dict | None = None) -> dict:
    """RG04 SIG and ratios of N, with N-1 and the change when given."""
    s, r = sig(current), ratios(current)
    out = {"sig": _dump(s), "ratios": _dump(r)}
    if previous is not None:
        sp, rp = sig(previous), ratios(previous)
        for k, v in out["sig"].items():
            prev = sp[k]["amount"]
            v["previous"] = str(prev)
            v["change"] = str(_pct(s[k]["amount"] - prev, abs(prev))) if prev else None
        for k, v in out["ratios"].items():
            p = rp[k]["value"]
            v["previous"] = str(p) if p is not None else None
    return out


# ── Own ledger ───────────────────────────────────────────────────────────────────────────────


def ledger_balances(ledger, start: dt.date, end: dt.date) -> dict:
    """RG01 balance sheet accounts to the end date, P&L accounts over the period; closing entries ignored."""
    from modules.accounting.models import JournalEntry, JournalLine

    qs = JournalLine.objects.filter(
        entry__ledger=ledger, entry__state=JournalEntry.State.POSTED, entry__date__lte=end
    ).exclude(entry__kind=JournalEntry.Kind.CLOSING)
    pl = Q(account__code__startswith="6") | Q(account__code__startswith="7") | Q(account__code__startswith="8")
    qs = qs.filter(~pl | Q(entry__date__gte=start))
    return {
        r["account__code"]: (r["d"] or ZERO) - (r["c"] or ZERO)
        for r in qs.values("account__code").annotate(d=Sum("debit"), c=Sum("credit"))
    }


def analyse_ledger(*, actor, entity_id: int, start: dt.date, end: dt.date, compare: bool = True) -> dict:
    from modules.accounting import permissions as P
    from modules.accounting.models import Ledger

    ensure_perm(actor, P.VIEW, entity_id=entity_id)
    ledger = Ledger.objects.filter(entity_id=entity_id, is_primary=True).first()
    require(ledger is not None, "RG01", _("No ledger for this entity."))
    cur = ledger_balances(ledger, start, end)
    prev = None
    if compare:
        p_start, p_end = start.replace(year=start.year - 1), end.replace(year=end.year - 1)
        prev = ledger_balances(ledger, p_start, p_end)
    return {"currency": ledger.currency, "start": start.isoformat(), "end": end.isoformat(), **analyse(cur, prev)}


# ── Imported trial balances ──────────────────────────────────────────────────────────────────


def _d(value: str) -> Decimal:
    text = (value or "0").strip().replace(" ", "").replace("\u00a0", "").replace(",", ".") or "0"
    return Decimal(text)


def parse_csv(text: str) -> tuple[list[dict], list[str]]:
    """RG05 columns: account; label; debit; credit [; debit N-1; credit N-1] — separator ; or , ; header
    optional. Returns rows and the errors found (line number and reason)."""
    sample = text[:2000]
    delim = ";" if sample.count(";") >= sample.count(",") else ","
    rows, errors = [], []
    for i, cols in enumerate(csv.reader(io.StringIO(text), delimiter=delim), 1):
        if not cols or not "".join(cols).strip():
            continue
        acc = cols[0].strip()
        if not acc.isdigit():
            if i == 1:
                continue  # header
            errors.append(f"Ligne {i} : compte « {acc} » non numérique.")
            continue
        try:
            nums = [_d(c) for c in cols[2:6]] + [ZERO] * (4 - len(cols[2:6]))
        except InvalidOperation:
            errors.append(f"Ligne {i} : montant illisible.")
            continue
        rows.append(
            {
                "account": acc,
                "label": cols[1].strip() if len(cols) > 1 else "",
                "debit": nums[0],
                "credit": nums[1],
                "previous_debit": nums[2],
                "previous_credit": nums[3],
            }
        )
    if rows:
        d, c = sum(r["debit"] for r in rows), sum(r["credit"] for r in rows)
        if abs(d - c) > 1:
            errors.append(f"Balance déséquilibrée : débit {d} ≠ crédit {c}.")
    else:
        errors.append("Aucune ligne de compte.")
    return rows, errors


def import_lines(bi: BalanceImport, actor, data) -> dict:
    """A05 load a CSV into an imported balance; `simulate` returns the report without writing."""
    ensure_perm(actor, f"{M}.change_balanceimport", entity_id=bi.entity_id)
    rows, errors = parse_csv(data.get("csv", ""))
    if data.get("simulate") or errors:
        return {"simulated": True, "rows": len(rows), "errors": errors}
    with transaction.atomic():
        bi.lines.all().delete()
        BalanceImportLine.objects.bulk_create(
            [BalanceImportLine(entity_id=bi.entity_id, balance=bi, **r) for r in rows]
        )
    return {"simulated": False, "rows": len(rows), "errors": []}


def import_balances(bi: BalanceImport) -> tuple[dict, dict | None]:
    cur, prev, has_prev = {}, {}, False
    for ln in bi.lines.all():
        cur[ln.account] = cur.get(ln.account, ZERO) + ln.debit - ln.credit
        prev[ln.account] = prev.get(ln.account, ZERO) + ln.previous_debit - ln.previous_credit
        has_prev = has_prev or bool(ln.previous_debit or ln.previous_credit)
    return cur, (prev if has_prev else None)


def import_analysis(bi: BalanceImport, actor=None, data=None) -> dict:
    """R01 analysis of an imported balance (N and N-1 when the file gives them)."""
    cur, prev = import_balances(bi)
    return {"name": bi.name, "currency": bi.currency, "end": bi.period_end.isoformat(), **analyse(cur, prev)}
