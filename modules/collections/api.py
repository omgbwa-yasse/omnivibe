"""REST API of module 126 (mounted under /api/v1/collections/). Thin views: services do the work."""
from __future__ import annotations

import datetime as dt

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.translation import gettext as _
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from omni.core.permissions import ensure_perm

from . import interop
from . import permissions as P
from . import services as svc
from .defaults import install
from .models import Case, Dispute, Promise, Reminder, Scenario, Step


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


def _s(v) -> str | None:
    return None if v is None else str(v)


def _case(c: Case) -> dict:
    return {"id": str(c.pk), "partner_ref": c.partner_ref, "partner_name": c.partner_name, "status": c.status,
            "level": c.level, "balance": str(c.balance), "overdue": str(c.overdue),
            "oldest_due": c.oldest_due.isoformat() if c.oldest_due else None,
            "late_days": max((timezone.localdate() - c.oldest_due).days, 0) if c.oldest_due else 0,
            "suggest_legal": c.suggest_legal,
            "scenario": c.scenario.name, "assigned_to": c.assigned_to.get_username() if c.assigned_to_id else "",
            "email": c.email, "contact_email": svc.recipient(c) if not c.email else c.email,
            "legal_reason": c.legal_reason, "note": c.note, "updated_at": c.updated_at.isoformat()}


def _reminder(r: Reminder) -> dict:
    return {"id": str(r.pk), "case_id": str(r.case_id), "partner_name": r.case.partner_name, "level": r.level,
            "channel": r.channel, "date": r.date.isoformat(), "amount": str(r.amount), "subject": r.subject,
            "body": r.body, "state": r.state, "sent_at": r.sent_at.isoformat() if r.sent_at else None,
            "sent_to": r.sent_to, "error": r.error}


@api_view(["GET"])
def receivables(request):
    """R01 aged balance and R02 DSO."""
    entity_id = entity_of(request)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    r = svc.aged_balance(entity_id, parse_date(request.query_params.get("date"), "date"))
    rows = [{k: (str(v) if not isinstance(v, str) else v) for k, v in row.items()} for row in r["rows"]]
    return Response({"date": r["date"], "rows": rows, "totals": {k: str(v) for k, v in r["totals"].items()},
                     "receivable": str(r["receivable"]), "dso": _s(r["dso"]),
                     "to_send": Reminder.objects.filter(entity_id=entity_id, state=Reminder.State.TO_SEND).count(),
                     "can": svc.can(request.user, entity_id)})


@api_view(["POST"])
def run(request):
    entity_id = entity_of(request)
    stats = svc.run(actor=request.user, entity_id=entity_id, on=parse_date(request.data.get("date"), "date"))
    return Response(stats)


@api_view(["GET"])
def cases(request):
    entity_id = entity_of(request)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    qs = Case.objects.filter(entity_id=entity_id).select_related("scenario", "assigned_to")
    st = request.query_params.get("status") or "open"
    qs = qs.filter(status__in=Case.OPEN) if st == "open" else qs if st == "all" else qs.filter(status=st)
    return Response({"data": [_case(c) for c in qs[:300]], "can": svc.can(request.user, entity_id)})


@api_view(["GET"])
def case_detail(request, pk):
    c = get_object_or_404(Case.objects.select_related("scenario", "assigned_to"), pk=pk)
    ensure_perm(request.user, P.VIEW, entity_id=c.entity_id)
    acc = interop.receivables(c.entity_id, c.partner_ref).get(c.partner_ref)
    today = timezone.localdate()
    items = [{"entry_number": i.entry_number, "date": i.date.isoformat(), "due": i.due.isoformat(), "label": i.label,
              "open": str(i.open), "late_days": max((today - i.due).days, 0)} for i in (acc.items if acc else [])]
    return Response({
        **_case(c), "items": items,
        "reminders": [_reminder(r) for r in c.reminders.select_related("case")],
        "promises": [{"id": str(p.pk), "amount": str(p.amount), "due_on": p.due_on.isoformat(), "state": p.state,
                      "plan_ref": p.plan_ref, "note": p.note} for p in c.promises.all()],
        "disputes": [{"id": str(d.pk), "amount": str(d.amount), "reason": d.reason, "state": d.state,
                      "resolution": d.resolution} for d in c.disputes.all()],
        "can": svc.can(request.user, c.entity_id)})


@api_view(["POST"])
def case_action(request, pk, action: str):
    c = get_object_or_404(Case, pk=pk)
    d, u = request.data, request.user
    if action == "promise":
        svc.promise(actor=u, case=c, amount=d.get("amount"), due_on=parse_date(d.get("due_on"), "due_on")
                    or timezone.localdate(), note=str(d.get("note", "")))
    elif action == "plan":
        try:
            n = int(d.get("installments") or 0)
        except ValueError:
            n = 0
        svc.payment_plan(actor=u, case=c, installments=n, first_due=parse_date(d.get("first_due"), "first_due")
                         or timezone.localdate(), note=str(d.get("note", "")))
    elif action == "dispute":
        svc.open_dispute(actor=u, case=c, amount=d.get("amount"), reason=str(d.get("reason", "")))
    elif action == "legal":
        svc.escalate(actor=u, case=c, reason=str(d.get("reason", "")))
    elif action == "close":
        svc.close_case(actor=u, case=c, note=str(d.get("note", "")))
    elif action == "email":
        svc.set_email(actor=u, case=c, email=str(d.get("email", "")))
    elif action == "assign":
        user = get_user_model().objects.filter(username=str(d.get("username", ""))).first()
        svc.assign(actor=u, case=c, user=user)
    c.refresh_from_db()
    return Response(_case(c))


@api_view(["POST"])
def promise_cancel(request, pk):
    p = svc.cancel_promise(actor=request.user, promise_obj=get_object_or_404(Promise, pk=pk))
    return Response({"id": str(p.pk), "state": p.state})


@api_view(["POST"])
def dispute_resolve(request, pk):
    d = svc.resolve_dispute(actor=request.user, dispute=get_object_or_404(Dispute, pk=pk),
                            resolution=str(request.data.get("resolution", "")))
    return Response({"id": str(d.pk), "state": d.state})


@api_view(["GET"])
def reminders(request):
    entity_id = entity_of(request)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    qs = Reminder.objects.filter(entity_id=entity_id).select_related("case")
    if st := request.query_params.get("state"):
        qs = qs.filter(state=st)
    return Response({"data": [_reminder(r) for r in qs[:300]], "can": svc.can(request.user, entity_id)})


@api_view(["POST"])
def reminder_action(request, pk, action: str):
    r = get_object_or_404(Reminder.objects.select_related("case"), pk=pk)
    r = (svc.send_reminder if action == "send" else svc.cancel_reminder)(actor=request.user, reminder=r)
    return Response(_reminder(r))


@api_view(["POST"])
def reminders_send_all(request):
    entity_id = entity_of(request)
    ensure_perm(request.user, P.MANAGE, entity_id=entity_id)
    qs = Reminder.objects.filter(entity_id=entity_id, state=Reminder.State.TO_SEND)
    channel = str(request.data.get("channel") or "")
    if channel:
        qs = qs.filter(channel=channel)
    sent, failed = 0, []
    for r in qs.select_related("case"):
        try:
            svc.send_reminder(actor=request.user, reminder=r)
            sent += 1
        except ValidationError as exc:
            failed.append({"id": str(r.pk), "partner_name": r.case.partner_name, "error": exc.messages[0]})
    return Response({"sent": sent, "failed": failed})


def _scenario(sc: Scenario) -> dict:
    return {"id": str(sc.pk), "name": sc.name, "is_default": sc.is_default, "is_active": sc.is_active,
            "steps": [{"id": str(s.pk), "level": s.level, "days_after_due": s.days_after_due, "channel": s.channel,
                       "subject": s.subject, "body": s.body, "escalate": s.escalate} for s in sc.steps.all()]}


@api_view(["GET", "POST"])
def scenarios(request):
    entity_id = entity_of(request)
    if request.method == "POST":
        sc = svc.save_scenario(actor=request.user, entity_id=entity_id, name=str(request.data.get("name", "")),
                               is_default=bool(request.data.get("is_default")))
        return Response(_scenario(sc), status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    if not Scenario.objects.filter(entity_id=entity_id).exists():
        install(entity_id)
    return Response({"data": [_scenario(sc) for sc in Scenario.objects.filter(entity_id=entity_id)],
                     "can": svc.can(request.user, entity_id)})


@api_view(["PATCH"])
def scenario_detail(request, pk):
    sc = get_object_or_404(Scenario, pk=pk)
    sc = svc.save_scenario(actor=request.user, entity_id=sc.entity_id, name=str(request.data.get("name") or sc.name),
                           is_default=bool(request.data.get("is_default")), scenario=sc)
    return Response(_scenario(sc))


def _step_args(d) -> dict:
    try:
        return {"level": int(d.get("level") or 0), "days_after_due": int(d.get("days_after_due") or 0),
                "channel": str(d.get("channel") or "email"), "subject": str(d.get("subject", "")),
                "body": str(d.get("body", "")), "escalate": str(d.get("escalate")).lower() in ("true", "on", "1")}
    except ValueError:
        raise ValidationError({"level": [_("Enter whole numbers.")]}) from None


@api_view(["POST"])
def steps(request, pk):
    sc = get_object_or_404(Scenario, pk=pk)
    s = svc.save_step(actor=request.user, scenario=sc, **_step_args(request.data))
    return Response({"id": str(s.pk)}, status=status.HTTP_201_CREATED)


@api_view(["PATCH", "DELETE"])
def step_detail(request, pk):
    s = get_object_or_404(Step.objects.select_related("scenario"), pk=pk)
    if request.method == "DELETE":
        svc.delete_step(actor=request.user, step=s)
        return Response(status=status.HTTP_204_NO_CONTENT)
    svc.save_step(actor=request.user, scenario=s.scenario, step=s, **_step_args(request.data))
    return Response({"id": str(s.pk)})
