"""Services of module 27 (docs/SPEC.md). Public interface: `record_movement`, `cancel_movement`, `balance`,
`add_forecast`.

RG01 a movement is never deleted: it is cancelled with a reason; a reconciled movement cannot be cancelled;
RG02 after a payment the balance stays ≥ −authorised overdraft; a cash register never goes negative unless P01;
RG03 an internal transfer creates two linked movements (out of the source, into the target, converted if the
     currencies differ); above P02 another person approves it;
RG04 a statement line is imported once per account (bank identifier, or a fingerprint of date, amount, label);
RG05 automatic reconciliation pairs a line with one open movement of the same amount within P04 days; otherwise
     a matching rule creates the movement; a movement is reconciled with one line only;
RG06 cash count: difference = counted − expected; above P03 a reason is required; the difference is recorded as
     a movement of category « cash_difference »;
RG07 a closed account has a zero balance and receives no movement.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import re
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.currencies import parse_amount, round_money, valid_code
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied, ensure_perm, has_perm

from . import events
from . import permissions as P
from . import settings as S
from .models import (
    BankStatement,
    CashAccount,
    CashCount,
    CashCountLine,
    CashMovement,
    ForecastItem,
    InternalTransfer,
    MatchingRule,
    MovementCategory,
    StatementLine,
)

ZERO = Decimal(0)


def _invalid(field_name: str, message: str) -> ValidationError:
    return ValidationError({field_name: [message]})


def can(actor, entity_id: int) -> list[str]:
    return [p for p in P.ALL if has_perm(actor, p, entity_id=entity_id)]


# ---- F01 Accounts --------------------------------------------------------------------------------

ACCOUNT_FIELDS = ("name", "institution", "account_number", "unit_id", "ledger_account", "overdraft_limit")


@transaction.atomic
def create_account(*, actor, entity_id: int, code: str, name: str, kind: str, currency: str,
                   opening_balance=0, opening_date: dt.date | None = None, **fields) -> CashAccount:
    ensure_perm(actor, P.ADMIN, entity_id=entity_id)
    code = code.strip().lower()
    if not code or not name.strip():
        raise _invalid("code", _("This field is required."))
    if CashAccount.objects.filter(entity_id=entity_id, code=code).exists():
        raise _invalid("code", _("This code is already used."))
    if kind not in CashAccount.Kind.values:
        raise _invalid("kind", _("Unknown kind."))
    currency = currency.upper()
    if not valid_code(currency):
        raise _invalid("currency", _("Enter a 3-letter ISO 4217 currency code."))
    overdraft = parse_amount(fields.pop("overdraft_limit", 0) or 0, "overdraft_limit", allow_negative=False)
    acc = CashAccount.objects.create(
        entity_id=entity_id, code=code, name=name.strip(), kind=kind, currency=currency,
        opening_balance=round_money(parse_amount(opening_balance or 0, "opening_balance"), currency),
        opening_date=opening_date or timezone.localdate(), overdraft_limit=overdraft, created_by=actor,
        **{k: v for k, v in fields.items() if k in ACCOUNT_FIELDS})
    audit.log(actor=actor, action="treasury.account_created", obj=acc, entity_id=entity_id,
              data={"code": code, "kind": kind, "currency": currency})
    return acc


@transaction.atomic
def update_account(*, actor, account: CashAccount, **fields) -> CashAccount:
    ensure_perm(actor, P.ADMIN, entity_id=account.entity_id)
    changed = []
    for key in ACCOUNT_FIELDS:
        if key in fields:
            value = fields[key]
            if key == "overdraft_limit":
                value = parse_amount(value or 0, key, allow_negative=False)
            setattr(account, key, value.strip() if isinstance(value, str) else value)
            changed.append(key)
    account.updated_by = actor
    account.save()
    audit.log(actor=actor, action="treasury.account_updated", obj=account, entity_id=account.entity_id,
              data={"fields": changed})                       # values not logged: the number is sensitive
    return account


@transaction.atomic
def close_account(*, actor, account: CashAccount) -> CashAccount:
    """RG07."""
    ensure_perm(actor, P.ADMIN, entity_id=account.entity_id)
    if balance(account) != 0:
        raise _invalid("account", _("Bring the balance to zero before closing the account."))
    account.closed_at = timezone.now()
    account.save(update_fields=["closed_at"])
    audit.log(actor=actor, action="treasury.account_closed", obj=account, entity_id=account.entity_id)
    return account


def balance(account: CashAccount, on: dt.date | None = None) -> Decimal:
    qs = account.movements.filter(state=CashMovement.State.RECORDED)
    if on is not None:
        qs = qs.filter(date__lte=on)
    return account.opening_balance + (qs.aggregate(s=Sum("amount"))["s"] or ZERO)


# ---- F02 Movements -------------------------------------------------------------------------------

def _category(entity_id: int, code: str) -> MovementCategory | None:
    if not code:
        return None
    cat = MovementCategory.objects.filter(entity_id=entity_id, code=code, is_active=True).first()
    if cat is None:
        raise _invalid("category", _("Unknown category: %(code)s.") % {"code": code})
    return cat


def _check_funds(account: CashAccount, amount: Decimal) -> None:
    """RG02 — checked under a row lock on the account."""
    if amount >= 0:
        return
    is_cash = account.kind == CashAccount.Kind.CASH
    if is_cash and S.allow_negative_cash(account.entity_id):
        return
    after = balance(account) + amount
    if after < (ZERO if is_cash else -account.overdraft_limit):
        raise _invalid("amount", _("Insufficient funds: the balance would be %(balance)s %(currency)s.")
                       % {"balance": after, "currency": account.currency})


def _record(*, actor, account: CashAccount, date: dt.date, amount: Decimal, label: str, category=None,
            counterparty: str = "", reference: str = "", transfer=None, source: str = "",
            source_ref: str = "") -> CashMovement:
    if not account.is_active:
        raise _invalid("account", _("This account is closed."))                                   # RG07
    if date < account.opening_date:
        raise _invalid("date", _("The date is before the opening of the account."))
    amount = round_money(amount, account.currency)
    if amount == 0:
        raise _invalid("amount", _("The amount cannot be zero."))
    if not label.strip():
        raise _invalid("label", _("This field is required."))
    CashAccount.objects.select_for_update().filter(pk=account.pk).first()
    _check_funds(account, amount)
    m = CashMovement.objects.create(entity_id=account.entity_id, account=account, date=date, amount=amount,
                                    label=label.strip()[:200], category=category, counterparty=counterparty[:200],
                                    reference=reference[:100], transfer=transfer, source=source,
                                    source_ref=source_ref, created_by=actor)
    audit.log(actor=actor, action="treasury.movement_recorded", obj=m, entity_id=account.entity_id,
              data={"account": account.code, "amount": str(amount)})
    events.emit(events.RECORDED, movement_id=str(m.pk), entity_id=account.entity_id, account_id=str(account.pk),
                account_code=account.code, account_kind=account.kind, ledger_account=account.ledger_account,
                currency=account.currency, date=date.isoformat(), amount=str(amount), label=m.label,
                category=category.code if category else "", category_account=category.account_code if category
                else "", counterparty=m.counterparty, reference=m.reference, source=source, source_ref=source_ref,
                transfer_id=str(transfer.pk) if transfer else None)
    return m


@transaction.atomic
def record_movement(*, actor, account: CashAccount, date: dt.date, amount, label: str, category_code: str = "",
                    counterparty: str = "", reference: str = "", source: str = "",
                    source_ref: str = "") -> CashMovement:
    """F02.1 — public interface. Signed amount: positive in, negative out. `actor=None` for other modules
    (they check their own rights). Idempotent on (source, source_ref)."""
    if actor is not None:
        ensure_perm(actor, P.RECORD, entity_id=account.entity_id)
    if source and source_ref:
        existing = CashMovement.objects.filter(account=account, source=source, source_ref=source_ref,
                                               state=CashMovement.State.RECORDED).first()
        if existing is not None:
            return existing
    return _record(actor=actor, account=account, date=date, amount=parse_amount(amount, "amount"), label=label,
                   category=_category(account.entity_id, category_code), counterparty=counterparty,
                   reference=reference, source=source, source_ref=source_ref)


@transaction.atomic
def cancel_movement(*, actor, movement: CashMovement, reason: str) -> CashMovement:
    """F02.2 — RG01."""
    if actor is not None:
        ensure_perm(actor, P.RECORD, entity_id=movement.entity_id)
    movement = CashMovement.objects.select_for_update().get(pk=movement.pk)
    if movement.state != CashMovement.State.RECORDED:
        raise InvalidTransition(movement.state, "cancel")
    if movement.reconciled_at:
        raise _invalid("movement", _("A reconciled movement cannot be cancelled: unmatch it first."))
    if movement.transfer_id:
        raise _invalid("movement", _("Cancel the internal transfer instead."))
    if not reason.strip():
        raise _invalid("reason", _("Give the reason of the cancellation."))
    if movement.amount > 0:
        _check_funds(movement.account, -movement.amount)
    movement.state, movement.cancel_reason = CashMovement.State.CANCELLED, reason.strip()[:300]
    movement.updated_by = actor
    movement.save()
    audit.log(actor=actor, action="treasury.movement_cancelled", obj=movement, entity_id=movement.entity_id,
              data={"reason": movement.cancel_reason})
    events.emit(events.CANCELLED, movement_id=str(movement.pk), entity_id=movement.entity_id,
                reason=movement.cancel_reason)
    return movement


# ---- F03 Internal transfers ----------------------------------------------------------------------

@transaction.atomic
def request_transfer(*, actor, source: CashAccount, target: CashAccount, date: dt.date, amount, label: str = "",
                     rate=None) -> InternalTransfer:
    """F03.1 — RG03. Done at once under the threshold P02; otherwise waits for another person."""
    ensure_perm(actor, P.RECORD, entity_id=source.entity_id)
    if source.entity_id != target.entity_id or source.pk == target.pk:
        raise _invalid("target", _("Choose another account of the same entity."))
    value = round_money(parse_amount(amount, "amount", allow_negative=False), source.currency)
    if value <= 0:
        raise _invalid("amount", _("The amount must be positive."))
    if source.currency == target.currency:
        received = value
    else:
        if rate in (None, ""):
            raise _invalid("rate", _("Give the exchange rate between the two currencies."))
        received = round_money(value * parse_amount(rate, "rate", allow_negative=False), target.currency)
    tr = InternalTransfer.objects.create(entity_id=source.entity_id, source=source, target=target, date=date,
                                         amount=value, target_amount=received, created_by=actor,
                                         label=(label or _("Transfer %(a)s → %(b)s") % {"a": source.code,
                                                                                         "b": target.code})[:200])
    audit.log(actor=actor, action="treasury.transfer_requested", obj=tr, entity_id=tr.entity_id,
              data={"amount": str(value), "from": source.code, "to": target.code})
    threshold = S.approval_threshold(source.entity_id)
    if not threshold or value < threshold:
        _execute(tr, actor)
    return tr


def _execute(tr: InternalTransfer, actor) -> None:
    cat = MovementCategory.objects.filter(entity_id=tr.entity_id, code="transfer").first()
    _record(actor=actor, account=tr.source, date=tr.date, amount=-tr.amount, label=tr.label, category=cat,
            transfer=tr)
    _record(actor=actor, account=tr.target, date=tr.date, amount=tr.target_amount, label=tr.label, category=cat,
            transfer=tr)
    tr.state, tr.decided_by, tr.decided_at = InternalTransfer.State.DONE, actor, timezone.now()
    tr.save(update_fields=["state", "decided_by", "decided_at"])
    events.emit(events.TRANSFER_DONE, transfer_id=str(tr.pk), entity_id=tr.entity_id, amount=str(tr.amount),
                source=tr.source.code, target=tr.target.code)


@transaction.atomic
def decide_transfer(*, actor, transfer: InternalTransfer, approve: bool, reason: str = "") -> InternalTransfer:
    """F03.2 — SoD1: the requester does not approve their own transfer."""
    ensure_perm(actor, P.APPROVE, entity_id=transfer.entity_id)
    tr = InternalTransfer.objects.select_for_update().get(pk=transfer.pk)
    if tr.state != InternalTransfer.State.PENDING:
        raise InvalidTransition(tr.state, "approve" if approve else "reject")
    if tr.created_by_id == actor.pk:
        raise PermissionDenied("treasury.approve_own_transfer")
    if approve:
        _execute(tr, actor)
    else:
        if not reason.strip():
            raise _invalid("reason", _("Give the reason of the refusal."))
        tr.state, tr.decided_by, tr.decided_at, tr.reason = (InternalTransfer.State.REJECTED, actor, timezone.now(),
                                                             reason.strip()[:300])
        tr.save(update_fields=["state", "decided_by", "decided_at", "reason"])
    audit.log(actor=actor, action="treasury.transfer_" + ("approved" if approve else "rejected"), obj=tr,
              entity_id=tr.entity_id, data={"reason": reason})
    return tr


# ---- F04 Statements (interoperability) -----------------------------------------------------------

def _date(text: str) -> dt.date:
    text = text.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d/%m/%y", "%d.%m.%Y", "%Y%m%d"):
        try:
            return dt.datetime.strptime(text[:10] if fmt != "%Y%m%d" else text[:8], fmt).date()
        except ValueError:
            continue
    raise ValueError(text)


def parse_csv(content: str) -> list[dict]:
    """date;label;amount[;reference] — or debit and credit columns. Header optional; ; or , separator."""
    sample = content[:2048]
    delimiter = ";" if sample.count(";") >= sample.count(",") else ","
    rows = [r for r in csv.reader(io.StringIO(content), delimiter=delimiter) if any(c.strip() for c in r)]
    if not rows:
        return []
    header = [c.strip().lower() for c in rows[0]]
    names = {"date": ("date", "date opération", "date operation", "booking date"),
             "label": ("label", "libellé", "libelle", "description", "memo"),
             "amount": ("amount", "montant"), "debit": ("debit", "débit"), "credit": ("credit", "crédit"),
             "reference": ("reference", "référence", "ref")}
    cols = {k: next((i for i, h in enumerate(header) if h in v), None) for k, v in names.items()}
    if cols["date"] is None:
        cols, data = {"date": 0, "label": 1, "amount": 2, "debit": None, "credit": None, "reference": 3}, rows
    else:
        data = rows[1:]
    out = []
    for n, r in enumerate(data, start=2 if data is not rows else 1):
        try:
            def cell(key, r=r):
                i = cols.get(key)
                return r[i].strip() if i is not None and i < len(r) else ""
            if cols.get("amount") is not None:
                amount = parse_amount(cell("amount"), "amount")
            else:
                amount = parse_amount(cell("credit") or 0, "credit") - parse_amount(cell("debit") or 0, "debit")
            out.append({"date": _date(cell("date")), "label": cell("label") or "—", "amount": amount,
                        "reference": cell("reference"), "external_id": ""})
        except (ValueError, ValidationError, IndexError):
            raise _invalid("file", _("Line %(n)s cannot be read.") % {"n": n}) from None
    return out


_OFX_TX = re.compile(r"<STMTTRN>(.*?)(?:</STMTTRN>|(?=<STMTTRN>)|(?=</BANKTRANLIST>))", re.S | re.I)


def _ofx_field(block: str, tag: str) -> str:
    m = re.search(rf"<{tag}>([^<\r\n]*)", block, re.I)
    return m.group(1).strip() if m else ""


def parse_ofx(content: str) -> list[dict]:
    out = []
    for block in _OFX_TX.findall(content):
        try:
            out.append({"date": _date(_ofx_field(block, "DTPOSTED")[:8]),
                        "amount": parse_amount(_ofx_field(block, "TRNAMT"), "amount"),
                        "label": (_ofx_field(block, "NAME") or _ofx_field(block, "MEMO") or "—")[:300],
                        "reference": _ofx_field(block, "CHECKNUM") or _ofx_field(block, "REFNUM"),
                        "external_id": _ofx_field(block, "FITID")})
        except (ValueError, ValidationError):
            raise _invalid("file", _("A transaction of the OFX file cannot be read.")) from None
    if not out and "<OFX>" not in content.upper():
        raise _invalid("file", _("This is not an OFX file."))
    return out


def _fingerprint(row: dict) -> str:
    raw = f"{row['date'].isoformat()}|{row['amount']}|{row['label']}|{row.get('reference', '')}"
    return "h:" + hashlib.sha256(raw.encode()).hexdigest()[:40]


@transaction.atomic
def import_statement(*, actor, account: CashAccount, content: str, fmt: str, file_name: str = "",
                     end_balance=None, dry_run: bool = False) -> dict:
    """F04.1 — RG04. `dry_run` returns the report without writing anything."""
    ensure_perm(actor, P.RECONCILE, entity_id=account.entity_id)
    if fmt not in ("csv", "ofx"):
        raise _invalid("format", _("Choose CSV or OFX."))
    rows = parse_ofx(content) if fmt == "ofx" else parse_csv(content)
    seen: dict[str, int] = {}
    for row in rows:
        fid = row["external_id"] or _fingerprint(row)
        seen[fid] = seen.get(fid, 0) + 1
        row["external_id"] = fid if seen[fid] == 1 else f"{fid}#{seen[fid]}"     # same line twice in one file
        row["amount"] = round_money(row["amount"], account.currency)
    existing = set(StatementLine.objects.filter(account=account, external_id__in=[r["external_id"] for r in rows])
                   .values_list("external_id", flat=True))
    new = [r for r in rows if r["external_id"] not in existing]
    report: dict[str, int | str] = {"lines": len(rows), "new": len(new), "duplicates": len(rows) - len(new),
                                    "matched": 0, "created": 0}
    if dry_run or not new:
        return report
    st = BankStatement.objects.create(entity_id=account.entity_id, account=account, format=fmt, file_name=file_name,
                                      date=max(r["date"] for r in new), created_by=actor,
                                      end_balance=parse_amount(end_balance, "end_balance") if end_balance not in
                                      (None, "") else None)
    StatementLine.objects.bulk_create(StatementLine(statement=st, account=account, date=r["date"], amount=r["amount"],
                                                    label=r["label"][:300], reference=r["reference"][:100],
                                                    external_id=r["external_id"]) for r in new)
    audit.log(actor=actor, action="treasury.statement_imported", obj=st, entity_id=account.entity_id,
              data={"lines": len(new), "file": file_name})
    report.update(auto_reconcile(actor=actor, account=account))
    report["statement_id"] = str(st.pk)
    events.emit(events.STATEMENT_IMPORTED, statement_id=str(st.pk), entity_id=account.entity_id,
                account=account.code, lines=len(new))
    return report


# ---- F05 Reconciliation --------------------------------------------------------------------------

def _match(line: StatementLine, movement: CashMovement, actor) -> None:
    line.movement = movement
    line.save(update_fields=["movement"])
    movement.reconciled_at = timezone.now()
    movement.save(update_fields=["reconciled_at"])
    events.emit(events.RECONCILED, entity_id=movement.entity_id, movement_id=str(movement.pk), line_id=line.pk)


@transaction.atomic
def auto_reconcile(*, actor, account: CashAccount) -> dict:
    """F05.1 — RG05."""
    ensure_perm(actor, P.RECONCILE, entity_id=account.entity_id)
    tolerance = dt.timedelta(days=S.date_tolerance(account.entity_id))
    rules = list(MatchingRule.objects.filter(entity_id=account.entity_id, is_active=True).filter(
        Q(account__isnull=True) | Q(account=account)).select_related("category"))
    matched = created = 0
    for line in StatementLine.objects.filter(account=account, movement__isnull=True).order_by("date", "id"):
        candidate = CashMovement.objects.filter(
            account=account, state=CashMovement.State.RECORDED, reconciled_at__isnull=True, amount=line.amount,
            date__range=(line.date - tolerance, line.date + tolerance)).order_by("date").first()
        if candidate is not None:
            _match(line, candidate, actor)
            matched += 1
            continue
        rule = next((r for r in rules if r.contains.lower() in line.label.lower()), None)
        if rule is not None and line.date >= account.opening_date:
            try:
                m = _record(actor=actor, account=account, date=line.date, amount=line.amount, label=line.label,
                            category=rule.category, counterparty=rule.counterparty, reference=line.reference)
            except ValidationError:
                continue                       # e.g. insufficient funds: left for manual handling
            _match(line, m, actor)
            created += 1
    if matched or created:
        audit.log(actor=actor, action="treasury.auto_reconciled", obj=account, entity_id=account.entity_id,
                  data={"matched": matched, "created": created})
    return {"matched": matched, "created": created}


@transaction.atomic
def reconcile_line(*, actor, line: StatementLine, movement: CashMovement | None = None,
                   category_code: str = "") -> StatementLine:
    """F05.2 — match by hand, or create the movement from the line (bank fees…)."""
    ensure_perm(actor, P.RECONCILE, entity_id=line.account.entity_id)
    if line.movement_id:
        raise _invalid("line", _("This line is already reconciled."))
    if movement is None:
        movement = _record(actor=actor, account=line.account, date=line.date, amount=line.amount, label=line.label,
                           category=_category(line.account.entity_id, category_code), reference=line.reference)
    elif (movement := CashMovement.objects.select_for_update().get(pk=movement.pk)) and (
            movement.account_id != line.account_id or movement.amount != line.amount or movement.reconciled_at
          or movement.state != CashMovement.State.RECORDED):
        raise _invalid("movement", _("Choose an open movement of the same account and amount."))
    _match(line, movement, actor)
    audit.log(actor=actor, action="treasury.reconciled", obj=movement, entity_id=movement.entity_id,
              data={"line": line.pk})
    return line


@transaction.atomic
def unreconcile_line(*, actor, line: StatementLine) -> StatementLine:
    ensure_perm(actor, P.RECONCILE, entity_id=line.account.entity_id)
    if line.movement_id:
        CashMovement.objects.filter(pk=line.movement_id).update(reconciled_at=None)
        audit.log(actor=actor, action="treasury.unreconciled", obj=line.statement, entity_id=line.account.entity_id,
                  data={"line": line.pk})
        line.movement = None
        line.save(update_fields=["movement"])
    return line


# ---- F06 Cash count ------------------------------------------------------------------------------

@transaction.atomic
def count_cash(*, actor, account: CashAccount, lines: list[tuple[str, int]] | None = None, counted=None,
               reason: str = "", date: dt.date | None = None) -> CashCount:
    """F06 — RG06. Denominations × quantities, or a counted total."""
    ensure_perm(actor, P.COUNT, entity_id=account.entity_id)
    if account.kind != CashAccount.Kind.CASH:
        raise _invalid("account", _("A cash count is made on a cash register."))
    date = date or timezone.localdate()
    parsed: list[tuple[Decimal, int]] = []
    if lines:
        for i, (denom, qty) in enumerate(lines):
            value = parse_amount(denom, f"lines.{i}.denomination", allow_negative=False)
            if int(qty) < 0:
                raise _invalid(f"lines.{i}.quantity", _("The quantity cannot be negative."))
            parsed.append((value, int(qty)))
        total = sum((d * q for d, q in parsed), ZERO)
    elif counted not in (None, ""):
        total = parse_amount(counted, "counted", allow_negative=False)
    else:
        raise _invalid("counted", _("Count the cash: denominations or total."))
    total = round_money(total, account.currency)
    expected = balance(account, date)
    diff = total - expected
    if diff and abs(diff) > S.reason_threshold(account.entity_id) and not reason.strip():
        raise _invalid("reason", _("Explain the difference of %(diff)s %(currency)s.")
                       % {"diff": diff, "currency": account.currency})
    cc = CashCount.objects.create(entity_id=account.entity_id, account=account, date=date, expected=expected,
                                  counted=total, difference=diff, reason=reason.strip()[:300], created_by=actor)
    CashCountLine.objects.bulk_create(CashCountLine(count=cc, denomination=d, quantity=q) for d, q in parsed)
    if diff:
        cat = MovementCategory.objects.filter(entity_id=account.entity_id, code="cash_difference").first()
        # the balance after adjustment equals the counted total, never negative
        cc.adjustment = _record(actor=actor, account=account, date=date, amount=diff, category=cat,
                                label=_("Cash difference of %(date)s") % {"date": date.isoformat()},
                                reference=str(cc.pk)[:8])
        cc.save(update_fields=["adjustment"])
    audit.log(actor=actor, action="treasury.cash_counted", obj=cc, entity_id=account.entity_id,
              data={"expected": str(expected), "counted": str(total), "difference": str(diff)})
    events.emit(events.COUNT_CLOSED, entity_id=account.entity_id, count_id=str(cc.pk), account=account.code,
                difference=str(diff))
    return cc


def denominations(account: CashAccount) -> list[str]:
    from omni.core.packs import finance_data
    data = finance_data(account.entity_id)
    return list(getattr(data, "DENOMINATIONS", {}).get(account.currency, [])) if data else []


# ---- F07 Position and forecast -------------------------------------------------------------------

@transaction.atomic
def add_forecast(*, actor, entity_id: int, date: dt.date, amount, label: str, account: CashAccount | None = None,
                 source: str = "", source_ref: str = "") -> ForecastItem:
    """Public interface: other modules announce expected receipts and payments (idempotent on source_ref)."""
    if actor is not None:
        ensure_perm(actor, P.RECORD, entity_id=entity_id)
    value = parse_amount(amount, "amount")
    if source and source_ref:
        item, _c = ForecastItem.objects.update_or_create(entity_id=entity_id, source=source, source_ref=source_ref,
                                                         defaults={"date": date, "amount": value, "label": label,
                                                                   "account": account})
        return item
    return ForecastItem.objects.create(entity_id=entity_id, date=date, amount=value, label=label[:200],
                                       account=account, created_by=actor)


def entity_currency(entity_id: int) -> str:
    from omni.core.models import Entity
    return Entity.objects.values_list("currency", flat=True).get(pk=entity_id)


def position(entity_id: int, on: dt.date | None = None, horizon_days: int = 90) -> dict:
    """R01 position per account and currency, R02 forecast at 30/60/90 days (open forecast items)."""
    on = on or timezone.localdate()
    accounts = []
    totals: dict[str, Decimal] = {}
    for acc in CashAccount.objects.filter(entity_id=entity_id, closed_at__isnull=True).order_by("code"):
        bal = balance(acc, on)
        totals[acc.currency] = totals.get(acc.currency, ZERO) + bal
        accounts.append({"id": str(acc.pk), "code": acc.code, "name": acc.name, "kind": acc.kind,
                         "currency": acc.currency, "balance": str(round_money(bal, acc.currency)),
                         "unreconciled": StatementLine.objects.filter(account=acc, movement__isnull=True).count()})
    items = ForecastItem.objects.filter(entity_id=entity_id, done=False, date__gt=on,
                                        date__lte=on + dt.timedelta(days=horizon_days))
    forecast = []
    for days in (30, 60, 90):
        if days > horizon_days:
            break
        flow = items.filter(date__lte=on + dt.timedelta(days=days)).aggregate(s=Sum("amount"))["s"] or ZERO
        forecast.append({"days": days, "flow": str(round_money(flow, entity_currency(entity_id)))})
    return {"date": on.isoformat(), "accounts": accounts,
            "totals": {k: str(round_money(v, k)) for k, v in totals.items()},
            "forecast": forecast}
