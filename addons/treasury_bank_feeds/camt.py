"""CAMT.053 (BankToCustomerStatement, any version 001.02 to 001.13) → rows, then OFX for module 13's import."""
from __future__ import annotations

import datetime as dt
import io
import xml.etree.ElementTree as ET
from decimal import Decimal, InvalidOperation


class CamtError(Exception):
    pass


def _l(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _find(el, *path):
    for name in path:
        el = next((c for c in el if _l(c.tag) == name), None)
        if el is None:
            return None
    return el


def _text(el, *path) -> str:
    x = _find(el, *path)
    return (x.text or "").strip() if x is not None else ""


def parse(data: bytes) -> dict:
    """{iban, currency, end_balance, rows: [{date, amount, label, reference, external_id}]}."""
    if b"<!ENTITY" in data[:5000] or b"<!DOCTYPE" in data[:5000]:
        raise CamtError("Fichier refusé (déclaration DOCTYPE).")
    try:
        root = ET.parse(io.BytesIO(data)).getroot()
    except ET.ParseError:
        raise CamtError("Ce n'est pas un fichier XML lisible.") from None
    stmt = next((e for e in root.iter() if _l(e.tag) == "Stmt"), None)
    if stmt is None or "camt.053" not in root.tag:
        raise CamtError("Ce n'est pas un relevé CAMT.053.")
    iban = _text(stmt, "Acct", "Id", "IBAN") or _text(stmt, "Acct", "Id", "Othr", "Id")
    end = None
    for bal in (c for c in stmt if _l(c.tag) == "Bal"):
        if _text(bal, "Tp", "CdOrPrtry", "Cd") in ("CLBD", "CLAV"):
            amt = _find(bal, "Amt")
            end = Decimal(amt.text) * (-1 if _text(bal, "CdtDbtInd") == "DBIT" else 1)
            break
    rows, currency = [], ""
    for ntry in (c for c in stmt if _l(c.tag) == "Ntry"):
        if _text(ntry, "Sts") in ("PDNG", "INFO") or _text(ntry, "Sts", "Cd") in ("PDNG", "INFO"):
            continue                          # only booked entries
        amt = _find(ntry, "Amt")
        try:
            amount = Decimal(amt.text.strip())
        except (AttributeError, InvalidOperation):
            raise CamtError("Montant illisible dans une écriture.") from None
        currency = currency or (amt.get("Ccy") or "")
        if _text(ntry, "CdtDbtInd") == "DBIT":
            amount = -amount
        day = _text(ntry, "BookgDt", "Dt") or _text(ntry, "BookgDt", "DtTm")[:10] or _text(ntry, "ValDt", "Dt")
        try:
            date = dt.date.fromisoformat(day[:10])
        except ValueError:
            raise CamtError("Date illisible dans une écriture.") from None
        tx = _find(ntry, "NtryDtls", "TxDtls")
        label = ""
        ref = _text(ntry, "AcctSvcrRef")
        if tx is not None:
            label = " ".join(x.text.strip() for x in tx.iter() if _l(x.tag) == "Ustrd" and x.text)
            party = _text(tx, "RltdPties", "Dbtr", "Nm") or _text(tx, "RltdPties", "Cdtr", "Nm") or \
                _text(tx, "RltdPties", "Dbtr", "Pty", "Nm") or _text(tx, "RltdPties", "Cdtr", "Pty", "Nm")
            label = " — ".join(p for p in (party, label) if p)
            ref = _text(tx, "Refs", "EndToEndId") if _text(tx, "Refs", "EndToEndId") not in ("", "NOTPROVIDED") else ref
            ext = _text(tx, "Refs", "AcctSvcrRef") or _text(ntry, "AcctSvcrRef") or _text(ntry, "NtryRef")
        else:
            ext = _text(ntry, "AcctSvcrRef") or _text(ntry, "NtryRef")
        label = label or _text(ntry, "AddtlNtryInf") or "—"
        rows.append({"date": date, "amount": amount, "label": label[:300], "reference": ref[:100],
                     "external_id": ext[:100]})
    return {"iban": iban, "currency": currency, "end_balance": end, "rows": rows}


def to_ofx(rows: list[dict]) -> str:
    """The rows as the minimal OFX module 13 reads (FITID keeps the bank's identifier for duplicates)."""
    def escape(text: str) -> str:          # module 13 reads up to the next « < » or end of line
        return " ".join(str(text).replace("<", " ").split())
    out = ["OFXHEADER:100", "", "<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS><BANKTRANLIST>"]
    for r in rows:
        out.append("<STMTTRN>")
        out.append(f"<DTPOSTED>{r['date']:%Y%m%d}")
        out.append(f"<TRNAMT>{r['amount']}")
        out.append(f"<NAME>{escape(r['label']).replace(chr(10), ' ')}")
        if r.get("reference"):
            out.append(f"<REFNUM>{escape(r['reference'])}")
        if r.get("external_id"):
            out.append(f"<FITID>{escape(r['external_id'])}")
        out.append("</STMTTRN>")
    out.append("</BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>")
    return "\n".join(out)
