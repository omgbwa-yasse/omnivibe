"""Thin views: validate input, call a service or selector, serialize."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from omni.core.audit import history
from omni.core.permissions import accessible_entities, ensure_perm, filter_queryset, has_perm
from omni.core.serializers import HistorySerializer

from .. import permissions as perms
from .. import selectors
from ..models import Cost, Deadline, DeadlineRule, Hearing, Jurisdiction, Matter, MatterParty, MatterType
from ..selectors import sees_inside
from ..services import matters as svc
from ..services import procedure as proc
from ..services import references as refs_svc
from . import serializers as s


def _data(cls, request) -> dict:
    ser = cls(data=request.data)
    ser.is_valid(raise_exception=True)
    return dict(ser.validated_data)


def _entity(request) -> int:
    raw = request.query_params.get("entity")
    if not raw or not accessible_entities(request.user).filter(pk=raw).exists():
        raise ValidationError({"entity": ["Choose an entity you have access to."]})
    return int(raw)


def _text(request, key: str) -> str:
    return str(request.data.get(key, "") or "")


def _date(value, field: str) -> dt.date:
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError:
        raise ValidationError({field: ["Use YYYY-MM-DD."]}) from None


def _datetime(value, field: str) -> dt.datetime:
    try:
        return dt.datetime.fromisoformat(str(value))
    except ValueError:
        raise ValidationError({field: ["Use an ISO date and time."]}) from None


def _rule_row(r: DeadlineRule) -> dict:
    return {"id": r.id, "code": r.code, "label": r.label(), "labels": r.labels, "kind": r.kind,
            "duration": r.duration, "unit": r.unit, "trigger": r.trigger, "legal_basis": r.legal_basis,
            "extend_to_working_day": r.extend_to_working_day, "is_active": r.is_active}


class ReferenceSaveView(APIView):
    """POST /legal/references/{types,jurisdictions,rules} — create or update by code (legal.manage)."""

    def post(self, request, kind: str):
        d = request.data
        common = {"actor": request.user, "entity_id": int(d.get("entity_id") or 0), "code": _text(request, "code"),
                  "labels": d.get("labels") or {}, "is_active": d.get("is_active", True)}
        if kind == "types":
            t = refs_svc.save_type(**common, prefix=_text(request, "prefix"),
                                   kind=_text(request, "kind") or "litigation", review_days=d.get("review_days"))
            return Response({"id": t.id, "code": t.code}, status=status.HTTP_201_CREATED)
        if kind == "jurisdictions":
            j = refs_svc.save_jurisdiction(**common)
            return Response({"id": j.id, "code": j.code}, status=status.HTTP_201_CREATED)
        if kind == "rules":
            r = refs_svc.save_rule(**common, duration=d.get("duration"), unit=_text(request, "unit") or "days",
                                   kind=_text(request, "kind") or "other", trigger=_text(request, "trigger"),
                                   extend_to_working_day=d.get("extend_to_working_day", True),
                                   legal_basis=_text(request, "legal_basis"))
            return Response(_rule_row(r), status=status.HTTP_201_CREATED)
        return Response(status=status.HTTP_404_NOT_FOUND)


class DueDateView(APIView):
    """GET /legal/due-date?rule=&start= — preview of a computed due date (F06)."""

    def get(self, request):
        rule = get_object_or_404(DeadlineRule, pk=request.query_params.get("rule"),
                                 entity__in=accessible_entities(request.user))
        start = _date(request.query_params.get("start"), "start")
        return Response({"due_on": refs_svc.compute_due(rule.entity_id, rule, start)})


class ReferenceView(APIView):
    """GET /legal/references?entity= — types, jurisdictions, rights of the caller."""

    def get(self, request):
        e = _entity(request)
        u = request.user
        unit_scoped = filter_queryset(Matter.objects.filter(entity_id=e), u, perms.HANDLE, unit_field="unit_id")
        return Response({
            "types": [{"id": t.id, "code": t.code, "label": t.label(), "labels": t.labels, "prefix": t.prefix,
                       "kind": t.kind,
                       "review_days": t.review_days, "is_active": t.is_active}
                      for t in MatterType.objects.filter(entity_id=e)],
            "jurisdictions": [{"id": j.id, "code": j.code, "label": j.label(), "labels": j.labels,
                               "is_active": j.is_active} for j in Jurisdiction.objects.filter(entity_id=e)],
            "rules": [_rule_row(r) for r in DeadlineRule.objects.filter(entity_id=e)],
            "rights": {p.split(".")[1]: has_perm(u, p, entity_id=e) for p in perms.ALL}
            | {"handle_unit": has_perm(u, perms.HANDLE, entity_id=e) or unit_scoped.exists()},
        })


class MatterViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = s.MatterSerializer

    def get_queryset(self):
        qs = selectors.visible_matters(self.request.user)
        if self.action != "list":
            return qs
        p = self.request.query_params
        if entity := p.get("entity"):
            qs = qs.filter(entity_id=entity)
        state = p.get("state", "open")
        if state == "open":
            qs = qs.filter(status__in=Matter.OPEN)
        elif state == "done":
            qs = qs.exclude(status__in=Matter.OPEN)
        for f in ("status", "kind", "risk"):
            if v := p.get(f):
                qs = qs.filter(**{f"{f}__in": v.split(",")})
        scope = p.get("scope")
        if scope == "mine":
            qs = qs.filter(Q(owner_id=self.request.user.pk) | Q(members=self.request.user.pk)).distinct()
        elif scope == "requested":
            qs = qs.filter(requester_id=self.request.user.pk)
        if q := p.get("q"):
            qs = qs.filter(Q(number__icontains=q) | Q(title__icontains=q) | Q(court_reference__icontains=q))
        return qs.order_by("-created_at")

    def _detail(self, m, code=status.HTTP_200_OK):
        m = selectors.visible_matters(self.request.user).filter(pk=m.pk).first() or m
        return Response(s.MatterDetailSerializer(m, context={"request": self.request}).data, status=code)

    def retrieve(self, request, pk=None):
        return self._detail(self.get_object())

    def create(self, request):
        return self._detail(svc.open_matter(actor=request.user, **_data(s.OpenSerializer, request)),
                            status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"])
    def advice(self, request):
        return self._detail(svc.request_advice(actor=request.user, **_data(s.AdviceSerializer, request)),
                            status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        return self._detail(svc.update_matter(actor=request.user, matter=self.get_object(),
                                              changes=dict(request.data)))

    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        return self._detail(svc.assign_matter(actor=request.user, matter=self.get_object(),
                                              owner_id=int(request.data.get("owner_id") or 0)))

    @action(detail=True, methods=["post"])
    def members(self, request, pk=None):
        return self._detail(svc.set_members(actor=request.user, matter=self.get_object(),
                                            user_ids=request.data.get("user_ids") or []))

    @action(detail=True, methods=["post"])
    def suspend(self, request, pk=None):
        return self._detail(svc.suspend_matter(actor=request.user, matter=self.get_object(),
                                               reason=_text(request, "reason")))

    @action(detail=True, methods=["post"])
    def resume(self, request, pk=None):
        return self._detail(svc.resume_matter(actor=request.user, matter=self.get_object()))

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        d = request.data
        return self._detail(svc.close_matter(actor=request.user, matter=self.get_object(),
                                             outcome=str(d.get("outcome", "")), summary=_text(request, "summary"),
                                             outcome_amount=d.get("outcome_amount"),
                                             advice=d.get("advice") if "advice" in d else None))

    @action(detail=True, methods=["post"])
    def reopen(self, request, pk=None):
        return self._detail(svc.reopen_matter(actor=request.user, matter=self.get_object(),
                                              reason=_text(request, "reason")))

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return self._detail(svc.cancel_matter(actor=request.user, matter=self.get_object(),
                                              reason=_text(request, "reason")))

    @action(detail=True, methods=["post"])
    def notes(self, request, pk=None):
        svc.add_note(actor=request.user, matter=self.get_object(), text=_text(request, "text"),
                     internal=request.data.get("internal", True) not in (False, "false", "0"))
        return self._detail(self.get_object(), status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def parties(self, request, pk=None):
        m = self.get_object()
        svc.add_party(actor=request.user, matter=m, contact_id=request.data.get("contact_id"),
                      role=_text(request, "role"), note_text=_text(request, "note"))
        return self._detail(m, status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path=r"parties/(?P<party_id>[^/.]+)/remove")
    def remove_party(self, request, pk=None, party_id=None):
        m = self.get_object()
        svc.remove_party(actor=request.user, party=get_object_or_404(MatterParty, pk=party_id, matter=m))
        return self._detail(m)

    @action(detail=True, methods=["post"])
    def hearings(self, request, pk=None):
        m = self.get_object()
        proc.add_hearing(actor=request.user, matter=m, starts_at=_datetime(request.data.get("starts_at"), "starts_at"),
                         kind=_text(request, "kind") or Hearing.Kind.HEARING,
                         jurisdiction_id=request.data.get("jurisdiction_id") or None, room=_text(request, "room"))
        return self._detail(m, status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path=r"hearings/(?P<hearing_id>[^/.]+)/(?P<step>hold|postpone|cancel)")
    def hearing_step(self, request, pk=None, hearing_id=None, step=None):
        m = self.get_object()
        h = get_object_or_404(Hearing, pk=hearing_id, matter=m)
        if step == "hold":
            proc.hold_hearing(actor=request.user, hearing=h, report=_text(request, "report"))
        elif step == "postpone":
            proc.postpone_hearing(actor=request.user, hearing=h,
                                  new_start=_datetime(request.data.get("new_start"), "new_start"),
                                  reason=_text(request, "reason"))
        else:
            proc.cancel_hearing(actor=request.user, hearing=h, reason=_text(request, "reason"))
        return self._detail(m)

    @action(detail=True, methods=["post"])
    def deadlines(self, request, pk=None):
        m = self.get_object()
        d = request.data
        proc.add_deadline(actor=request.user, matter=m, title=_text(request, "title"),
                          due_on=_date(d.get("due_on"), "due_on") if d.get("due_on") else None,
                          kind=_text(request, "kind") or Deadline.Kind.OTHER,
                          owner_id=int(d.get("owner_id") or 0) or None, rule_id=d.get("rule_id") or None,
                          start_on=_date(d.get("start_on"), "start_on") if d.get("start_on") else None)
        return self._detail(m, status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path=r"deadlines/(?P<deadline_id>[^/.]+)/(?P<step>done|drop)")
    def deadline_step(self, request, pk=None, deadline_id=None, step=None):
        m = self.get_object()
        d = get_object_or_404(Deadline, pk=deadline_id, matter=m)
        if step == "done":
            proc.complete_deadline(actor=request.user, deadline=d)
        else:
            proc.drop_deadline(actor=request.user, deadline=d, reason=_text(request, "reason"))
        return self._detail(m)

    @action(detail=True, methods=["post"])
    def costs(self, request, pk=None):
        m = self.get_object()
        d = request.data
        proc.add_cost(actor=request.user, matter=m, kind=_text(request, "kind"), amount=d.get("amount"),
                      spent_on=_date(d.get("spent_on") or timezone.localdate().isoformat(), "spent_on"),
                      supplier_id=d.get("supplier_id") or None, reference=_text(request, "reference"),
                      label=_text(request, "label"), paid=d.get("paid") in (True, "true", "on", "1"))
        return self._detail(m, status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path=r"costs/(?P<cost_id>[^/.]+)/paid")
    def cost_paid(self, request, pk=None, cost_id=None):
        m = self.get_object()
        proc.mark_cost_paid(actor=request.user, cost=get_object_or_404(Cost, pk=cost_id, matter=m))
        return self._detail(m)

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        m = self.get_object()
        if not sees_inside(request.user, m):
            return Response([])
        return Response(HistorySerializer(history(m), many=True).data)


class AgendaView(APIView):
    """GET /legal/agenda?entity=&days= — F11."""

    def get(self, request):
        e = _entity(request)
        days = min(max(int(request.query_params.get("days") or 30), 1), 365)
        a = selectors.agenda(request.user, e, days=days)
        visible = [m for m in {h.matter for h in a["hearings"]} | {d.matter for d in a["deadlines"]}
                   if sees_inside(request.user, m)]
        ok = {m.pk for m in visible}
        return Response({
            "hearings": [{"id": str(h.id), "matter_id": str(h.matter_id), "number": h.matter.number,
                          "title": h.matter.title, "starts_at": h.starts_at, "kind": h.kind, "room": h.room,
                          "jurisdiction": h.jurisdiction.label() if h.jurisdiction_id else None}
                         for h in a["hearings"] if h.matter_id in ok],
            "deadlines": [{"id": str(d.id), "matter_id": str(d.matter_id), "number": d.matter.number,
                           "title": d.title, "matter_title": d.matter.title, "kind": d.kind, "due_on": d.due_on,
                           "owner": (d.owner.get_full_name() or d.owner.username) if d.owner_id else None,
                           "overdue": d.due_on < a["today"]}
                          for d in a["deadlines"] if d.matter_id in ok],
        })


class ReportView(APIView):
    """GET /legal/reports/<code>?entity=&start=&end= — R01–R05."""

    def get(self, request, code: str):
        e = _entity(request)
        ensure_perm(request.user, perms.REPORT, entity_id=e)
        today = timezone.localdate()
        start = _date(request.query_params.get("start") or today.replace(month=1, day=1).isoformat(), "start")
        end = _date(request.query_params.get("end") or today.isoformat(), "end")
        reports = {"portfolio": lambda: selectors.report_portfolio(e),
                   "exposure": lambda: selectors.report_exposure(e),
                   "costs": lambda: selectors.report_costs(e, start, end),
                   "agenda": lambda: selectors.report_agenda(e),
                   "outcomes": lambda: selectors.report_outcomes(e, start, end)}
        if code not in reports:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(reports[code]())
