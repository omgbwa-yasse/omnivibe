"""Services of module 25 (docs/SPEC.md). Public interface for other modules and add-ons:
`post_entry`, `reverse_entry`, `primary_ledger`, `account_by_code`.

RG01 a posted entry is balanced: total debit = total credit in the ledger currency, at least two lines;
RG02 a posted entry is never modified nor deleted; only a reversal entry corrects it, once;
RG03 no entry (draft or posted) dated in a closed period, nor outside an open fiscal year;
RG04 numbers are given at posting, without gap, per journal and year (P02);
RG05 customer and supplier accounts require a partner on the line;
RG06 the author does not post their own entry when P01 is on;
RG07 lines use active accounts of the journal's ledger; a line is either debit or credit, never negative;
RG08 a matching groups posted lines of one reconcilable account whose balance is zero;
RG09 a period is closed only without drafts; a closed fiscal year cannot be reopened;
RG10 year-end closing: income and expense balances go to the result account, then the balance sheet accounts
     are carried forward to the next year (opening entry);
RG11 foreign-currency lines: amount in the ledger currency = amount in currency × rate of the entry;
     revaluation at a date posts the unrealised differences against the exchange accounts (P07, P08).
"""
from __future__ import annotations

import calendar
import datetime as dt
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max, Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit, sequences
from omni.core.currencies import parse_amount, round_money, valid_code
from omni.core.errors import InvalidTransition
from omni.core.models import Entity
from omni.core.packs import finance_data
from omni.core.permissions import PermissionDenied, ensure_perm, has_perm

from . import events
from . import permissions as P
from . import settings as S
from .models import (
    Account,
    CurrencyRate,
    FiscalYear,
    Journal,
    JournalEntry,
    JournalLine,
    Ledger,
    Period,
    Reconciliation,
)

ZERO = Decimal(0)


def _invalid(field_name: str, message: str) -> ValidationError:
    return ValidationError({field_name: [message]})


def _actor_id(actor) -> int | None:
    return getattr(actor, "pk", None)


# ---- Ledger, chart, journals, fiscal years (F01, F02) -------------------------------------------

def primary_ledger(entity_id: int) -> Ledger:
    ledger = Ledger.objects.filter(entity_id=entity_id, is_primary=True).first() or \
        Ledger.objects.filter(entity_id=entity_id).first()
    if ledger is None:
        raise _invalid("ledger", _("The accounting is not set up for this entity."))
    return ledger


def account_by_code(ledger: Ledger, code: str) -> Account:
    account = Account.objects.filter(ledger=ledger, code=code).first()
    if account is None:
        raise _invalid("account", _("Unknown account: %(code)s.") % {"code": code})
    if not account.is_active:
        raise _invalid("account", _("The account %(code)s is inactive.") % {"code": code})
    return account


def _months_after(day: dt.date, months: int) -> dt.date:
    """Last day of the month `months` after the month of `day` (0 = same month)."""
    y, m = divmod(day.month - 1 + months, 12)
    year, month = day.year + y, m + 1
    return dt.date(year, month, calendar.monthrange(year, month)[1])


@transaction.atomic
def open_fiscal_year(*, actor, ledger: Ledger, start: dt.date, months: int = 12, name: str = "") -> FiscalYear:
    """F02.1 — 12 months by default; 1 to 24 for a first or last year. Monthly periods."""
    if actor is not None:
        ensure_perm(actor, P.ADMIN, entity_id=ledger.entity_id)
    if not 1 <= months <= 24:
        raise _invalid("months", _("A fiscal year lasts 1 to 24 months."))
    if start.day != 1:
        raise _invalid("start", _("A fiscal year starts on the first day of a month."))
    end = _months_after(start, months - 1)
    if FiscalYear.objects.filter(ledger=ledger, start__lte=end, end__gte=start).exists():
        raise _invalid("start", _("This fiscal year overlaps another one."))
    fy = FiscalYear.objects.create(entity_id=ledger.entity_id, ledger=ledger, start=start, end=end,
                                   name=name or (str(start.year) if start.month == 1 and months == 12
                                                 else f"{start:%Y-%m}/{end:%Y-%m}"), created_by=actor)
    for i in range(months):
        p_start = start if i == 0 else _months_after(start, i - 1) + dt.timedelta(days=1)
        Period.objects.create(fiscal_year=fy, start=p_start, end=_months_after(start, i))
    audit.log(actor=actor, action="accounting.fiscal_year_opened", obj=fy, entity_id=ledger.entity_id,
              data={"start": start.isoformat(), "end": end.isoformat()})
    return fy


@transaction.atomic
def install_defaults(*, entity_id: int, actor=None) -> dict[str, int]:
    """T11 — primary ledger, chart, journals and the current fiscal year from the country pack. Idempotent;
    never overwrites what the entity changed. Without pack: an empty ledger in the entity currency."""
    if actor is not None:
        ensure_perm(actor, P.ADMIN, entity_id=entity_id)
    entity = Entity.objects.get(pk=entity_id)
    data = finance_data(entity)
    counts = {"ledgers": 0, "accounts": 0, "journals": 0, "fiscal_years": 0}
    ledger, created = Ledger.objects.get_or_create(entity_id=entity_id, code="main", defaults={
        "name": _("General ledger"), "framework": getattr(data, "FRAMEWORK", "custom"), "currency": entity.currency})
    counts["ledgers"] += created
    if data is not None:
        by_code = {a.code: a for a in ledger.accounts.all()}
        for code, name, kind, nature, parent in data.ACCOUNTS:
            if code not in by_code:
                by_code[code] = Account.objects.create(
                    entity_id=entity_id, ledger=ledger, code=code, name=name, kind=kind, nature=nature,
                    parent=by_code.get(parent), reconcilable=nature in ("receivable", "payable", "bank", "cash",
                                                                        "transfer"))
                counts["accounts"] += 1
        for code, name, kind, default in data.JOURNALS:
            _j, created = Journal.objects.get_or_create(entity_id=entity_id, ledger=ledger, code=code, defaults={
                "name": name, "kind": kind, "default_account": by_code.get(default)})
            counts["journals"] += created
    today = timezone.localdate()
    if not FiscalYear.objects.filter(ledger=ledger, start__lte=today, end__gte=today).exists():
        month = S.start_month(entity_id)
        start = dt.date(today.year if today.month >= month else today.year - 1, month, 1)
        open_fiscal_year(actor=None, ledger=ledger, start=start)
        counts["fiscal_years"] += 1
    if any(counts.values()):
        events.emit(events.DEFAULTS_INSTALLED, entity_id=entity_id, **counts)
    return counts


@transaction.atomic
def create_account(*, actor, ledger: Ledger, code: str, name: str, kind: str, nature: str = "other",
                   parent_code: str = "", reconcilable: bool | None = None) -> Account:
    """F01.1 — a sub-account under the pack chart, or any account of a custom chart."""
    ensure_perm(actor, P.ADMIN, entity_id=ledger.entity_id)
    code = code.strip()
    if not code or not code.replace(".", "").isalnum():
        raise _invalid("code", _("Use letters and digits only."))
    if Account.objects.filter(ledger=ledger, code=code).exists():
        raise _invalid("code", _("This account number already exists."))
    if kind not in Account.Kind.values:
        raise _invalid("kind", _("Unknown kind."))
    if nature not in Account.Nature.values:
        raise _invalid("nature", _("Unknown nature."))
    parent = None
    if parent_code:
        parent = Account.objects.filter(ledger=ledger, code=parent_code).first()
        if parent is None:
            raise _invalid("parent_code", _("Unknown account: %(code)s.") % {"code": parent_code})
    if not name.strip():
        raise _invalid("name", _("This field is required."))
    account = Account.objects.create(
        entity_id=ledger.entity_id, ledger=ledger, code=code, name=name.strip(), kind=kind, nature=nature,
        parent=parent, created_by=actor,
        reconcilable=reconcilable if reconcilable is not None else nature in ("receivable", "payable", "bank",
                                                                              "cash", "transfer"))
    audit.log(actor=actor, action="accounting.account_created", obj=account, entity_id=ledger.entity_id,
              data={"code": code})
    return account


@transaction.atomic
def update_account(*, actor, account: Account, **fields) -> Account:
    """F01.2 — name, reconcilable, active. The number and kind are fixed once the account is used."""
    ensure_perm(actor, P.ADMIN, entity_id=account.entity_id)
    used = account.lines.exists()
    for key in ("code", "kind"):
        if key in fields and fields[key] != getattr(account, key) and used:
            raise _invalid(key, _("This account already has entries: it cannot change."))
    if fields.get("reconcilable") is False and account.lines.filter(matching__isnull=False).exists():
        raise _invalid("reconcilable", _("Some lines of this account are matched."))
    for key in ("name", "code", "kind", "nature", "reconcilable", "is_active"):
        if key in fields:
            setattr(account, key, fields[key].strip() if isinstance(fields[key], str) else fields[key])
    account.updated_by = actor
    account.save()
    audit.log(actor=actor, action="accounting.account_updated", obj=account, entity_id=account.entity_id,
              data={k: str(v) for k, v in fields.items()})
    return account


@transaction.atomic
def save_journal(*, actor, ledger: Ledger, code: str, name: str, kind: str, default_account_code: str = "",
                 journal: Journal | None = None, is_active: bool = True) -> Journal:
    ensure_perm(actor, P.ADMIN, entity_id=ledger.entity_id)
    if kind not in Journal.Kind.values:
        raise _invalid("kind", _("Unknown kind."))
    default = account_by_code(ledger, default_account_code) if default_account_code else None
    if journal is None:
        if Journal.objects.filter(ledger=ledger, code=code.strip().upper()).exists():
            raise _invalid("code", _("This code is already used."))
        journal = Journal(entity_id=ledger.entity_id, ledger=ledger, code=code.strip().upper(), created_by=actor)
    elif journal.kind != kind and journal.entries.exists():
        raise _invalid("kind", _("This journal already has entries: its kind cannot change."))
    if not journal.code or not name.strip():
        raise _invalid("name", _("This field is required."))
    journal.name, journal.kind, journal.default_account, journal.is_active = name.strip(), kind, default, is_active
    journal.save()
    audit.log(actor=actor, action="accounting.journal_saved", obj=journal, entity_id=ledger.entity_id,
              data={"code": journal.code, "kind": kind})
    return journal


# ---- Exchange rates (F07) ------------------------------------------------------------------------

@transaction.atomic
def set_rate(*, actor, entity_id: int, currency: str, date: dt.date, rate) -> CurrencyRate:
    ensure_perm(actor, P.ADMIN, entity_id=entity_id)
    currency = currency.upper()
    if not valid_code(currency):
        raise _invalid("currency", _("Enter a 3-letter ISO 4217 currency code."))
    value = parse_amount(rate, "rate", allow_negative=False)
    if value <= 0:
        raise _invalid("rate", _("The rate must be positive."))
    obj, _c = CurrencyRate.objects.update_or_create(entity_id=entity_id, currency=currency, date=date,
                                                    defaults={"rate": value})
    audit.log(actor=actor, action="accounting.rate_set", obj=obj, entity_id=entity_id,
              data={"currency": currency, "date": date.isoformat(), "rate": str(value)})
    return obj


def rate_on(entity_id: int, currency: str, on: dt.date) -> Decimal:
    r = CurrencyRate.objects.filter(entity_id=entity_id, currency=currency.upper(), date__lte=on).order_by(
        "-date").values_list("rate", flat=True).first()
    if r is None:
        raise _invalid("rate", _("No exchange rate for %(currency)s on or before %(date)s.")
                       % {"currency": currency, "date": on.isoformat()})
    return r


# ---- Entries (F03, F04) --------------------------------------------------------------------------

@dataclass
class LineIn:
    account: str                       # account number
    debit: Decimal = ZERO              # in the entry currency
    credit: Decimal = ZERO
    label: str = ""
    partner_ref: str = ""
    partner_name: str = ""
    due_date: dt.date | None = None
    tax_code: str = ""
    tax_base: Decimal | None = None


def _period_for(ledger: Ledger, on: dt.date) -> Period:
    period = Period.objects.select_related("fiscal_year").filter(
        fiscal_year__ledger=ledger, start__lte=on, end__gte=on).first()
    if period is None:
        raise _invalid("date", _("No fiscal year is open on %(date)s.") % {"date": on.isoformat()})
    if period.state == Period.State.CLOSED or period.fiscal_year.state == FiscalYear.State.CLOSED:   # RG03
        raise _invalid("date", _("The period of %(date)s is closed.") % {"date": on.isoformat()})
    return period


def _build_lines(entry: JournalEntry, lines: list[LineIn]) -> list[JournalLine]:
    if len(lines) < 2:
        raise _invalid("lines", _("An entry has at least two lines."))
    out = []
    accounts: dict[str, Account] = {}
    for i, ln in enumerate(lines):
        if ln.account not in accounts:
            try:
                accounts[ln.account] = account_by_code(entry.ledger, ln.account)                       # RG07
            except ValidationError as e:
                raise ValidationError({f"lines.{i}.account": e.messages}) from None
        debit, credit = Decimal(ln.debit or 0), Decimal(ln.credit or 0)
        if debit < 0 or credit < 0 or (debit and credit) or not (debit or credit):
            raise _invalid(f"lines.{i}.debit", _("Enter either a debit or a credit, positive."))
        account = accounts[ln.account]
        if account.needs_partner and not (ln.partner_ref or ln.partner_name):                     # RG05
            raise _invalid(f"lines.{i}.partner_name", _("A partner is required on account %(code)s.")
                           % {"code": account.code})
        in_currency = debit - credit
        out.append(JournalLine(
            entry=entry, account=account, label=ln.label[:200] or entry.label, partner_ref=ln.partner_ref,
            partner_name=ln.partner_name, due_date=ln.due_date, tax_code=ln.tax_code, tax_base=ln.tax_base,
            debit=round_money(debit * entry.rate, entry.ledger.currency),
            credit=round_money(credit * entry.rate, entry.ledger.currency), amount_currency=in_currency))
    return out


def _check_balanced(entry: JournalEntry, lines: list[JournalLine]) -> None:
    """RG01 — balanced in the document currency; a conversion rounding difference goes to the largest line."""
    if sum((ln.amount_currency for ln in lines), ZERO) != 0:
        raise _invalid("lines", _("The entry is not balanced: total debit %(d)s, total credit %(c)s.")
                       % {"d": sum((ln.amount_currency for ln in lines if ln.amount_currency > 0), ZERO),
                          "c": -sum((ln.amount_currency for ln in lines if ln.amount_currency < 0), ZERO)})
    gap = sum((ln.debit - ln.credit for ln in lines), ZERO)
    if gap:
        biggest = max(lines, key=lambda ln: ln.debit + ln.credit)
        if biggest.debit:
            biggest.debit -= gap
        else:
            biggest.credit += gap


def _rate(entity_id: int, ledger: Ledger, currency: str, on: dt.date, rate) -> Decimal:
    if currency == ledger.currency:
        return Decimal(1)
    if rate not in (None, ""):
        value = parse_amount(rate, "rate", allow_negative=False)
        if value <= 0:
            raise _invalid("rate", _("The rate must be positive."))
        return value
    return rate_on(entity_id, currency, on)


@transaction.atomic
def create_entry(*, actor, journal: Journal, date: dt.date, label: str, lines: list[LineIn], reference: str = "",
                 currency: str = "", rate=None, source: str = "", source_ref: str = "",
                 kind: str = JournalEntry.Kind.NORMAL) -> JournalEntry:
    """F03.1 — draft entry. Amounts are entered in the entry currency (ledger currency by default)."""
    if actor is not None:
        ensure_perm(actor, P.ENTER, entity_id=journal.entity_id)
    if not journal.is_active:
        raise _invalid("journal", _("This journal is inactive."))
    if not label.strip():
        raise _invalid("label", _("This field is required."))
    ledger = journal.ledger
    currency = (currency or ledger.currency).upper()
    if not valid_code(currency):
        raise _invalid("currency", _("Enter a 3-letter ISO 4217 currency code."))
    entry = JournalEntry(entity_id=journal.entity_id, ledger=ledger, journal=journal, period=_period_for(ledger, date),
                         date=date, label=label.strip()[:200], reference=reference.strip()[:100], currency=currency,
                         rate=_rate(journal.entity_id, ledger, currency, date, rate), source=source,
                         source_ref=source_ref, kind=kind, created_by=actor, updated_by=actor)
    built = _build_lines(entry, lines)
    _check_balanced(entry, built)
    entry.save()
    for ln in built:
        ln.entry = entry
    JournalLine.objects.bulk_create(built)
    audit.log(actor=actor, action="accounting.entry_created", obj=entry, entity_id=entry.entity_id,
              data={"journal": journal.code, "label": entry.label})
    return entry


@transaction.atomic
def update_draft(*, actor, entry: JournalEntry, lines: list[LineIn] | None = None, **fields) -> JournalEntry:
    """F03.2 — only a draft can change (RG02)."""
    ensure_perm(actor, P.ENTER, entity_id=entry.entity_id)
    entry = JournalEntry.objects.select_for_update().get(pk=entry.pk)
    if entry.state != JournalEntry.State.DRAFT:
        raise InvalidTransition(entry.state, "edit")
    if "date" in fields:
        entry.date = fields["date"]
        entry.period = _period_for(entry.ledger, entry.date)
    for key in ("label", "reference"):
        if key in fields:
            setattr(entry, key, str(fields[key]).strip())
    if lines is not None:
        built = _build_lines(entry, lines)
        _check_balanced(entry, built)
        entry.lines.all().delete()
        JournalLine.objects.bulk_create(built)
    entry.updated_by = actor
    entry.save()
    audit.log(actor=actor, action="accounting.entry_updated", obj=entry, entity_id=entry.entity_id)
    return entry


@transaction.atomic
def delete_draft(*, actor, entry: JournalEntry) -> None:
    ensure_perm(actor, P.ENTER, entity_id=entry.entity_id)
    entry = JournalEntry.objects.select_for_update().get(pk=entry.pk)
    if entry.state != JournalEntry.State.DRAFT:
        raise InvalidTransition(entry.state, "delete")                                            # RG02
    audit.log(actor=actor, action="accounting.draft_deleted", obj=entry, entity_id=entry.entity_id,
              data={"label": entry.label})
    entry.delete()


@transaction.atomic
def post(*, actor, entry: JournalEntry) -> JournalEntry:
    """F04.1 — validate: checks, number, irreversible."""
    if actor is not None:
        ensure_perm(actor, P.POST, entity_id=entry.entity_id)
    entry = JournalEntry.objects.select_for_update().select_related("journal", "ledger").get(pk=entry.pk)
    if entry.state != JournalEntry.State.DRAFT:
        raise InvalidTransition(entry.state, "post")
    if actor is not None and S.require_other_validator(entry.entity_id) and entry.created_by_id == actor.pk:
        raise PermissionDenied("accounting.post_own_entry")                                        # RG06
    entry.period = _period_for(entry.ledger, entry.date)                                           # RG03
    lines = list(entry.lines.all())
    if sum((ln.debit - ln.credit for ln in lines), ZERO) != 0 or len(lines) < 2:                  # RG01
        raise _invalid("lines", _("The entry is not balanced."))
    entry.number = sequences.next_number(                                                          # RG04
        name=f"{S.SEQUENCE_PREFIX}.{entry.ledger.code}.{entry.journal.code}", pattern=S.numbering_pattern(
            entry.entity_id), entity=Entity.objects.get(pk=entry.entity_id), on=entry.date, reset="yearly",
        type_code=entry.journal.code)
    entry.state = JournalEntry.State.POSTED
    entry.posted_at, entry.posted_by = timezone.now(), actor
    entry.save()
    total = sum((ln.debit for ln in lines), ZERO)
    audit.log(actor=actor, action="accounting.entry_posted", obj=entry, entity_id=entry.entity_id,
              data={"number": entry.number, "total": str(total)})
    events.emit(events.POSTED, entry_id=str(entry.pk), entity_id=entry.entity_id, number=entry.number,
                journal=entry.journal.code, date=entry.date.isoformat(),
                total=str(round_money(total, entry.ledger.currency)), source=entry.source, source_ref=entry.source_ref)
    return entry


@transaction.atomic
def post_entry(*, actor, entity_id: int, journal_code: str, date: dt.date, label: str, lines: list[LineIn],
               reference: str = "", currency: str = "", rate=None, source: str = "", source_ref: str = "",
               ledger: Ledger | None = None) -> JournalEntry:
    """Public interface — create and post in one step. `actor=None` for automatic postings of other modules
    (their own rights were checked by the caller). Idempotent on (source, source_ref)."""
    ledger = ledger or primary_ledger(entity_id)
    if source and source_ref:
        existing = JournalEntry.objects.filter(ledger=ledger, source=source, source_ref=source_ref,
                                               reversal_of__isnull=True).first()
        if existing is not None:
            return existing
    journal = Journal.objects.filter(ledger=ledger, code=journal_code).first()
    if journal is None:
        raise _invalid("journal", _("Unknown journal: %(code)s.") % {"code": journal_code})
    entry = create_entry(actor=actor, journal=journal, date=date, label=label, lines=lines, reference=reference,
                         currency=currency, rate=rate, source=source, source_ref=source_ref)
    if actor is not None and S.require_other_validator(entity_id):
        return entry                                     # stays a draft: someone else validates (RG06)
    return post(actor=actor, entry=entry)


@transaction.atomic
def reverse_entry(*, actor, entry: JournalEntry, date: dt.date | None = None, label: str = "") -> JournalEntry:
    """F04.2 — RG02: mirror entry, posted, linked to the original; an entry is reversed once."""
    if actor is not None:
        ensure_perm(actor, P.POST, entity_id=entry.entity_id)
    entry = JournalEntry.objects.select_for_update().get(pk=entry.pk)
    if entry.state != JournalEntry.State.POSTED:
        raise InvalidTransition(entry.state, "reverse")
    if JournalEntry.objects.filter(reversal_of=entry).exists() or entry.reversal_of_id:
        raise InvalidTransition("reversed", "reverse")
    date = date or timezone.localdate()
    if date < entry.date:
        raise _invalid("date", _("The reversal cannot be dated before the entry."))
    rev = JournalEntry.objects.create(
        entity_id=entry.entity_id, ledger=entry.ledger, journal=entry.journal, period=_period_for(entry.ledger, date),
        date=date, label=(label or _("Reversal of %(number)s") % {"number": entry.number})[:200],
        reference=entry.number, currency=entry.currency, rate=entry.rate, source=entry.source,
        source_ref=entry.source_ref, reversal_of=entry, created_by=actor, updated_by=actor)
    JournalLine.objects.bulk_create(JournalLine(
        entry=rev, account=ln.account, label=ln.label, debit=ln.credit, credit=ln.debit,
        amount_currency=-ln.amount_currency, partner_ref=ln.partner_ref, partner_name=ln.partner_name,
        due_date=ln.due_date, tax_code=ln.tax_code, tax_base=-ln.tax_base if ln.tax_base is not None else None)
        for ln in entry.lines.all())
    rev = post(actor=None, entry=rev) if actor is None else _post_reversal(actor, rev)
    audit.log(actor=actor, action="accounting.entry_reversed", obj=entry, entity_id=entry.entity_id,
              data={"reversal": rev.number})
    events.emit(events.REVERSED, entry_id=str(entry.pk), reversal_id=str(rev.pk), entity_id=entry.entity_id,
                number=entry.number, reversal_number=rev.number)
    return rev


def _post_reversal(actor, rev: JournalEntry) -> JournalEntry:
    # A reversal is a correction decided by someone allowed to post: P01 does not apply to it.
    rev.created_by = None
    rev.save(update_fields=["created_by"])
    return post(actor=actor, entry=rev)


# ---- Matching (F05) ------------------------------------------------------------------------------

@transaction.atomic
def reconcile(*, actor, entity_id: int, line_ids: list[int]) -> Reconciliation:
    """F05.1 — RG08."""
    ensure_perm(actor, P.POST, entity_id=entity_id)
    lines = list(JournalLine.objects.select_for_update().select_related("account", "entry").filter(
        pk__in=line_ids, entry__entity_id=entity_id))
    if len(lines) < 2 or len(lines) != len(set(line_ids)):
        raise _invalid("line_ids", _("Choose at least two lines of this entity."))
    if len({ln.account_id for ln in lines}) != 1 or not lines[0].account.reconcilable:
        raise _invalid("line_ids", _("The lines must belong to one account that can be matched."))
    if any(ln.entry.state != JournalEntry.State.POSTED or ln.matching_id for ln in lines):
        raise _invalid("line_ids", _("Only posted lines not yet matched can be matched."))
    if sum((ln.balance for ln in lines), ZERO) != 0:
        raise _invalid("line_ids", _("The matched lines do not balance."))
    last = Reconciliation.objects.filter(entity_id=entity_id).aggregate(n=Max("id"))["n"] or 0
    rec = Reconciliation.objects.create(entity_id=entity_id, code=f"L{last + 1:06d}", created_by=actor)
    JournalLine.objects.filter(pk__in=[ln.pk for ln in lines]).update(matching=rec)
    audit.log(actor=actor, action="accounting.matched", obj=rec, entity_id=entity_id,
              data={"lines": sorted(ln.pk for ln in lines), "account": lines[0].account.code})
    return rec


@transaction.atomic
def unreconcile(*, actor, matching: Reconciliation) -> None:
    ensure_perm(actor, P.POST, entity_id=matching.entity_id)
    audit.log(actor=actor, action="accounting.unmatched", obj=matching, entity_id=matching.entity_id,
              data={"code": matching.code})
    matching.lines.update(matching=None)
    matching.delete()


@transaction.atomic
def auto_reconcile(*, actor, account: Account) -> int:
    """F05.2 — match, per partner, open lines whose amounts cancel each other one to one."""
    ensure_perm(actor, P.POST, entity_id=account.entity_id)
    if not account.reconcilable:
        raise _invalid("account", _("This account cannot be matched."))
    open_lines = JournalLine.objects.filter(account=account, matching__isnull=True,
                                            entry__state=JournalEntry.State.POSTED).order_by("entry__date", "id")
    pending: dict[tuple[str, Decimal], list[JournalLine]] = defaultdict(list)
    done = 0
    for ln in open_lines:
        key = (ln.partner_ref or ln.partner_name, -ln.balance)
        if pending.get(key):
            other = pending[key].pop(0)
            reconcile(actor=actor, entity_id=account.entity_id, line_ids=[other.pk, ln.pk])
            done += 1
        else:
            pending[(ln.partner_ref or ln.partner_name, ln.balance)].append(ln)
    return done


# ---- Closing (F06) -------------------------------------------------------------------------------

@transaction.atomic
def close_period(*, actor, period: Period) -> Period:
    """F06.1 — RG09: no draft left in the period."""
    ensure_perm(actor, P.CLOSE, entity_id=period.fiscal_year.entity_id)
    if period.entries.filter(state=JournalEntry.State.DRAFT).exists():
        raise _invalid("period", _("Post or delete the drafts of this period first."))
    if period.state != Period.State.CLOSED:
        period.state = Period.State.CLOSED
        period.save(update_fields=["state"])
        audit.log(actor=actor, action="accounting.period_closed", obj=period.fiscal_year,
                  entity_id=period.fiscal_year.entity_id, data={"period": str(period)})
        events.emit(events.PERIOD_CLOSED, entity_id=period.fiscal_year.entity_id, period=str(period),
                    start=period.start.isoformat(), end=period.end.isoformat())
    return period


@transaction.atomic
def reopen_period(*, actor, period: Period) -> Period:
    ensure_perm(actor, P.ADMIN, entity_id=period.fiscal_year.entity_id)
    if period.fiscal_year.state == FiscalYear.State.CLOSED:
        raise InvalidTransition("closed", "reopen")                                               # RG09
    period.state = Period.State.OPEN
    period.save(update_fields=["state"])
    audit.log(actor=actor, action="accounting.period_reopened", obj=period.fiscal_year,
              entity_id=period.fiscal_year.entity_id, data={"period": str(period)})
    events.emit(events.PERIOD_REOPENED, entity_id=period.fiscal_year.entity_id, period=str(period))
    return period


def _special_journal(ledger: Ledger, kind: str) -> Journal:
    journal = Journal.objects.filter(ledger=ledger, kind=kind, is_active=True).order_by("code").first()
    if journal is None:
        raise _invalid("journal", _("Create an active journal of kind « %(kind)s ».")
                       % {"kind": Journal.Kind(kind).label})
    return journal


@transaction.atomic
def close_fiscal_year(*, actor, fiscal_year: FiscalYear) -> FiscalYear:
    """F06.2 — RG10. Posts the result entry, closes every period and the year, then the opening entry of the
    next year (opened if needed)."""
    ensure_perm(actor, P.CLOSE, entity_id=fiscal_year.entity_id)
    fy = FiscalYear.objects.select_for_update().get(pk=fiscal_year.pk)
    if fy.state == FiscalYear.State.CLOSED:
        raise InvalidTransition("closed", "close")
    ledger = fy.ledger
    if JournalEntry.objects.filter(ledger=ledger, date__range=(fy.start, fy.end), state="draft").exists():
        raise _invalid("fiscal_year", _("Post or delete the drafts of this fiscal year first."))
    if FiscalYear.objects.filter(ledger=ledger, end__lt=fy.start, state=FiscalYear.State.OPEN).exists():
        raise _invalid("fiscal_year", _("Close the previous fiscal year first."))
    profit_code, loss_code = S.value(fy.entity_id, "closing.result_profit"), S.value(fy.entity_id,
                                                                                    "closing.result_loss")
    if not profit_code or not loss_code:
        raise _invalid("fiscal_year", _("Set the result accounts (P05, P06) first."))
    general = _special_journal(ledger, Journal.Kind.GENERAL)
    opening = _special_journal(ledger, Journal.Kind.OPENING)
    last = fy.periods.order_by("-start").first()
    if last is not None and last.state == Period.State.CLOSED:
        last.state = Period.State.OPEN                      # the closing entry is dated on the last day
        last.save(update_fields=["state"])
    balances = _balances(ledger, end=fy.end, start=fy.start,
                         kinds=[Account.Kind.INCOME, Account.Kind.EXPENSE])
    lines = [LineIn(account=code, debit=-bal if bal < 0 else ZERO, credit=bal if bal > 0 else ZERO,
                    label=_("Closing")) for (code, _p, _n), bal in balances.items() if bal]
    result = -sum(balances.values(), ZERO)                  # > 0: profit (credit balance of income)
    if lines:
        code = profit_code if result >= 0 else loss_code
        lines.append(LineIn(account=code, debit=-result if result < 0 else ZERO,
                            credit=result if result > 0 else ZERO, label=_("Result of the fiscal year")))
        lines = [ln for ln in lines if ln.debit or ln.credit]
        if len(lines) >= 2:
            entry = create_entry(actor=None, journal=general, date=fy.end, label=_("Closing of %(name)s")
                                 % {"name": fy.name}, lines=lines, kind=JournalEntry.Kind.CLOSING)
            post(actor=None, entry=entry)
    fy.periods.update(state=Period.State.CLOSED)
    fy.state, fy.closed_at, fy.closed_by = FiscalYear.State.CLOSED, timezone.now(), actor
    fy.save(update_fields=["state", "closed_at", "closed_by"])
    nxt = FiscalYear.objects.filter(ledger=ledger, start=fy.end + dt.timedelta(days=1)).first() or \
        open_fiscal_year(actor=None, ledger=ledger, start=fy.end + dt.timedelta(days=1))
    carried = _balances(ledger, end=fy.end, kinds=[Account.Kind.ASSET, Account.Kind.LIABILITY,
                                                   Account.Kind.EQUITY], by_partner=True)
    opening_lines = [LineIn(account=code, debit=bal if bal > 0 else ZERO, credit=-bal if bal < 0 else ZERO,
                            partner_ref=pref, partner_name=pname, label=_("Opening balance"))
                     for (code, pref, pname), bal in carried.items() if bal]
    if len(opening_lines) >= 2:
        entry = create_entry(actor=None, journal=opening, date=nxt.start, label=_("Opening balances %(name)s")
                             % {"name": nxt.name}, lines=opening_lines, kind=JournalEntry.Kind.OPENING)
        post(actor=None, entry=entry)
    audit.log(actor=actor, action="accounting.fiscal_year_closed", obj=fy, entity_id=fy.entity_id,
              data={"result": str(result)})
    events.emit(events.YEAR_CLOSED, entity_id=fy.entity_id, fiscal_year=fy.name, result=str(result))
    return fy


def _balances(ledger: Ledger, *, end: dt.date, start: dt.date | None = None, kinds=None,
              by_partner: bool = False) -> dict[tuple[str, str, str], Decimal]:
    qs = JournalLine.objects.filter(entry__ledger=ledger, entry__state=JournalEntry.State.POSTED,
                                    entry__date__lte=end)
    if start:
        qs = qs.filter(entry__date__gte=start)
    if kinds:
        qs = qs.filter(account__kind__in=kinds)
    fields = ["account__code"] + (["partner_ref", "partner_name"] if by_partner else [])
    out: dict[tuple[str, str, str], Decimal] = {}
    for row in qs.values(*fields).annotate(d=Sum("debit"), c=Sum("credit")).order_by(*fields):
        key = (row["account__code"], row.get("partner_ref", ""), row.get("partner_name", ""))
        out[key] = (row["d"] or ZERO) - (row["c"] or ZERO)
    return out


# ---- Revaluation (F07) ---------------------------------------------------------------------------

REVALUATION_SOURCE = "accounting.revaluation"


@transaction.atomic
def revalue(*, actor, ledger: Ledger, on: dt.date) -> JournalEntry | None:
    """F07.2 — RG11: open foreign-currency lines of matched accounts, valued at the rate of `on`.
    One entry per currency (source `accounting.revaluation`, reference `<currency>:<date>`); earlier
    revaluations count in the book value, so running it twice posts nothing more."""
    ensure_perm(actor, P.POST, entity_id=ledger.entity_id)
    gain, loss = S.value(ledger.entity_id, "fx.gain_account"), S.value(ledger.entity_id, "fx.loss_account")
    if not gain or not loss:
        raise _invalid("accounts", _("Set the exchange difference accounts (P07, P08) first."))
    base = JournalLine.objects.filter(entry__ledger=ledger, entry__state=JournalEntry.State.POSTED,
                                      entry__date__lte=on, matching__isnull=True, account__reconcilable=True)
    keys = ("account__code", "partner_ref", "partner_name")
    foreign = base.exclude(entry__currency=ledger.currency).values("entry__currency", *keys).annotate(
        cur=Sum("amount_currency"), d=Sum("debit"), c=Sum("credit"))
    done: dict[tuple, Decimal] = defaultdict(lambda: ZERO)
    for row in base.filter(entry__source=REVALUATION_SOURCE).values("entry__source_ref", *keys).annotate(
            d=Sum("debit"), c=Sum("credit")):
        done[(row["entry__source_ref"].split(":")[0],) + tuple(row[k] for k in keys)] += (row["d"] or ZERO) - (
            row["c"] or ZERO)
    per_currency: dict[str, list[LineIn]] = defaultdict(list)
    for row in foreign:
        cur = row["entry__currency"]
        target = round_money(row["cur"] * rate_on(ledger.entity_id, cur, on), ledger.currency)
        booked = (row["d"] or ZERO) - (row["c"] or ZERO) + done[(cur,) + tuple(row[k] for k in keys)]
        diff = target - booked
        if not diff:
            continue
        label = _("Revaluation %(currency)s") % {"currency": cur}
        per_currency[cur].append(LineIn(account=row["account__code"], debit=max(diff, ZERO),
                                        credit=max(-diff, ZERO), partner_ref=row["partner_ref"],
                                        partner_name=row["partner_name"], label=label))
        per_currency[cur].append(LineIn(account=gain if diff > 0 else loss, debit=max(-diff, ZERO),
                                        credit=max(diff, ZERO), label=label))
    last = None
    journal = _special_journal(ledger, Journal.Kind.GENERAL) if per_currency else None
    for cur, lines in per_currency.items():
        assert journal is not None
        entry = create_entry(actor=None, journal=journal, date=on, lines=lines, kind=JournalEntry.Kind.REVALUATION,
                             label=_("Currency revaluation on %(date)s") % {"date": on.isoformat()},
                             source=REVALUATION_SOURCE, source_ref=f"{cur}:{on.isoformat()}")
        audit.log(actor=actor, action="accounting.revalued", obj=entry, entity_id=ledger.entity_id,
                  data={"date": on.isoformat(), "currency": cur})
        last = post(actor=actor, entry=entry)
    return last


def can(actor, entity_id: int) -> list[str]:
    return [p for p in P.ALL if has_perm(actor, p, entity_id=entity_id)]


def ledgers_of(entity_id: int):
    return Ledger.objects.filter(entity_id=entity_id)


def draft_filter() -> Q:
    return Q(state=JournalEntry.State.DRAFT)
