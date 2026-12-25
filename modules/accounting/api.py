"""REST API of module 25 (mounted under /api/v1/accounting/). Thin views."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.translation import gettext as _
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from omni.core.currencies import parse_amount
from omni.core.permissions import ensure_perm

from . import permissions as P
from . import reports
from . import services as svc
from .models import Account, FiscalYear, Journal, JournalEntry, Ledger, Period, Reconciliation


def entity_of(request) -> int:
    try:
        return int(request.query_params.get("entity") or request.data.get("entity_id") or 0)
    except (TypeError, ValueError, AttributeError):
        return 0


def parse_date(value, field: str, default: dt.date | None = None) -> dt.date | None:
    if not value:
        return default
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError as e:
        raise ValidationError({field: [_("Invalid date.")]}) from e


def _ledger(request, entity_id: int) -> Ledger:
    data = request.data if isinstance(getattr(request, "data", None), dict) else {}
    code = request.query_params.get("ledger") or data.get("ledger")
    if code:
        return get_object_or_404(Ledger, entity_id=entity_id, code=code)
    return svc.primary_ledger(entity_id)


def _period_bounds(request, ledger: Ledger) -> tuple[dt.date, dt.date]:
    today = timezone.localdate()
    fy = FiscalYear.objects.filter(ledger=ledger, start__lte=today, end__gte=today).first()
    start = parse_date(request.query_params.get("start"), "start", fy.start if fy else today.replace(month=1, day=1))
    end = parse_date(request.query_params.get("end"), "end", today)
    assert start is not None and end is not None
    if end < start:
        raise ValidationError({"end": [_("The end date is before the start date.")]})
    return start, end


def _account(a: Account) -> dict:
    return {"id": str(a.pk), "code": a.code, "name": a.name, "kind": a.kind, "nature": a.nature,
            "parent": a.parent.code if a.parent_id and a.parent else "", "reconcilable": a.reconcilable,
            "is_active": a.is_active}


def _entry(e: JournalEntry, lines: bool = True) -> dict:
    out: dict = {"id": str(e.pk), "number": e.number, "date": e.date.isoformat(), "journal": e.journal.code,
           "label": e.label, "reference": e.reference, "state": e.state, "kind": e.kind, "currency": e.currency,
           "rate": str(e.rate), "source": e.source, "source_ref": e.source_ref,
           "reversal_of": str(e.reversal_of_id) if e.reversal_of_id else None,
           "reversed": JournalEntry.objects.filter(reversal_of=e).exists() if e.state == "posted" else False,
           "total": str(sum((ln.debit for ln in e.lines.all()), 0))}
    if lines:
        out["lines"] = [{"id": ln.pk, "account": ln.account.code, "account_name": ln.account.name,
                         "label": ln.label, "debit": str(ln.debit), "credit": str(ln.credit),
                         "amount_currency": str(ln.amount_currency), "partner_ref": ln.partner_ref,
                         "partner_name": ln.partner_name,
                         "due_date": ln.due_date.isoformat() if ln.due_date else None, "tax_code": ln.tax_code,
                         "matching": ln.matching.code if ln.matching else ""}
                        for ln in e.lines.select_related("account", "matching")]
    return out


def _lines(raw) -> list[svc.LineIn]:
    if not isinstance(raw, list):
        raise ValidationError({"lines": [_("Add at least two lines.")]})
    out = []
    for i, x in enumerate(raw):
        debit = parse_amount(x.get("debit") or 0, f"lines.{i}.debit")
        credit = parse_amount(x.get("credit") or 0, f"lines.{i}.credit")
        base = x.get("tax_base")
        out.append(svc.LineIn(account=str(x.get("account", "")).strip(), debit=debit, credit=credit,
                              label=str(x.get("label", "")), partner_ref=str(x.get("partner_ref", "")),
                              partner_name=str(x.get("partner_name", "")),
                              due_date=parse_date(x.get("due_date"), f"lines.{i}.due_date"),
                              tax_code=str(x.get("tax_code", "")),
                              tax_base=parse_amount(base, f"lines.{i}.tax_base") if base not in (None, "") else None))
    return out


# ---- Set-up -------------------------------------------------------------------------------------

@api_view(["GET"])
def setup(request):
    entity_id = entity_of(request)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    ledgers = list(svc.ledgers_of(entity_id))
    return Response({
        "ledgers": [{"id": str(x.pk), "code": x.code, "name": x.name, "framework": x.framework,
                     "currency": x.currency, "is_primary": x.is_primary} for x in ledgers],
        "journals": [{"id": str(j.pk), "code": j.code, "name": j.name, "kind": j.kind, "is_active": j.is_active,
                      "ledger": j.ledger.code, "default_account": j.default_account.code if j.default_account else ""}
                     for j in Journal.objects.filter(entity_id=entity_id).select_related("ledger", "default_account")],
        "fiscal_years": [{"id": str(f.pk), "name": f.name, "start": f.start.isoformat(), "end": f.end.isoformat(),
                          "state": f.state, "ledger": f.ledger.code,
                          "periods": [{"id": p.pk, "start": p.start.isoformat(), "end": p.end.isoformat(),
                                       "state": p.state} for p in f.periods.all()]}
                         for f in FiscalYear.objects.filter(entity_id=entity_id).select_related("ledger")
                         .prefetch_related("periods")],
        "can": svc.can(request.user, entity_id)})


@api_view(["POST"])
def install(request):
    return Response(svc.install_defaults(entity_id=entity_of(request), actor=request.user))


@api_view(["GET", "POST"])
def accounts(request):
    entity_id = entity_of(request)
    ledger = _ledger(request, entity_id)
    if request.method == "POST":
        d = request.data
        rec = d.get("reconcilable")
        a = svc.create_account(actor=request.user, ledger=ledger, code=str(d.get("code", "")),
                               name=str(d.get("name", "")), kind=str(d.get("kind", "")),
                               nature=str(d.get("nature") or "other"), parent_code=str(d.get("parent_code") or ""),
                               reconcilable=None if rec is None else bool(rec))
        return Response(_account(a), status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    qs = Account.objects.filter(ledger=ledger).select_related("parent")
    if q := request.query_params.get("q"):
        qs = qs.filter(code__startswith=q) | qs.filter(name__icontains=q)
    if request.query_params.get("active") == "true":
        qs = qs.filter(is_active=True)
    return Response({"data": [_account(a) for a in qs.order_by("code")]})


@api_view(["PATCH"])
def account_detail(request, pk):
    a = get_object_or_404(Account, pk=pk)
    fields = {k: request.data[k] for k in ("name", "code", "kind", "nature", "reconcilable", "is_active")
              if k in request.data}
    return Response(_account(svc.update_account(actor=request.user, account=a, **fields)))


@api_view(["POST"])
def journals(request):
    entity_id = entity_of(request)
    d = request.data
    j = svc.save_journal(actor=request.user, ledger=_ledger(request, entity_id), code=str(d.get("code", "")),
                         name=str(d.get("name", "")), kind=str(d.get("kind", "")),
                         default_account_code=str(d.get("default_account") or ""))
    return Response({"id": str(j.pk), "code": j.code}, status=status.HTTP_201_CREATED)


@api_view(["PATCH"])
def journal_detail(request, pk):
    j = get_object_or_404(Journal, pk=pk)
    d = request.data
    j = svc.save_journal(actor=request.user, ledger=j.ledger, code=j.code, name=str(d.get("name", j.name)),
                         kind=str(d.get("kind", j.kind)),
                         default_account_code=str(d.get("default_account", j.default_account.code
                                                         if j.default_account else "") or ""),
                         journal=j, is_active=bool(d.get("is_active", j.is_active)))
    return Response({"id": str(j.pk), "code": j.code, "is_active": j.is_active})


@api_view(["POST"])
def fiscal_years(request):
    entity_id = entity_of(request)
    start = parse_date(request.data.get("start"), "start")
    if start is None:
        raise ValidationError({"start": [_("This field is required.")]})
    try:
        months = int(request.data.get("months") or 12)
    except (TypeError, ValueError):
        raise ValidationError({"months": [_("Enter a whole number.")]}) from None
    fy = svc.open_fiscal_year(actor=request.user, ledger=_ledger(request, entity_id), start=start, months=months)
    return Response({"id": str(fy.pk), "name": fy.name, "start": fy.start.isoformat(), "end": fy.end.isoformat()},
                    status=status.HTTP_201_CREATED)


@api_view(["POST"])
def fiscal_year_close(request, pk):
    fy = svc.close_fiscal_year(actor=request.user, fiscal_year=get_object_or_404(FiscalYear, pk=pk))
    return Response({"id": str(fy.pk), "state": fy.state})


@api_view(["POST"])
def period_action(request, pk: str, action: str):
    period = get_object_or_404(Period.objects.select_related("fiscal_year"), pk=int(pk))
    fn = svc.close_period if action == "close" else svc.reopen_period
    p = fn(actor=request.user, period=period)
    return Response({"id": p.pk, "state": p.state})


@api_view(["GET", "POST"])
def rates(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        d = request.data
        r = svc.set_rate(actor=request.user, entity_id=entity_id, currency=str(d.get("currency", "")),
                         date=parse_date(d.get("date"), "date", timezone.localdate()) or timezone.localdate(),
                         rate=d.get("rate"))
        return Response({"currency": r.currency, "date": r.date.isoformat(), "rate": str(r.rate)},
                        status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    from .models import CurrencyRate
    return Response({"data": [{"currency": r.currency, "date": r.date.isoformat(), "rate": str(r.rate)}
                              for r in CurrencyRate.objects.filter(entity_id=entity_id)[:200]]})


@api_view(["POST"])
def revalue(request):
    entity_id = entity_of(request)
    e = svc.revalue(actor=request.user, ledger=_ledger(request, entity_id),
                    on=parse_date(request.data.get("date"), "date", timezone.localdate()) or timezone.localdate())
    return Response(_entry(e) if e else {"message": _("Nothing to revalue.")})


# ---- Entries ------------------------------------------------------------------------------------

@api_view(["GET", "POST"])
def entries(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        d = request.data
        journal = get_object_or_404(Journal, entity_id=entity_id, pk=d.get("journal_id")) if d.get("journal_id") \
            else get_object_or_404(Journal, ledger=_ledger(request, entity_id), code=str(d.get("journal", "")))
        date = parse_date(d.get("date"), "date")
        if date is None:
            raise ValidationError({"date": [_("This field is required.")]})
        e = svc.create_entry(actor=request.user, journal=journal, date=date, label=str(d.get("label", "")),
                             lines=_lines(d.get("lines")), reference=str(d.get("reference", "")),
                             currency=str(d.get("currency") or ""), rate=d.get("rate"))
        if d.get("post"):
            e = svc.post(actor=request.user, entry=e)
        return Response(_entry(e), status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    qs = JournalEntry.objects.filter(entity_id=entity_id).select_related("journal").prefetch_related("lines")
    params = request.query_params
    if j := params.get("journal"):
        qs = qs.filter(journal__code=j)
    if s := params.get("state"):
        qs = qs.filter(state=s)
    if q := params.get("q"):
        qs = qs.filter(label__icontains=q) | qs.filter(number__icontains=q) | qs.filter(reference__icontains=q)
    if a := params.get("account"):
        qs = qs.filter(lines__account__code=a).distinct()
    if start := parse_date(params.get("start"), "start"):
        qs = qs.filter(date__gte=start)
    if end := parse_date(params.get("end"), "end"):
        qs = qs.filter(date__lte=end)
    try:
        limit = min(max(int(params.get("limit") or 50), 1), 500)
        offset = max(int(params.get("offset") or 0), 0)
    except ValueError:
        raise ValidationError({"limit": [_("Enter a whole number.")]}) from None
    return Response({"data": [_entry(e, lines=False) for e in qs[offset:offset + limit]], "total": qs.count(),
                     "limit": limit, "offset": offset, "can": svc.can(request.user, entity_id)})


@api_view(["GET", "PUT", "DELETE"])
def entry_detail(request, pk):
    e = get_object_or_404(JournalEntry.objects.select_related("journal"), pk=pk)
    if request.method == "GET":
        ensure_perm(request.user, P.VIEW, entity_id=e.entity_id)
        return Response({**_entry(e), "can": svc.can(request.user, e.entity_id)})
    if request.method == "DELETE":
        svc.delete_draft(actor=request.user, entry=e)
        return Response(status=status.HTTP_204_NO_CONTENT)
    d = request.data
    fields = {k: d[k] for k in ("label", "reference") if k in d}
    if "date" in d:
        fields["date"] = parse_date(d["date"], "date")
    e = svc.update_draft(actor=request.user, entry=e, lines=_lines(d["lines"]) if "lines" in d else None, **fields)
    return Response(_entry(e))


@api_view(["POST"])
def entry_action(request, pk, action: str):
    e = get_object_or_404(JournalEntry, pk=pk)
    if action == "post":
        return Response(_entry(svc.post(actor=request.user, entry=e)))
    rev = svc.reverse_entry(actor=request.user, entry=e, date=parse_date(request.data.get("date"), "date"),
                            label=str(request.data.get("label", "")))
    return Response(_entry(rev), status=status.HTTP_201_CREATED)


@api_view(["POST"])
def reconcile(request):
    entity_id = entity_of(request)
    ids = request.data.get("line_ids") or []
    try:
        ids = [int(i) for i in ids]
    except (TypeError, ValueError):
        raise ValidationError({"line_ids": [_("Choose at least two lines of this entity.")]}) from None
    rec = svc.reconcile(actor=request.user, entity_id=entity_id, line_ids=ids)
    return Response({"id": rec.pk, "code": rec.code}, status=status.HTTP_201_CREATED)


@api_view(["DELETE"])
def reconciliation_detail(request, pk: int):
    svc.unreconcile(actor=request.user, matching=get_object_or_404(Reconciliation, pk=pk))
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
def auto_reconcile(request, pk):
    return Response({"matched": svc.auto_reconcile(actor=request.user, account=get_object_or_404(Account, pk=pk))})


# ---- Reports ------------------------------------------------------------------------------------

@api_view(["GET"])
def report(request, name: str):
    entity_id = entity_of(request)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    ledger = _ledger(request, entity_id)
    start, end = _period_bounds(request, ledger)
    if name == "trial-balance":
        return Response(reports.trial_balance(ledger, start, end))
    if name in ("balance-sheet", "income-statement"):
        return Response(reports.statement(ledger, name.replace("-", "_"), start, end))
    if name == "taxes":
        return Response(reports.tax_report(ledger, start, end))
    account = get_object_or_404(Account, ledger=ledger, code=request.query_params.get("account", ""))
    if name == "general-ledger":
        return Response(reports.general_ledger(account, start, end))
    return Response(reports.partner_balance(account, end))


@api_view(["GET"])
def export(request):
    entity_id = entity_of(request)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    ledger = _ledger(request, entity_id)
    start, end = _period_bounds(request, ledger)
    resp = HttpResponse(reports.export_csv(ledger, start, end), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="ecritures-{start}-{end}.csv"'
    return resp
