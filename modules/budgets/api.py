"""REST API of module 29 (mounted under /api/v1/budgets/). Thin views: services do the work."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext as _
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from omni.core.permissions import ensure_perm

from . import permissions as P
from . import services as svc
from .models import Budget, BudgetLine, Commitment, CreditTransfer


def entity_of(request) -> int:
    try:
        return int(request.query_params.get("entity") or request.data.get("entity_id") or 0)
    except (TypeError, ValueError, AttributeError):
        return 0


def parse_date(value, field: str) -> dt.date | None:
    if not value:
        return None
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError as e:
        raise ValidationError({field: [_("Invalid date.")]}) from e


def _budget(b: Budget, *, totals: bool = False) -> dict:
    out = {"id": str(b.pk), "name": b.name, "year": b.year, "start": b.start.isoformat(), "end": b.end.isoformat(),
           "kind": b.kind, "status": b.status, "currency": b.currency, "amends": str(b.amends_id or ""),
           "voted_on": b.voted_on.isoformat() if b.voted_on else None, "vote_reference": b.vote_reference,
           "decision_note": b.decision_note, "submitted_by": b.submitted_by_id, "created_by": b.created_by_id}
    if totals:
        ex = [(ln, svc.execution(ln)) for ln in b.lines.all()]
        for kind in ("expense", "income"):
            rows = [e for ln, e in ex if ln.kind == kind]
            out[kind] = {k: str(sum((e[k] for e in rows), svc.ZERO)) for k in ("credit", "committed", "actual",
                                                                              "available")}
    return out


def _line(ln: BudgetLine) -> dict:
    ex = svc.execution(ln)
    return {"id": str(ln.pk), "code": ln.code, "label": ln.label, "kind": ln.kind, "account_prefix": ln.account_prefix,
            "section_code": ln.section_code, "note": ln.note, **{k: str(v) for k, v in ex.items()}}


def _commitment(c: Commitment) -> dict:
    return {"id": str(c.pk), "date": c.date.isoformat(), "line": c.line.code, "line_id": str(c.line_id),
            "amount": str(c.amount), "label": c.label, "reference": c.reference, "supplier": c.supplier,
            "state": c.state, "over_budget": c.over_budget, "closed_reason": c.closed_reason, "source": c.source}


def _transfer(t: CreditTransfer) -> dict:
    return {"id": str(t.pk), "source": t.source.code, "target": t.target.code, "amount": str(t.amount),
            "reason": t.reason, "state": t.state, "requested_by": t.created_by_id,
            "created_at": t.created_at.isoformat(), "decision_note": t.decision_note}


@api_view(["GET", "POST"])
def budgets(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        d = request.data
        try:
            year = int(d.get("year"))
        except (TypeError, ValueError):
            raise ValidationError({"year": [_("Enter the year.")]}) from None
        b = svc.create_budget(actor=request.user, entity_id=entity_id, name=str(d.get("name", "")), year=year,
                              start=parse_date(d.get("start"), "start"), end=parse_date(d.get("end"), "end"))
        return Response(_budget(b), status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    qs = Budget.objects.filter(entity_id=entity_id)
    return Response({"data": [_budget(b, totals=True) for b in qs[:100]], "can": svc.can(request.user, entity_id)})


@api_view(["GET", "PATCH"])
def budget_detail(request, pk):
    b = get_object_or_404(Budget, pk=pk)
    ensure_perm(request.user, P.VIEW, entity_id=b.entity_id)
    lines = b.lines.all()
    commitments = Commitment.objects.filter(line__budget=b).select_related("line")[:200]
    transfers = b.transfers.select_related("source", "target")[:100]
    return Response({**_budget(b, totals=True), "lines": [_line(ln) for ln in lines],
                     "commitments": [_commitment(c) for c in commitments],
                     "transfers": [_transfer(t) for t in transfers], "can": svc.can(request.user, b.entity_id),
                     "amending": [str(x.pk) for x in b.amendments.all()]})


@api_view(["POST"])
def budget_action(request, pk, action: str):
    b = get_object_or_404(Budget, pk=pk)
    d, u = request.data, request.user
    if action == "submit":
        b = svc.submit(actor=u, budget=b)
    elif action in ("vote", "reject"):
        b = svc.vote(actor=u, budget=b, approve=action == "vote", voted_on=parse_date(d.get("voted_on"), "voted_on"),
                     reference=str(d.get("reference", "")), note=str(d.get("note", "")))
    elif action == "amend":
        b = svc.create_amendment(actor=u, budget=b, name=str(d.get("name", "")))
        return Response(_budget(b), status=status.HTTP_201_CREATED)
    elif action == "close":
        b = svc.close_budget(actor=u, budget=b)
    return Response(_budget(b))


@api_view(["POST"])
def lines(request):
    b = get_object_or_404(Budget, pk=request.data.get("budget_id"))
    d = request.data
    ln = svc.save_line(actor=request.user, budget=b, code=str(d.get("code", "")), label=str(d.get("label", "")),
                       account_prefix=str(d.get("account_prefix", "")), amount=d.get("amount") or 0,
                       kind=str(d.get("kind") or "expense"), section_code=str(d.get("section_code") or ""),
                       note=str(d.get("note") or ""))
    return Response(_line(ln), status=status.HTTP_201_CREATED)


@api_view(["PATCH", "DELETE"])
def line_detail(request, pk):
    ln = get_object_or_404(BudgetLine, pk=pk)
    if request.method == "DELETE":
        svc.delete_line(actor=request.user, line=ln)
        return Response(status=status.HTTP_204_NO_CONTENT)
    d = request.data
    ln = svc.save_line(actor=request.user, budget=ln.budget, code=str(d.get("code") or ln.code),
                       label=str(d.get("label") or ln.label),
                       account_prefix=str(d.get("account_prefix") or ln.account_prefix),
                       amount=d.get("amount", ln.amount), kind=str(d.get("kind") or ln.kind),
                       section_code=str(d.get("section_code", ln.section_code) or ""),
                       note=str(d.get("note", ln.note) or ""), line=ln)
    return Response(_line(ln))


@api_view(["GET", "POST"])
def commitments(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        d = request.data
        ln = get_object_or_404(BudgetLine, pk=d.get("line_id"), entity_id=entity_id)
        c = svc.commit(actor=request.user, line=ln, amount=d.get("amount"), label=str(d.get("label", "")),
                       date=parse_date(d.get("date"), "date"), reference=str(d.get("reference", "")),
                       supplier=str(d.get("supplier", "")))
        return Response(_commitment(c), status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    qs = Commitment.objects.filter(entity_id=entity_id).select_related("line")
    if s := request.query_params.get("state"):
        qs = qs.filter(state=s)
    return Response({"data": [_commitment(c) for c in qs[:300]]})


@api_view(["POST"])
def commitment_action(request, pk, action: str):
    c = get_object_or_404(Commitment, pk=pk)
    if action == "consume":
        c = svc.consume(actor=request.user, commitment=c)
    else:
        c = svc.release(actor=request.user, commitment=c, reason=str(request.data.get("reason", "")))
    return Response(_commitment(c))


@api_view(["POST"])
def transfers(request):
    d = request.data
    src = get_object_or_404(BudgetLine, pk=d.get("source_id"))
    tgt = get_object_or_404(BudgetLine, pk=d.get("target_id"))
    t = svc.request_transfer(actor=request.user, source=src, target=tgt, amount=d.get("amount"),
                             reason=str(d.get("reason", "")))
    return Response(_transfer(t), status=status.HTTP_201_CREATED)


@api_view(["POST"])
def transfer_action(request, pk, action: str):
    t = svc.decide_transfer(actor=request.user, transfer=get_object_or_404(CreditTransfer, pk=pk),
                            approve=action == "approve", note=str(request.data.get("note", "")))
    return Response(_transfer(t))


@api_view(["GET"])
def check(request):
    """Public interface `check_available`, for purchase forms."""
    entity_id = entity_of(request)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    p = request.query_params
    on = parse_date(p.get("date"), "date") or dt.date.today()
    return Response(svc.check_available(entity_id, str(p.get("account", "")), p.get("amount") or "1", on,
                                        str(p.get("section", ""))))
