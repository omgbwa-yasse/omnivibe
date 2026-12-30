"""Thin views of module 33: validate input, call a service or selector, serialize. No business rules here."""
from __future__ import annotations

import csv
import datetime as dt
import io

from django.core.exceptions import ValidationError
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from modules.hr.models import Employee
from omni.core.permissions import accessible_entities

from .. import defaults
from .. import models as m
from .. import permissions as perms
from ..guards import is_used
from ..selectors import visible_employees
from ..services import balance, compute, leave, overtime, period, punch, reports, schedule
from ..services import sheet as sheets
from ..services.common import require, require_entity
from ..settings import as_int
from . import serializers as s


def _input(serializer_class, request, **kw):
    ser = serializer_class(data=request.data, **kw)
    ser.is_valid(raise_exception=True)
    return ser.validated_data


def _input_query(serializer_class, request):
    ser = serializer_class(data=request.query_params)
    ser.is_valid(raise_exception=True)
    return ser.validated_data


def _entity(request) -> int:
    raw = request.query_params.get("entity") or (request.data.get("entity_id") if request.method != "GET" else None)
    if not raw or not accessible_entities(request.user).filter(pk=raw).exists():
        raise NotFound("entity")
    return int(raw)


def _day(value, default: dt.date | None) -> dt.date | None:
    return dt.date.fromisoformat(str(value)) if value else default


def _range(request) -> tuple[dt.date, dt.date]:
    today = timezone.localdate()
    return (_day(request.query_params.get("from"), today.replace(day=1)),  # type: ignore[return-value]
            _day(request.query_params.get("to"), today))


def _entities(request) -> list[int]:
    return list(accessible_entities(request.user).values_list("pk", flat=True))


# ── Self-service (F24) ──────────────────────────────────────────────────────────────────────
@api_view(["GET"])
def me(request):
    entity_id = _entity(request)
    e = Employee.objects.filter(entity_id=entity_id, user_id=request.user.pk).first()
    if e is None:
        return Response({"employee": None})
    today = timezone.localdate()
    p = period.period_for(entity_id, today)
    ts = period.timesheet(e, p)
    types = [{"id": str(t.pk), "code": t.code, "name": t.name, "unit": t.unit,
              "requires_attachment": t.requires_attachment, "deducts_balance": t.deducts_balance}
             for t in m.AbsenceType.objects.filter(entity_id=entity_id, is_active=True) if not t.sex or t.sex == e.sex]
    return Response({
        "employee": {"id": str(e.pk), "name": e.full_name, "number": e.number},
        "today": s.PunchSerializer(m.Punch.objects.filter(employee=e, day=today, cancelled_at__isnull=True),
                                   many=True).data,
        "days": s.DaySerializer(m.AttendanceDay.objects.filter(employee=e, date__gte=p.starts_on,
                                                                 date__lte=p.ends_on), many=True).data,
        "balances": balance.balances_of(e, today),
        "requests": s.LeaveRequestSerializer(e.leave_requests.select_related("absence_type", "employee")[:20],
                                             many=True, context={"request": request}).data,
        "timesheet": s.TimesheetSerializer(ts).data,
        "absence_types": types,
    })


@api_view(["POST"])
def me_punch(request):
    entity_id = _entity(request)
    e = get_object_or_404(Employee, entity_id=entity_id, user_id=request.user.pk)
    p = punch.punch(actor=request.user, employee=e, direction=request.data.get("direction", ""))
    return Response(s.PunchSerializer(p).data if p else {"ignored": True}, status=status.HTTP_201_CREATED)


# ── Employees: days, punches, schedule, balances, regularizations ───────────────────────────
class EmployeeTimeViewSet(viewsets.GenericViewSet):
    def get_queryset(self):
        return visible_employees(self.request.user)

    @action(detail=True, methods=["get"])
    def days(self, request, pk=None):
        e = self.get_object()
        start, end = _range(request)
        if request.query_params.get("recompute") == "true":
            require(request.user, perms.CORRECT, e)
            compute.compute_range(e, start, min(end, timezone.localdate()))
        days = m.AttendanceDay.objects.filter(employee=e, date__gte=start, date__lte=end).select_related(
            "absence_type")
        punches = m.Punch.objects.filter(employee=e, day__gte=start, day__lte=end)
        corrections = m.Correction.objects.filter(employee=e, date__gte=start, date__lte=end).values(
            "date", "kind", "before", "after", "reason", "created_at")
        return Response({"employee": {"id": str(e.pk), "name": e.full_name, "number": e.number},
                         "days": s.DaySerializer(days, many=True).data,
                         "punches": s.PunchSerializer(punches, many=True).data, "corrections": list(corrections)})

    @action(detail=True, methods=["post"])
    def punches(self, request, pk=None):
        e = self.get_object()
        d = _input(s.PunchInputSerializer, request)
        p = punch.punch(actor=request.user, employee=e, at=d.get("at"), direction=d["direction"],
                        source=m.Punch.Source.MANUAL, note=d["note"])
        return Response(s.PunchSerializer(p).data if p else {"ignored": True}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def schedule(self, request, pk=None):
        e = self.get_object()
        sch = get_object_or_404(m.WorkSchedule, pk=request.data.get("schedule_id"), entity_id=e.entity_id)
        a = schedule.assign_schedule(actor=request.user, employee=e, schedule=sch,
                                     starts_on=_day(request.data.get("starts_on"), timezone.localdate()),
                                     ends_on=_day(request.data.get("ends_on"), None))
        return Response({"id": str(a.pk)}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get", "post"])
    def balances(self, request, pk=None):
        e = self.get_object()
        if request.method == "POST":
            t = get_object_or_404(m.AbsenceType, pk=request.data.get("absence_type_id"), entity_id=e.entity_id)
            kind = "initial" if request.data.get("kind") == "initial" else "adjust"
            mv = balance.adjust(actor=request.user, employee=e, absence_type=t, days=request.data.get("days") or 0,
                                reason=str(request.data.get("reason", "")), kind=kind)
            return Response(s.MovementSerializer(mv).data, status=status.HTTP_201_CREATED)
        rows = balance.balances_of(e, _day(request.query_params.get("date"), timezone.localdate()))
        moves = m.BalanceMovement.objects.filter(balance__employee=e).select_related(
            "balance__absence_type", "balance__employee").order_by("-on", "-created_at")[:100]
        return Response({"balances": rows, "movements": s.MovementSerializer(moves, many=True).data})

    @action(detail=True, methods=["post"])
    def regularize(self, request, pk=None):
        e = self.get_object()
        r = period.regularize(actor=request.user, employee=e, about_date=_day(request.data.get("about_date"), None),
                              kind=str(request.data.get("kind", "")), reason=str(request.data.get("reason", "")),
                              minutes=int(request.data.get("minutes") or 0), days=request.data.get("days") or 0)
        return Response({"id": str(r.pk), "period": str(r.period)}, status=status.HTTP_201_CREATED)


class PunchViewSet(viewsets.GenericViewSet):
    def get_queryset(self):
        return m.Punch.objects.filter(employee__in=visible_employees(self.request.user))

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        p = punch.cancel_punch(actor=request.user, punch_obj=self.get_object(),
                               reason=str(request.data.get("reason", "")))
        return Response(s.PunchSerializer(p).data)


class AnomalyViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = s.AnomalySerializer

    def get_queryset(self):
        qs = m.Anomaly.objects.filter(employee__in=visible_employees(self.request.user, perms.CORRECT)).exclude(
            employee__user_id=self.request.user.pk).select_related("employee")
        p = self.request.query_params
        if ent := p.get("entity"):
            qs = qs.filter(entity_id=ent)
        qs = qs.filter(status=p.get("status", "open"))
        if k := p.get("kind"):
            qs = qs.filter(kind=k)
        return qs.order_by("-date")

    @action(detail=True, methods=["post"])
    def settle(self, request, pk=None):
        d = _input(s.SettleSerializer, request)
        a = punch.settle_anomaly(actor=request.user, anomaly=self.get_object(), action=d["action"],
                                 reason=d["reason"], at=d.get("at"), direction=d.get("direction", ""))
        a.refresh_from_db()
        return Response(s.AnomalySerializer(a).data)


# ── Leave requests ──────────────────────────────────────────────────────────────────────────
class LeaveRequestViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = s.LeaveRequestSerializer

    def get_queryset(self):
        S = m.LeaveRequest.Status
        qs = m.LeaveRequest.objects.filter(employee__in=visible_employees(self.request.user)).select_related(
            "employee", "absence_type")
        p = self.request.query_params
        if ent := p.get("entity"):
            qs = qs.filter(entity_id=ent)
        if p.get("scope") == "mine":
            qs = qs.filter(employee__user_id=self.request.user.pk)
        elif p.get("scope") == "to_approve":
            qs = qs.filter(status__in=[S.SUBMITTED, S.MANAGER_APPROVED, S.CANCEL_REQUESTED]).exclude(
                employee__user_id=self.request.user.pk)
        return leave.team_requests(qs, {**p.dict(), "_user": self.request.user.pk})

    def list(self, request, *args, **kwargs):
        resp = super().list(request, *args, **kwargs)
        if request.query_params.get("scope") == "to_approve":
            rows = resp.data["data"] if isinstance(resp.data, dict) else resp.data
            keep = [r for r in rows if {"approve", "cancel"} & set(r["allowed_actions"])]
            if isinstance(resp.data, dict):
                resp.data["data"], resp.data["total"] = keep, len(keep)
            else:
                resp.data = keep
        return resp

    def create(self, request):
        d = _input(s.LeaveInputSerializer, request)
        entity_id = _entity(request)
        if d.get("employee_id"):
            e = get_object_or_404(visible_employees(request.user, perms.REQUEST_FOR_OTHERS), pk=d["employee_id"],
                                  entity_id=entity_id)
        else:
            e = get_object_or_404(Employee, entity_id=entity_id, user_id=request.user.pk)
        t = get_object_or_404(m.AbsenceType, pk=d["absence_type_id"], entity_id=entity_id)
        data = {"absence_type": t, **{k: d.get(k) for k in ("starts_on", "ends_on", "start_afternoon",
                                                            "end_morning", "hours", "reason")}}
        req, warnings = leave.create_request(actor=request.user, employee=e, submit=d["submit"], data=data)
        return Response({**s.LeaveRequestSerializer(req, context={"request": request}).data, "warnings": warnings},
                        status=status.HTTP_201_CREATED)

    def _out(self, req):
        req.refresh_from_db()
        return Response(s.LeaveRequestSerializer(req, context={"request": self.request}).data)

    @action(detail=False, methods=["get"])
    def preview(self, request):
        """Days due and balance after, before submitting (F09 step 3)."""
        entity_id = _entity(request)
        p = request.query_params
        if p.get("employee"):
            e = get_object_or_404(visible_employees(request.user), pk=p["employee"])
        else:
            e = get_object_or_404(Employee, entity_id=entity_id, user_id=request.user.pk)
        t = get_object_or_404(m.AbsenceType, pk=p.get("type"), entity_id=entity_id)
        start, end = _day(p.get("from"), None), _day(p.get("to"), None)
        if not start or not end:
            raise ValidationError({"from": ["Give both dates."]})
        days = leave.days_due(e, t, start, end, start_afternoon=p.get("start_afternoon") == "true",
                              end_morning=p.get("end_morning") == "true", hours=p.get("hours") or None)
        free = balance.available(e, t, start) if t.deducts_balance else None
        return Response({"days": str(days), "available": str(free) if free is not None else None,
                         "after": str(free - days) if free is not None else None})

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        return self._out(leave.submit_request(actor=request.user, req=self.get_object()))

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return self._out(leave.approve(actor=request.user, req=self.get_object(),
                                       note=str(request.data.get("note", ""))))

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        return self._out(leave.reject(actor=request.user, req=self.get_object(),
                                      note=str(request.data.get("note", ""))))

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return self._out(leave.cancel(actor=request.user, req=self.get_object(),
                                      reason=str(request.data.get("reason", ""))))

    @action(detail=True, methods=["post"])
    def shorten(self, request, pk=None):
        return self._out(leave.shorten(actor=request.user, req=self.get_object(),
                                       new_end=_day(request.data.get("ends_on"), None),
                                       reason=str(request.data.get("reason", ""))))

    @action(detail=True, methods=["post"])
    def attach(self, request, pk=None):
        f = request.FILES.get("file")
        if f is None:
            raise ValidationError({"file": ["A file is required."]})
        return self._out(leave.attach(actor=request.user, req=self.get_object(), upload=f))

    @action(detail=True, methods=["get"])
    def attachment(self, request, pk=None):
        r = self.get_object()
        if not r.attachment or not leave.can_read_reason(request.user, r):
            raise NotFound("attachment")
        return FileResponse(r.attachment.open("rb"), as_attachment=True, filename=r.attachment_name)


@api_view(["POST"])
def collective(request):
    entity_id = _entity(request)
    require_entity(request.user, perms.REQUEST_FOR_OTHERS, entity_id)
    t = get_object_or_404(m.AbsenceType, pk=request.data.get("absence_type_id"), entity_id=entity_id)
    emps = visible_employees(request.user, perms.REQUEST_FOR_OTHERS).filter(
        entity_id=entity_id, status__in=["probation", "active"])
    if units := request.data.get("unit_ids"):
        emps = emps.filter(unit_id__in=units)
    if ids := request.data.get("employee_ids"):
        emps = emps.filter(pk__in=ids)
    out = leave.collective(actor=request.user, employees=list(emps), absence_type=t,
                           starts_on=_day(request.data.get("starts_on"), None),
                           ends_on=_day(request.data.get("ends_on"), None), reason=str(request.data.get("reason", "")))
    return Response(out, status=status.HTTP_201_CREATED)


@api_view(["GET", "POST"])
def delegations(request):
    entity_id = _entity(request)
    if request.method == "POST":
        leave.delegate(actor=request.user, entity_id=entity_id, delegate_id=int(request.data["delegate_id"]),
                       starts_on=_day(request.data.get("starts_on"), None),
                       ends_on=_day(request.data.get("ends_on"), None))
    rows = m.ApprovalDelegation.objects.filter(entity_id=entity_id, delegator=request.user).select_related("delegate")
    return Response([{"id": str(d.pk), "delegate": d.delegate.get_full_name() or d.delegate.username,
                      "starts_on": d.starts_on, "ends_on": d.ends_on} for d in rows])


# ── Overtime, adjustments ───────────────────────────────────────────────────────────────────
class OvertimeViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = s.OvertimeSerializer

    def get_queryset(self):
        qs = m.OvertimeEntry.objects.filter(employee__in=visible_employees(self.request.user, perms.APPROVE)).exclude(
            employee__user_id=self.request.user.pk).select_related("employee", "rule")
        p = self.request.query_params
        if ent := p.get("entity"):
            qs = qs.filter(entity_id=ent)
        return qs.filter(status=p.get("status", "proposed")).order_by("-date")

    @action(detail=True, methods=["post"])
    def decide(self, request, pk=None):
        e = overtime.decide(actor=request.user, entry=self.get_object(), decision=str(request.data.get("decision")),
                            note=str(request.data.get("note", "")))
        return Response({**s.OvertimeSerializer(e).data, "warning": overtime.weekly_warning(e)})


class AdjustmentViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = s.MovementSerializer
    pagination_class = None

    def get_queryset(self):
        qs = m.BalanceMovement.objects.filter(
            balance__employee__in=visible_employees(self.request.user, perms.ADJUST_BALANCE), approved=False
        ).select_related("balance__employee", "balance__absence_type")
        if ent := self.request.query_params.get("entity"):
            qs = qs.filter(entity_id=ent)
        return qs

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return Response(s.MovementSerializer(balance.approve_adjustment(actor=request.user,
                                                                       movement=self.get_object())).data)


# ── Periods and timesheets ──────────────────────────────────────────────────────────────────
class PeriodViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = s.PeriodSerializer
    pagination_class = None

    def get_queryset(self):
        qs = m.AttendancePeriod.objects.filter(entity_id__in=_entities(self.request))
        if ent := self.request.query_params.get("entity"):
            qs = qs.filter(entity_id=ent)
        return qs

    def list(self, request, *args, **kwargs):
        if ent := request.query_params.get("entity"):
            period.period_for(_entity(request), timezone.localdate())
            del ent
        return Response(s.PeriodSerializer(self.get_queryset()[:24], many=True).data)

    @action(detail=True, methods=["get"])
    def timesheets(self, request, pk=None):
        p = self.get_object()
        emps = visible_employees(request.user, perms.CORRECT).filter(entity_id=p.entity_id, hired_on__lte=p.ends_on)
        emps = emps.exclude(left_on__lt=p.starts_on).exclude(user_id=request.user.pk)
        return Response(s.TimesheetSerializer([period.timesheet(e, p) for e in emps], many=True).data)

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        p = period.close_period(actor=request.user, period=self.get_object(),
                                force_reason=str(request.data.get("force_reason", "")))
        return Response(s.PeriodSerializer(p).data)

    @action(detail=True, methods=["post"])
    def reopen(self, request, pk=None):
        p = period.reopen_period(actor=request.user, period=self.get_object(),
                                 reason=str(request.data.get("reason", "")))
        return Response(s.PeriodSerializer(p).data)


class TimesheetViewSet(viewsets.GenericViewSet):
    def get_queryset(self):
        return m.Timesheet.objects.filter(employee__in=visible_employees(self.request.user))

    @action(detail=True, methods=["post"])
    def validate(self, request, pk=None):
        ts = period.validate_timesheet(actor=request.user, ts=self.get_object())
        return Response(s.TimesheetSerializer(ts).data)


# ── Configuration ───────────────────────────────────────────────────────────────────────────
class ScheduleViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = s.ScheduleSerializer
    pagination_class = None
    FIELDS = ("code", "name", "kind", "cycle_weeks", "cycle_start", "flexible_weekly_minutes", "late_tolerance",
              "is_default", "is_active")

    def get_queryset(self):
        qs = m.WorkSchedule.objects.filter(entity_id__in=_entities(self.request)).prefetch_related("slots")
        if ent := self.request.query_params.get("entity"):
            qs = qs.filter(entity_id=ent)
        return qs

    def _save(self, request, instance=None):
        entity_id = instance.entity_id if instance else _entity(request)
        data = {k: request.data[k] for k in self.FIELDS if k in request.data}
        for k in ("cycle_start", "flexible_weekly_minutes", "late_tolerance"):
            if k in data and data[k] in ("", None):
                data[k] = None
        sch, warnings = schedule.save_schedule(actor=request.user, entity_id=entity_id, data=data,
                                               slots=request.data.get("slots") or [], schedule=instance)
        sch = m.WorkSchedule.objects.prefetch_related("slots").get(pk=sch.pk)
        return Response({**s.ScheduleSerializer(sch).data, "warnings": warnings},
                        status=status.HTTP_200_OK if instance else status.HTTP_201_CREATED)

    def create(self, request):
        return self._save(request)

    def partial_update(self, request, pk=None):
        return self._save(request, self.get_object())


class HolidayViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = s.HolidaySerializer
    pagination_class = None

    def get_queryset(self):
        qs = m.Holiday.objects.filter(entity_id__in=_entities(self.request))
        if ent := self.request.query_params.get("entity"):
            qs = qs.filter(entity_id=ent)
        if y := self.request.query_params.get("year"):
            qs = qs.filter(date__year=y)
        return qs

    def create(self, request):
        d = _input(s.HolidaySerializer, request)
        h = schedule.save_holiday(actor=request.user, entity_id=_entity(request), **d)
        return Response(s.HolidaySerializer(h).data, status=status.HTTP_201_CREATED)

    def destroy(self, request, pk=None):
        schedule.delete_holiday(actor=request.user, holiday=self.get_object())
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=["post"])
    def generate(self, request):
        entity_id = _entity(request)
        require_entity(request.user, perms.MANAGE_REFERENCE, entity_id)
        year = int(request.data.get("year") or timezone.localdate().year)
        return Response({"created": schedule.generate_holidays(entity_id, year)})


REFERENCES = {"absence-types": m.AbsenceType, "accrual-rules": m.AccrualRule, "overtime-rules": m.OvertimeRule}
LOCKED_BEHAVIOUR = {"unit", "deducts_balance", "paid", "counts_as_service", "calendar_days"}


def _reference_viewset(model_cls):
    serializer = s.reference_serializer(model_cls)

    class ReferenceViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
        serializer_class = serializer
        pagination_class = None

        def get_queryset(self):
            qs = model_cls.objects.filter(entity_id__in=_entities(self.request))
            if ent := self.request.query_params.get("entity"):
                qs = qs.filter(entity_id=ent)
            return qs

        def create(self, request):
            entity_id = _entity(request)
            require_entity(request.user, perms.MANAGE_REFERENCE, entity_id)
            ser = serializer(data=request.data)
            ser.is_valid(raise_exception=True)
            obj = model_cls(entity_id=entity_id, created_by=request.user, **ser.validated_data)
            obj.full_clean()
            obj.save()
            return Response(serializer(obj).data, status=status.HTTP_201_CREATED)

        def partial_update(self, request, pk=None):
            obj = self.get_object()
            require_entity(request.user, perms.MANAGE_REFERENCE, obj.entity_id)
            ser = serializer(obj, data=request.data, partial=True)
            ser.is_valid(raise_exception=True)
            if model_cls is m.AbsenceType and is_used(obj):          # RG06
                changed = [k for k in LOCKED_BEHAVIOUR & set(ser.validated_data)
                           if ser.validated_data[k] != getattr(obj, k)]
                if changed:
                    raise ValidationError({k: ["Used type: this behaviour is locked (RG06)."] for k in changed})
            for k, v in ser.validated_data.items():
                setattr(obj, k, v)
            obj.updated_by = request.user
            obj.full_clean()
            obj.save()
            return Response(serializer(obj).data)

        def destroy(self, request, pk=None):
            obj = self.get_object()
            require_entity(request.user, perms.MANAGE_REFERENCE, obj.entity_id)
            if getattr(obj, "is_system", False) or is_used(obj):
                raise ValidationError({"__all__": ["This value is used: archive it instead."]})
            obj.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

    ReferenceViewSet.__name__ = f"{model_cls.__name__}ViewSet"
    return ReferenceViewSet


@api_view(["POST"])
def install_defaults(request):
    entity_id = _entity(request)
    require_entity(request.user, perms.ADMIN, entity_id)
    return Response(defaults.install(entity_id))


# ── Reports and exports ─────────────────────────────────────────────────────────────────────
@api_view(["GET"])
def report(request, name: str):
    entity_id = _entity(request)
    emps = visible_employees(request.user, perms.REPORT).filter(entity_id=entity_id)
    start, end = _range(request)
    on = _day(request.query_params.get("date"), timezone.localdate())
    builders = {
        "today": lambda: reports.today(emps, on),
        "absenteeism": lambda: reports.absenteeism(emps, start, end),
        "lateness": lambda: reports.lateness(emps, start, end),
        "balances": lambda: reports.balances(emps, on),
        "liability": lambda: reports.liability(emps, on),
        "by_type": lambda: reports.by_type(emps, start, end),
        "overtime": lambda: reports.overtime(emps, start, end),
        "closing": lambda: reports.closing(emps, entity_id, on),
        "approval_delay": lambda: reports.approval_delay(emps, start, end),
    }
    if name not in builders:
        raise NotFound(name)
    return Response(builders[name]())


@api_view(["GET"])
def team(request):
    """F19 — team calendar (visible employees of a unit or of the entity)."""
    entity_id = _entity(request)
    emps = visible_employees(request.user).filter(entity_id=entity_id,
                                                  status__in=["probation", "active", "suspended"])
    if unit := request.query_params.get("unit"):
        emps = emps.filter(unit_id=unit)
    start, end = _range(request)
    return Response(reports.team_calendar(emps, start, end, request.user,
                                          as_int("team.absence_alert_percent", entity_id)))


@api_view(["GET", "POST"])
def sheet(request):
    """F25 — attendance sheet of a unit for one day: read it, or save the arrivals and departures typed."""
    entity_id = _entity(request)
    if request.method == "POST":
        data = _input(s.SheetInputSerializer, request)
        n = sheets.save(actor=request.user, entity_id=entity_id, day=data["date"], rows=data["rows"],
                        note=data["note"])
        return Response({"saved": n})
    query = _input_query(s.SheetQuerySerializer, request)
    return Response(sheets.read(actor=request.user, entity_id=entity_id,
                                day=query.get("date") or timezone.localdate(), unit_id=query.get("unit")))


@api_view(["GET"])
def export(request):
    """F20 — CSV of the days of a period, or iCalendar of approved absences and holidays.

    The iCalendar is asked with `as=ics`: `format` is reserved by DRF for content negotiation."""
    entity_id = _entity(request)
    emps = visible_employees(request.user, perms.REPORT).filter(entity_id=entity_id)
    start, end = _range(request)
    if request.query_params.get("as") == "ics":
        from ..interop import to_ics
        reqs = m.LeaveRequest.objects.filter(employee__in=emps, status=m.LeaveRequest.Status.APPROVED,
                                             starts_on__lte=end, ends_on__gte=start).select_related(
            "employee", "absence_type")
        holidays = m.Holiday.objects.filter(entity_id=entity_id, date__gte=start, date__lte=end)
        resp = HttpResponse(to_ics(reqs, holidays, request.user), content_type="text/calendar; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="absences-{start}-{end}.ics"'
        return resp
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["matricule", "employe", "date", "statut", "prevu_min", "realise_min", "absence_min", "absence_type",
                "retard_min", "heures_sup_min", "nuit_min"])
    for d in m.AttendanceDay.objects.filter(employee__in=emps, date__gte=start, date__lte=end).select_related(
            "employee", "absence_type").order_by("employee__number", "date"):
        w.writerow([d.employee.number, d.employee.full_name, d.date, d.status, d.planned_minutes, d.worked_minutes,
                    d.absence_minutes, d.absence_type.code if d.absence_type else "", d.late_minutes,
                    d.overtime_minutes, d.night_minutes])
    resp = HttpResponse(buf.getvalue(), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="presences-{start}-{end}.csv"'
    return resp


IMPORTS = {"punches": "import_punches", "balances": "import_balances"}


@api_view(["POST"])
def import_file(request, kind: str):
    """F20 — CSV imports (`punches`: matricule;date-heure;sens — `balances`: matricule;code_type;jours[;date]);
    `dry_run=true` simulates and returns the per-line error report."""
    if kind not in IMPORTS:
        raise NotFound(kind)
    entity_id = _entity(request)
    require_entity(request.user, perms.IMPORT if kind == "punches" else perms.ADJUST_BALANCE, entity_id)
    from .. import interop
    f = request.FILES.get("file")
    if f is None:
        raise ValidationError({"file": ["A file is required."]})
    if f.size > 5 * 1024 * 1024:
        raise ValidationError({"file": ["File too large (5 MB max)."]})
    try:
        content = f.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValidationError({"file": ["The file must be UTF-8 text (CSV)."]}) from None
    dry_run = str(request.data.get("dry_run")).lower() in ("true", "1", "on")
    run = getattr(interop, IMPORTS[kind])
    return Response(run(actor=request.user, entity_id=entity_id, content=content, dry_run=dry_run))
