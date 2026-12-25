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
from omni.core.permissions import accessible_entities, ensure_perm, has_perm
from omni.core.serializers import HistorySerializer

from .. import permissions as perms
from .. import selectors
from ..models import Audit, AuditableArea, AuditAction, AuditPlan, AuditType, ChecklistItem, Finding
from ..services import audits as svc
from ..services import fieldwork as work
from ..services import followup as follow
from ..services import references as refs
from . import serializers as s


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


def _opt_date(request, field: str) -> dt.date | None:
    v = request.data.get(field)
    return _date(v, field) if v else None


def _int(value) -> int | None:
    try:
        return int(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _bool(value) -> bool:
    return value in (True, "true", "on", "1", 1)


def _ids(value) -> list[int]:
    if isinstance(value, str):
        value = value.split(",")
    return [i for i in (_int(v) for v in value or []) if i]


def _rights(user, e: int) -> dict:
    return {k: has_perm(user, p, entity_id=e) for k, p in
            (("view", perms.VIEW), ("audit", perms.AUDIT), ("manage", perms.MANAGE), ("report", perms.REPORT),
             ("admin", perms.ADMIN))}


class ReferenceView(APIView):
    """GET /internal-audit/references?entity= — types, universe, plans and the user's rights."""

    def get(self, request):
        e = _entity(request)
        rights = _rights(request.user, e)
        full = rights["manage"] or rights["admin"] or rights["report"] or rights["audit"]
        return Response({
            "types": [{"id": t.id, "code": t.code, "label": t.label(), "labels": t.labels, "prefix": t.prefix,
                       "standard": t.standard, "checklist": t.checklist, "is_active": t.is_active}
                      for t in AuditType.objects.filter(entity_id=e)],
            "areas": [{"id": a.id, "code": a.code, "label": a.label(), "labels": a.labels, "risk": a.risk,
                       "unit_id": a.unit_id, "owner_id": a.owner_id, "cycle_months": a.cycle_months,
                       "last_audit_on": a.last_audit_on, "description": a.description, "is_active": a.is_active,
                       "next_due": selectors.next_due(a)}
                      for a in AuditableArea.objects.filter(entity_id=e)] if full else [],
            "plans": [{"id": str(p.id), "year": p.year, "title": p.title, "status": p.status,
                       "approved_at": p.approved_at,
                       "approved_by": (p.approved_by.get_full_name() or p.approved_by.username)
                       if p.approved_by_id else None, "audits": p.audits.count()}
                      for p in AuditPlan.objects.filter(entity_id=e).select_related("approved_by")] if full else [],
            "rights": rights,
        })


class ReferenceSaveView(APIView):
    """POST /internal-audit/references/{types,areas} — create or update by code (internal_audit.manage)."""

    def post(self, request, kind: str):
        d = request.data
        common = {"actor": request.user, "entity_id": _int(d.get("entity_id")) or 0, "code": _text(request, "code"),
                  "labels": d.get("labels") or {}, "is_active": d.get("is_active", True)}
        if kind == "types":
            t = refs.save_type(**common, prefix=_text(request, "prefix"), standard=_text(request, "standard"),
                               checklist=d.get("checklist") or [])
            return Response({"id": t.id, "code": t.code}, status=status.HTTP_201_CREATED)
        if kind == "areas":
            a = refs.save_area(**common, risk=_text(request, "risk") or "medium", unit_id=_int(d.get("unit_id")),
                               owner_id=_int(d.get("owner_id")), cycle_months=d.get("cycle_months"),
                               description=_text(request, "description"),
                               last_audit_on=_opt_date(request, "last_audit_on"))
            return Response({"id": a.id, "code": a.code}, status=status.HTTP_201_CREATED)
        return Response(status=status.HTTP_404_NOT_FOUND)


class PlanView(APIView):
    """POST /internal-audit/plans — F02."""

    def post(self, request):
        p = refs.create_plan(actor=request.user, entity_id=_int(request.data.get("entity_id")) or 0,
                             year=request.data.get("year"), title=_text(request, "title"),
                             notes=_text(request, "notes"))
        return Response({"id": str(p.id), "year": p.year}, status=status.HTTP_201_CREATED)


class PlanApproveView(APIView):
    def post(self, request, pk):
        plan = get_object_or_404(AuditPlan, pk=pk, entity__in=accessible_entities(request.user))
        p = refs.approve_plan(actor=request.user, plan=plan)
        return Response({"id": str(p.id), "status": p.status})


class AuditViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """F03–F11 — one endpoint per transition (docs/05-etats.md)."""
    serializer_class = s.AuditSerializer

    def get_queryset(self):
        qs = selectors.visible_audits(self.request.user)
        if self.action != "list":
            return qs
        p = self.request.query_params
        if entity := p.get("entity"):
            qs = qs.filter(entity_id=entity)
        state = p.get("state", "open")
        if state == "open":
            qs = qs.filter(status__in=Audit.ACTIVE)
        elif state == "done":
            qs = qs.exclude(status__in=Audit.ACTIVE)
        if v := p.get("status"):
            qs = qs.filter(status__in=v.split(","))
        if v := p.get("plan"):
            qs = qs.filter(plan_id=v)
        if p.get("scope") == "mine":
            u = self.request.user.pk
            qs = qs.filter(Q(lead_id=u) | Q(team=u) | Q(auditee_id=u)).distinct()
        if q := p.get("q"):
            qs = qs.filter(Q(number__icontains=q) | Q(title__icontains=q))
        return qs.order_by("-created_at")

    def _detail(self, a, code=status.HTTP_200_OK):
        a = Audit.objects.select_related("type", "area", "plan", "unit", "lead", "auditee").get(pk=a.pk)
        return Response(s.AuditDetailSerializer(a, context={"request": self.request}).data, status=code)

    def retrieve(self, request, pk=None):
        return self._detail(self.get_object())

    def create(self, request):
        d = request.data
        a = svc.create_audit(
            actor=request.user, entity_id=_int(d.get("entity_id")) or 0, type_id=_int(d.get("type_id")),
            title=_text(request, "title"), lead_id=_int(d.get("lead_id")), team_ids=_ids(d.get("team_ids")),
            area_id=_int(d.get("area_id")), unit_id=_int(d.get("unit_id")), auditee_id=_int(d.get("auditee_id")),
            plan_id=d.get("plan_id") or None, objectives=_text(request, "objectives"), scope=_text(request, "scope"),
            criteria=_text(request, "criteria"), planned_start=_opt_date(request, "planned_start"),
            planned_end=_opt_date(request, "planned_end"))
        return self._detail(a, status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        d = request.data
        fields = {k: d[k] for k in ("title", "objectives", "scope", "criteria") if k in d}
        for k in ("planned_start", "planned_end"):
            if k in d:
                fields[k] = _opt_date(request, k)
        if "auditee_id" in d:
            fields["auditee_id"] = _int(d.get("auditee_id"))
        return self._detail(svc.update_audit(actor=request.user, audit=self.get_object(), **fields))

    @action(detail=True, methods=["post"])
    def team(self, request, pk=None):
        return self._detail(svc.set_team(actor=request.user, audit=self.get_object(),
                                         lead_id=_int(request.data.get("lead_id")) or 0,
                                         team_ids=_ids(request.data.get("team_ids"))))

    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        return self._detail(svc.start_audit(actor=request.user, audit=self.get_object()))

    @action(detail=True, methods=["post"])
    def opinion(self, request, pk=None):
        return self._detail(svc.set_opinion(actor=request.user, audit=self.get_object(),
                                            opinion=_text(request, "opinion"),
                                            conclusion=_text(request, "conclusion")))

    @action(detail=True, methods=["post"])
    def draft(self, request, pk=None):
        return self._detail(svc.draft_report(actor=request.user, audit=self.get_object()))

    @action(detail=True, methods=["post"])
    def issue(self, request, pk=None):
        return self._detail(svc.issue_report(actor=request.user, audit=self.get_object()))

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        return self._detail(svc.close_audit(actor=request.user, audit=self.get_object()))

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return self._detail(svc.cancel_audit(actor=request.user, audit=self.get_object(),
                                             reason=_text(request, "reason")))

    @action(detail=True, methods=["post"])
    def notes(self, request, pk=None):
        a = self.get_object()
        svc.add_note(actor=request.user, audit=a, text=_text(request, "text"))
        return self._detail(a, status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def checks(self, request, pk=None):
        a = self.get_object()
        work.add_check(actor=request.user, audit=a, question=_text(request, "question"),
                       reference=_text(request, "reference"))
        return self._detail(a, status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path=r"checks/(?P<check_id>[^/.]+)/record")
    def record(self, request, pk=None, check_id=None):
        a = self.get_object()
        work.record_check(actor=request.user, check=get_object_or_404(ChecklistItem, pk=check_id, audit=a),
                          result=_text(request, "result"), notes=_text(request, "notes"))
        return self._detail(a)

    @action(detail=True, methods=["post"])
    def findings(self, request, pk=None):
        a = self.get_object()
        d = request.data
        work.add_finding(actor=request.user, audit=a, title=_text(request, "title"),
                         severity=_text(request, "severity") or Finding.Severity.MINOR,
                         condition=_text(request, "condition"), criteria=_text(request, "criteria"),
                         cause=_text(request, "cause"), effect=_text(request, "effect"),
                         recommendation=_text(request, "recommendation"), check_id=d.get("test_item_id") or None)
        return self._detail(a, status.HTTP_201_CREATED)

    def _finding(self, a, finding_id) -> Finding:
        return get_object_or_404(Finding, pk=finding_id, audit=a)

    @action(detail=True, methods=["post"], url_path=r"findings/(?P<finding_id>[^/.]+)/update")
    def finding_update(self, request, pk=None, finding_id=None):
        a = self.get_object()
        fields = {k: request.data[k] for k in work.FINDING_FIELDS if k in request.data}
        work.update_finding(actor=request.user, finding=self._finding(a, finding_id), **fields)
        return self._detail(a)

    @action(detail=True, methods=["post"], url_path=r"findings/(?P<finding_id>[^/.]+)/respond")
    def respond(self, request, pk=None, finding_id=None):
        a = self.get_object()
        follow.respond(actor=request.user, finding=self._finding(a, finding_id),
                       agreed=_bool(request.data.get("agreed")), response=_text(request, "response"))
        return self._detail(a)

    @action(detail=True, methods=["post"], url_path=r"findings/(?P<finding_id>[^/.]+)/nc")
    def nc(self, request, pk=None, finding_id=None):
        a = self.get_object()
        work.raise_nonconformity(actor=request.user, finding=self._finding(a, finding_id))
        return self._detail(a)

    @action(detail=True, methods=["post"], url_path=r"findings/(?P<finding_id>[^/.]+)/actions")
    def add_action(self, request, pk=None, finding_id=None):
        a = self.get_object()
        follow.add_action(actor=request.user, finding=self._finding(a, finding_id),
                          description=_text(request, "description"), owner_id=_int(request.data.get("owner_id")),
                          due_on=_opt_date(request, "due_on"))
        return self._detail(a, status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        a = self.get_object()
        if not selectors.audits(request.user, a):
            return Response([])
        return Response(HistorySerializer(history(a), many=True).data)


class ActionListView(APIView):
    """GET /internal-audit/actions?entity=&scope=mine|all&state=open|done — F11 follow-up."""

    def get(self, request):
        e = _entity(request)
        qs = selectors.visible_actions(request.user, e)
        p = request.query_params
        if p.get("scope") == "mine":
            qs = qs.filter(owner_id=request.user.pk)
        state = p.get("state", "open")
        if state == "open":
            qs = qs.exclude(status=AuditAction.Status.VERIFIED)
        elif state == "done":
            qs = qs.filter(status=AuditAction.Status.VERIFIED)
        today = timezone.localdate()
        return Response([{**s.action_row(x, request.user), "overdue": x.status == "open" and x.due_on < today}
                         for x in qs.order_by("due_on")[:500]])


class ActionStepView(APIView):
    """POST /internal-audit/actions/<id>/{implement,verify}."""

    def post(self, request, pk, step: str):
        x = get_object_or_404(AuditAction.objects.select_related("finding__audit"), pk=pk,
                              entity__in=accessible_entities(request.user))
        if step == "implement":
            follow.implement_action(actor=request.user, action=x, evidence=_text(request, "evidence"))
        elif step == "verify":
            follow.verify_action(actor=request.user, action=x, accepted=_bool(request.data.get("accepted")),
                                 note_text=_text(request, "note"))
        else:
            return Response(status=status.HTTP_404_NOT_FOUND)
        x.refresh_from_db()
        return Response(s.action_row(x, request.user))


class ReportView(APIView):
    """GET /internal-audit/reports/<code>?entity=&year=&start=&end= — R01–R04."""

    def get(self, request, code: str):
        e = _entity(request)
        ensure_perm(request.user, perms.REPORT, entity_id=e)
        today = timezone.localdate()
        start = _date(request.query_params.get("start") or today.replace(month=1, day=1).isoformat(), "start")
        end = _date(request.query_params.get("end") or today.isoformat(), "end")
        year = _int(request.query_params.get("year")) or today.year
        reports = {"plan": lambda: selectors.report_plan(e, year),
                   "findings": lambda: selectors.report_findings(e, start, end),
                   "actions": lambda: selectors.report_actions(e, start, end),
                   "coverage": lambda: selectors.report_coverage(e)}
        if code not in reports:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(reports[code]())
