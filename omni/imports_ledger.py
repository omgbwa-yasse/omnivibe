"""Helpers shared by the imports from other accounting software (import_sage, import_quickbooks, module 123).

They call the accounting services only (create_account, create_entry, post): rights, checks and audit stay the
module's. An exported journal comes one line per row; the lines of one piece are gathered in the import context
and the entry is created when the piece is balanced. A piece left unbalanced when the next one starts makes that
row fail with a clear message, so nothing unbalanced is ever written.
"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError

ZERO = Decimal("0")


def amount(value: str, field: str) -> Decimal:
    raw = (value or "").replace("\u00a0", "").replace(" ", "").strip()
    if not raw:
        return ZERO
    if "," in raw and "." in raw:
        raw = raw.replace(".", "").replace(",", ".") if raw.rfind(",") > raw.rfind(".") else raw.replace(",", "")
    else:
        raw = raw.replace(",", ".")
    try:
        return Decimal(raw)
    except InvalidOperation:
        raise ValidationError({field: [f"Montant illisible « {value} »."]}) from None


def kind_from_number(code: str) -> tuple[str, str]:
    """SYSCOHADA / PCG class → (kind, nature) of an account."""
    c = code.strip()
    first, two = c[:1], c[:2]
    if first == "1":
        return ("liability" if two in {"16", "17", "18", "19"} else "equity"), "other"
    if first in {"2", "3"}:
        return "asset", "other"
    if first == "4":
        if two == "40":
            return "liability", "payable"
        if two == "41":
            return "asset", "receivable"
        if two in {"44", "45"}:
            return "liability", "tax" if two == "44" else "other"
        return "liability", "other"
    if first == "5":
        if two in {"52", "51"}:
            return "asset", "bank"
        if two == "57" or two == "53":
            return "asset", "cash"
        return "asset", "other"
    if first == "6":
        return "expense", "other"
    if first == "7":
        return "income", "other"
    if first == "8":
        return ("income" if two in {"82", "84", "86", "88"} else "expense"), "other"
    if first == "9":
        return "off_balance", "other"
    raise ValidationError({"code": [f"Classe de compte inconnue pour « {code} »."]})


def create_account(*, actor, entity_id: int, code: str, name: str, kind: str = "", nature: str = "") -> str:
    from modules.accounting import services as acc
    from modules.accounting.models import Account
    ledger = acc.primary_ledger(entity_id)
    code = code.strip()
    if Account.objects.filter(ledger=ledger, code=code).exists():
        return f"{code} (déjà présent)"
    if not kind:
        kind, guessed = kind_from_number(code)
        nature = nature or guessed
    acc.create_account(actor=actor, ledger=ledger, code=code, name=(name or code)[:200], kind=kind,
                       nature=nature or "other")
    return f"{code} {name}"


def _flush(*, actor, entity_id: int, piece: dict, post: bool) -> str:
    from modules.accounting import services as acc
    from modules.accounting.models import Journal
    ledger = acc.primary_ledger(entity_id)
    journal = Journal.objects.filter(ledger=ledger, code=piece["journal"]).first()
    if journal is None:
        journal = acc.save_journal(actor=actor, ledger=ledger, code=piece["journal"][:10],
                                   name=f"Journal {piece['journal']} (repris)", kind="general")
    entry = acc.create_entry(actor=actor, journal=journal, date=piece["date"], label=piece["label"][:200] or "Reprise",
                             lines=piece["lines"], reference=piece["ref"][:100], source=piece["source"],
                             source_ref=f"{piece['journal']}:{piece['ref']}:{piece['date']:%Y%m%d}"[:100])
    if post:
        acc.post(actor=actor, entry=entry)
    return f"Pièce {piece['ref']} ({len(piece['lines'])} lignes)"


def add_line(*, actor, entity_id: int, context: dict, journal: str, date: dt.date | None, ref: str, account: str,
             label: str, debit: Decimal, credit: Decimal, partner: str = "", source: str, post: bool) -> str:
    """One exported line; the entry is written once its piece balances."""
    from modules.accounting.services import LineIn
    if not journal or not account or date is None:
        raise ValidationError({"__all__": ["Journal, date et compte sont obligatoires."]})
    key = (journal, ref or f"{date:%Y%m%d}", date)
    open_piece = context.get("piece")
    dropped = open_piece if open_piece and open_piece["key"] != key else None
    if dropped:
        context.pop("piece")
    piece = context.setdefault("piece", {"key": key, "journal": journal, "date": date, "ref": key[1], "label": label,
                                         "lines": [], "debit": ZERO, "credit": ZERO, "source": source})
    piece["lines"].append(LineIn(account=account, debit=debit, credit=credit, label=label[:200], partner_ref=partner))
    piece["debit"] += debit
    piece["credit"] += credit
    if dropped:
        # This row's line is kept for its own piece; the error is about the previous one.
        raise ValidationError({"__all__": [f"La pièce {dropped['ref']} n'est pas équilibrée "
                                           f"(débit {dropped['debit']} / crédit {dropped['credit']}) : "
                                           f"elle n'est pas reprise."]})
    if piece["debit"] == piece["credit"] and piece["debit"] > ZERO:
        context.pop("piece")
        return _flush(actor=actor, entity_id=entity_id, piece=piece, post=post)
    return f"Ligne gardée pour la pièce {piece['ref']}"
