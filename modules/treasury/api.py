"""REST API of module 27 (mounted under /api/v1/treasury/). Thin views."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.translation import gettext as _
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from omni.core.currencies import round_money
from omni.core.permissions import ensure_perm, has_perm

from . import permissions as P
from . import services as svc
from .models import CashAccount, CashMovement, InternalTransfer, MatchingRule, MovementCategory, StatementLine

MAX_FILE = 5 * 1024 * 1024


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


def _account(a: CashAccount, user) -> dict:
    out = {"id": str(a.pk), "code": a.code, "name": a.name, "kind": a.kind, "currency": a.currency,
           "institution": a.institution, "ledger_account": a.ledger_account, "is_active": a.is_active,
           "opening_date": a.opening_date.isoformat(), "overdraft_limit": str(a.overdraft_limit),
           "balance": str(round_money(svc.balance(a), a.currency)),
           "denominations": svc.denominations(a) if a.kind == CashAccount.Kind.CASH else []}
    # sensitive field: shown in full to treasury administrators only
    num = a.account_number
    out["account_number"] = num if has_perm(user, P.ADMIN, entity_id=a.entity_id) else (
        f"•••• {num[-4:]}" if num else "")
    return out


def _movement(m: CashMovement) -> dict:
    return {"id": str(m.pk), "date": m.date.isoformat(), "account": m.account.code, "amount": str(m.amount),
            "currency": m.account.currency, "label": m.label, "category": m.category.code if m.category else "",
            "counterparty": m.counterparty, "reference": m.reference, "state": m.state,
            "reconciled": bool(m.reconciled_at), "transfer": str(m.transfer_id) if m.transfer_id else None,
            "source": m.source, "cancel_reason": m.cancel_reason}


def _transfer(t: InternalTransfer) -> dict:
    return {"id": str(t.pk), "date": t.date.isoformat(), "source": t.source.code, "target": t.target.code,
            "amount": str(t.amount), "target_amount": str(t.target_amount), "label": t.label, "state": t.state,
            "requested_by": t.created_by_id, "reason": t.reason}


@api_view(["GET"])
def position(request):
    entity_id = entity_of(request)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    return Response({**svc.position(entity_id, parse_date(request.query_params.get("date"), "date")),
                     "can": svc.can(request.user, entity_id)})


@api_view(["GET", "POST"])
def accounts(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        d = request.data
        a = svc.create_account(actor=request.user, entity_id=entity_id, code=str(d.get("code", "")),
                               name=str(d.get("name", "")), kind=str(d.get("kind", "")),
                               currency=str(d.get("currency", "")), opening_balance=d.get("opening_balance") or 0,
                               opening_date=parse_date(d.get("opening_date"), "opening_date"),
                               **{k: d[k] for k in svc.ACCOUNT_FIELDS if k in d and k != "name"})
        return Response(_account(a, request.user), status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    qs = CashAccount.objects.filter(entity_id=entity_id)
    if request.query_params.get("state") != "all":
        qs = qs.filter(closed_at__isnull=True)
    return Response({"data": [_account(a, request.user) for a in qs], "can": svc.can(request.user, entity_id)})


@api_view(["GET", "PATCH"])
def account_detail(request, pk):
    a = get_object_or_404(CashAccount, pk=pk)
    if request.method == "PATCH":
        a = svc.update_account(actor=request.user, account=a,
                               **{k: request.data[k] for k in svc.ACCOUNT_FIELDS if k in request.data})
    else:
        ensure_perm(request.user, P.VIEW, entity_id=a.entity_id)
    lines = StatementLine.objects.filter(account=a, movement__isnull=True).order_by("date")[:200]
    return Response({**_account(a, request.user), "can": svc.can(request.user, a.entity_id),
                     "unreconciled": [{"id": ln.pk, "date": ln.date.isoformat(), "amount": str(ln.amount),
                                       "label": ln.label, "reference": ln.reference} for ln in lines]})


@api_view(["POST"])
def account_close(request, pk):
    a = svc.close_account(actor=request.user, account=get_object_or_404(CashAccount, pk=pk))
    return Response(_account(a, request.user))


@api_view(["GET", "POST"])
def movements(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        d = request.data
        account = get_object_or_404(CashAccount, pk=d.get("account_id"), entity_id=entity_id)
        date = parse_date(d.get("date"), "date", timezone.localdate()) or timezone.localdate()
        m = svc.record_movement(actor=request.user, account=account, date=date, amount=d.get("amount"),
                                label=str(d.get("label", "")), category_code=str(d.get("category") or ""),
                                counterparty=str(d.get("counterparty", "")), reference=str(d.get("reference", "")))
        return Response(_movement(m), status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    qs = CashMovement.objects.filter(entity_id=entity_id).select_related("account", "category")
    p = request.query_params
    if acc := p.get("account"):
        qs = qs.filter(account__code=acc)
    if p.get("reconciled") in ("true", "false"):
        qs = qs.filter(reconciled_at__isnull=p["reconciled"] == "false")
    if q := p.get("q"):
        qs = qs.filter(label__icontains=q) | qs.filter(counterparty__icontains=q)
    if start := parse_date(p.get("start"), "start"):
        qs = qs.filter(date__gte=start)
    if end := parse_date(p.get("end"), "end"):
        qs = qs.filter(date__lte=end)
    try:
        limit, offset = min(max(int(p.get("limit") or 50), 1), 500), max(int(p.get("offset") or 0), 0)
    except ValueError:
        raise ValidationError({"limit": [_("Enter a whole number.")]}) from None
    return Response({"data": [_movement(m) for m in qs[offset:offset + limit]], "total": qs.count(),
                     "limit": limit, "offset": offset})


@api_view(["POST"])
def movement_cancel(request, pk):
    m = svc.cancel_movement(actor=request.user, movement=get_object_or_404(CashMovement, pk=pk),
                            reason=str(request.data.get("reason", "")))
    return Response(_movement(m))


@api_view(["GET", "POST"])
def transfers(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        d = request.data
        src = get_object_or_404(CashAccount, pk=d.get("source_id"), entity_id=entity_id)
        tgt = get_object_or_404(CashAccount, pk=d.get("target_id"), entity_id=entity_id)
        t = svc.request_transfer(actor=request.user, source=src, target=tgt, amount=d.get("amount"),
                                 date=parse_date(d.get("date"), "date", timezone.localdate()) or timezone.localdate(),
                                 label=str(d.get("label", "")), rate=d.get("rate"))
        return Response(_transfer(t), status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    qs = InternalTransfer.objects.filter(entity_id=entity_id).select_related("source", "target")
    if s := request.query_params.get("state"):
        qs = qs.filter(state=s)
    return Response({"data": [_transfer(t) for t in qs[:200]]})


@api_view(["POST"])
def transfer_decide(request, pk, action: str):
    t = svc.decide_transfer(actor=request.user, transfer=get_object_or_404(InternalTransfer, pk=pk),
                            approve=action == "approve", reason=str(request.data.get("reason", "")))
    return Response(_transfer(t))


@api_view(["POST"])
def statements(request, pk):
    """Upload a statement (multipart `file`, or `content` text) — `dry_run=true` to simulate."""
    account = get_object_or_404(CashAccount, pk=pk)
    upload = request.FILES.get("file")
    if upload is not None:
        if upload.size > MAX_FILE:
            raise ValidationError({"file": [_("The file exceeds 5 MB.")]})
        raw = upload.read()
        name = upload.name
    else:
        raw, name = str(request.data.get("content", "")).encode(), ""
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        content = raw.decode("latin-1")
    fmt = str(request.data.get("format") or ("ofx" if name.lower().endswith((".ofx", ".qfx")) else "csv")).lower()
    report = svc.import_statement(actor=request.user, account=account, content=content, fmt=fmt, file_name=name,
                                  end_balance=request.data.get("end_balance"),
                                  dry_run=str(request.data.get("dry_run", "")).lower() in ("1", "true"))
    return Response(report, status=status.HTTP_201_CREATED if "statement_id" in report else status.HTTP_200_OK)


@api_view(["POST"])
def auto_reconcile(request, pk):
    return Response(svc.auto_reconcile(actor=request.user, account=get_object_or_404(CashAccount, pk=pk)))


@api_view(["POST"])
def line_reconcile(request, pk: int):
    line = get_object_or_404(StatementLine.objects.select_related("account"), pk=pk)
    mv = get_object_or_404(CashMovement, pk=request.data["movement_id"]) if request.data.get("movement_id") else None
    svc.reconcile_line(actor=request.user, line=line, movement=mv, category_code=str(request.data.get("category")
                                                                                     or ""))
    return Response({"id": line.pk, "movement_id": str(line.movement_id)})


@api_view(["POST"])
def line_unreconcile(request, pk: int):
    line = svc.unreconcile_line(actor=request.user,
                                line=get_object_or_404(StatementLine.objects.select_related("account"), pk=pk))
    return Response({"id": line.pk, "movement_id": None})


@api_view(["POST"])
def cash_count(request, pk):
    d = request.data
    raw = d.get("lines") or []
    try:
        lines = [(str(x["denomination"]), int(x.get("quantity") or 0)) for x in raw]
    except (KeyError, TypeError, ValueError):
        raise ValidationError({"lines": [_("Enter a whole number.")]}) from None
    cc = svc.count_cash(actor=request.user, account=get_object_or_404(CashAccount, pk=pk), lines=lines or None,
                        counted=d.get("counted"), reason=str(d.get("reason", "")),
                        date=parse_date(d.get("date"), "date"))
    return Response({"id": str(cc.pk), "expected": str(cc.expected), "counted": str(cc.counted),
                     "difference": str(cc.difference)}, status=status.HTTP_201_CREATED)


@api_view(["GET"])
def categories(request):
    entity_id = entity_of(request)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    return Response({"data": [{"code": c.code, "label": c.label(), "account_code": c.account_code}
                              for c in MovementCategory.objects.filter(entity_id=entity_id, is_active=True)]})


@api_view(["GET", "POST"])
def rules(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        ensure_perm(request.user, P.ADMIN, entity_id=entity_id)
        d = request.data
        contains = str(d.get("contains", "")).strip()
        if not contains:
            raise ValidationError({"contains": [_("This field is required.")]})
        cat = get_object_or_404(MovementCategory, entity_id=entity_id, code=d.get("category"))
        MatchingRule.objects.create(entity_id=entity_id, contains=contains[:100], category=cat,
                                    counterparty=str(d.get("counterparty", ""))[:200], created_by=request.user)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    return Response({"data": [{"id": str(r.pk), "contains": r.contains, "category": r.category.code,
                               "counterparty": r.counterparty}
                              for r in MatchingRule.objects.filter(entity_id=entity_id).select_related("category")]})


@api_view(["POST"])
def forecast(request):
    entity_id = entity_of(request)
    d = request.data
    date = parse_date(d.get("date"), "date")
    if date is None:
        raise ValidationError({"date": [_("This field is required.")]})
    item = svc.add_forecast(actor=request.user, entity_id=entity_id, date=date, amount=d.get("amount"),
                            label=str(d.get("label", "")))
    return Response({"id": str(item.pk)}, status=status.HTTP_201_CREATED)
