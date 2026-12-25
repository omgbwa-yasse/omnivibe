"""Thin views of module 78: validate input, call a service or selector, serialize. No business rules here."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from modules.hr.models import Employee
from omni.core.permissions import PermissionDenied, accessible_entities

from .. import defaults, interop
from .. import models as m
from .. import permissions as perms
from ..guards import is_used
from ..selectors import units_with
from ..services import reports, roster, swap
from ..services.common import can_unit, require_entity, require_unit
from . import serializers as s


def _entity(request) -> int:
    raw = request.query_params.get("entity") or (request.data.get("entity_id") if request.method != "GET" else None)
    if not raw or not accessible_entities(request.user).filter(pk=raw).exists():
        raise NotFound("entity")
    return int(raw)


def _entities(request) -> list[int]:
    return list(accessible_entities(request.user).values_list("pk", flat=True))


def _day(value, default: dt.date | None = None) -> dt.date | None:
    return dt.date.fromisoformat(str(value)) if value else default


def _range(request) -> tuple[dt.date, dt.date]:
    today = timezone.localdate()
    monday = today - dt.timedelta(days=today.weekday())
    start = _day(request.query_params.get("from"), monday)
    return start, _day(request.query_params.get("to"), start + dt.timedelta(days=6))


def _get(model, request, pk, **kw):
    return get_object_or_404(model, pk=pk, entity_id__in=_entities(request), **kw)


def _shift_kwargs(d: dict, entity_id: int) -> dict:
    kw = {}
    if "shift_type_id" in d:
        kw["shift_type"] = get_object_or_404(m.ShiftType, pk=d["shift_type_id"], entity_id=entity_id) \
            if d["shift_type_id"] else None
    if "post_id" in d:
        kw["post"] = get_object_or_404(m.WorkPost, pk=d["post_id"], entity_id=entity_id) if d["post_id"] else None
    for k in ("starts_at", "ends_at", "break_minutes", "kind", "note"):
        if d.get(k) is not None:
            kw[k] = d[k]
    return kw


# ── Self-service (F12) ──────────────────────────────────────────────────────────────────────
@api_view(["GET"])
def me(request):
    entity_id = _entity(request)
    e = Employee.objects.filter(entity_id=entity_id, user_id=request.user.pk).first()
    if e is None:
        return Response({"employee": None})
    start = timezone.localdate()
    shifts = roster.my_shifts(e, start, start + dt.timedelta(days=42))
    swaps = m.SwapRequest.objects.filter(Q(requester=e) | Q(colleague=e), entity_id=entity_id).select_related(
        "shift__roster", "their_shift", "requester", "colleague")
    return Response({"employee": {"id": str(e.pk), "name": e.full_name, "unit_id": e.unit_id},
                     "shifts": s.ShiftSerializer(shifts, many=True).data,
                     "swaps": s.SwapSerializer(list(swaps)[:30], many=True, context={"request": request}).data})


@api_view(["GET"])
def me_ics(request):
    entity_id = _entity(request)
    e = get_object_or_404(Employee, entity_id=entity_id, user_id=request.user.pk)
    start = timezone.localdate() - dt.timedelta(days=7)
    body = interop.to_ics(roster.my_shifts(e, start, start + dt.timedelta(days=100)), e.full_name)
    resp = HttpResponse(body, content_type="text/calendar; charset=utf-8")
    resp["Content-Disposition"] = 'attachment; filename="mon-planning.ics"'
    return resp


@api_view(["GET"])
def colleagues(request):
    """Colleagues of the unit one may ask for a swap, with their published shifts to come."""
    entity_id = _entity(request)
    e = get_object_or_404(Employee, entity_id=entity_id, user_id=request.user.pk)
    today = timezone.localdate()
    out = []
    for c in Employee.objects.filter(entity_id=entity_id, unit_id=e.unit_id, status__in=["probation", "active"])\
            .exclude(pk=e.pk).order_by("last_name"):
        out.append({"id": str(c.pk), "name": c.full_name,
                    "shifts": [{"id": str(x.pk), "date": str(x.date), "label": x.shift_type.code if x.shift_type
                                else f"{timezone.localtime(x.starts_at):%H:%M}"}
                               for x in roster.my_shifts(c, today, today + dt.timedelta(days=42))]})
    return Response(out)


# ── Rosters ─────────────────────────────────────────────────────────────────────────────────
class RosterViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = s.RosterSerializer
    pagination_class = None

    def get_queryset(self):
        qs = m.Roster.objects.filter(entity_id__in=_entities(self.request)).select_related("unit")
        if ent := self.request.query_params.get("entity"):
            qs = qs.filter(entity_id=ent, unit_id__in=units_with(self.request.user, perms.VIEW, int(ent)))
        else:
            qs = qs.none()
        if unit := self.request.query_params.get("unit"):
            qs = qs.filter(unit_id=unit)
        return qs[:60]

    def get_object(self):
        r = _get(m.Roster.objects.select_related("unit"), self.request, self.kwargs["pk"])
        if not can_unit(self.request.user, perms.VIEW, r.entity_id, r.unit_id):
            raise NotFound("roster")
        return r

    def create(self, request):
        entity_id = _entity(request)
        r = roster.create_roster(actor=request.user, entity_id=entity_id, unit_id=int(request.data.get("unit_id")),
                                 starts_on=_day(request.data.get("starts_on")),
                                 ends_on=_day(request.data.get("ends_on")), name=str(request.data.get("name", "")))
        return Response(s.RosterSerializer(r).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def grid(self, request, pk=None):
        """F05 — week grid: employees of the unit (and its teams) × days, with the shifts and the issues."""
        r = self.get_object()
        start = max(_day(request.query_params.get("from"), r.starts_on), r.starts_on)
        end = min(start + dt.timedelta(days=6), r.ends_on)
        shifts = r.shifts.filter(date__gte=start, date__lte=end).select_related("employee", "shift_type", "post")
        members = Employee.objects.filter(entity_id=r.entity_id).filter(
            pk__in=m.TeamMember.objects.filter(team__unit_id=r.unit_id).values("employee_id")) | \
            Employee.objects.filter(entity_id=r.entity_id, unit_id=r.unit_id,
                                    status__in=["probation", "active", "suspended"])
        issues = roster.violations(r) if request.query_params.get("check") == "true" else []
        return Response({"roster": s.RosterSerializer(r).data, "from": start, "to": end,
                         "employees": [{"id": str(e.pk), "name": e.full_name, "number": e.number}
                                       for e in members.distinct().order_by("last_name")],
                         "shifts": s.ShiftSerializer(shifts, many=True).data, "issues": issues,
                         "can_plan": can_unit(request.user, perms.PLAN, r.entity_id, r.unit_id),
                         "can_publish": can_unit(request.user, perms.PUBLISH, r.entity_id, r.unit_id),
                         "can_lock": can_unit(request.user, perms.LOCK, r.entity_id, r.unit_id)})

    @action(detail=True, methods=["post"])
    def shifts(self, request, pk=None):
        r = self.get_object()
        d = s.ShiftInputSerializer(data=request.data)
        d.is_valid(raise_exception=True)
        e = get_object_or_404(Employee, pk=d.validated_data.get("employee_id"), entity_id=r.entity_id)
        shift, warnings = roster.add_shift(actor=request.user, roster=r, employee=e,
                                           date=d.validated_data.get("date"),
                                           **_shift_kwargs(d.validated_data, r.entity_id))
        return Response({**s.ShiftSerializer(shift).data, "warnings": warnings}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def generate(self, request, pk=None):
        r = self.get_object()
        team = get_object_or_404(m.Team, pk=request.data.get("team_id"), entity_id=r.entity_id)
        cycle = get_object_or_404(m.RotationCycle, pk=request.data.get("cycle_id"), entity_id=r.entity_id)
        post = get_object_or_404(m.WorkPost, pk=request.data["post_id"], entity_id=r.entity_id) \
            if request.data.get("post_id") else None
        return Response(roster.generate(actor=request.user, roster=r, team=team, cycle=cycle, post=post,
                                        start=_day(request.data.get("from")), end=_day(request.data.get("to"))))

    @action(detail=True, methods=["post"], url_path="copy-week")
    def copy_week(self, request, pk=None):
        return Response(roster.copy_week(actor=request.user, roster=self.get_object(),
                                         source_monday=_day(request.data.get("source")),
                                         target_monday=_day(request.data.get("target"))))

    @action(detail=True, methods=["get"])
    def issues(self, request, pk=None):
        return Response(roster.violations(self.get_object()))

    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        return Response(s.RosterSerializer(roster.publish(actor=request.user, roster=self.get_object())).data)

    @action(detail=True, methods=["post"])
    def lock(self, request, pk=None):
        return Response(s.RosterSerializer(roster.lock(actor=request.user, roster=self.get_object())).data)

    @action(detail=True, methods=["post"])
    def reopen(self, request, pk=None):
        return Response(s.RosterSerializer(roster.reopen(actor=request.user, roster=self.get_object(),
                                                         reason=str(request.data.get("reason", "")))).data)

    @action(detail=True, methods=["post"], url_path="import")
    def import_shifts(self, request, pk=None):
        """F15 — CSV `matricule;date;code_quart[;code_poste]`, `dry_run=true` to simulate."""
        r = self.get_object()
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
        return Response(interop.import_shifts(actor=request.user, roster=r, content=content, dry_run=dry_run))

    @action(detail=True, methods=["get"])
    def export(self, request, pk=None):
        """F14 — CSV (default) or iCalendar (`as=ics`) of the roster."""
        r = self.get_object()
        shifts = r.shifts.select_related("employee", "shift_type", "post")
        if request.query_params.get("as") == "ics":
            resp = HttpResponse(interop.to_ics(shifts.filter(status="planned"), str(r)),
                                content_type="text/calendar; charset=utf-8")
            resp["Content-Disposition"] = f'attachment; filename="planning-{r.starts_on}.ics"'
            return resp
        resp = HttpResponse(interop.to_csv(shifts), content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="planning-{r.starts_on}.csv"'
        return resp


class ShiftViewSet(viewsets.GenericViewSet):
    def get_object(self):
        shift = _get(m.Shift.objects.select_related("roster", "employee"), self.request, self.kwargs["pk"])
        if not (can_unit(self.request.user, perms.VIEW, shift.entity_id, shift.roster.unit_id)
                or shift.employee.user_id == self.request.user.pk):
            raise NotFound("shift")
        return shift

    def partial_update(self, request, pk=None):
        shift = self.get_object()
        d = s.ShiftInputSerializer(data=request.data, partial=True)
        d.is_valid(raise_exception=True)
        kw = _shift_kwargs(d.validated_data, shift.entity_id)
        if d.validated_data.get("employee_id"):
            kw["employee"] = get_object_or_404(Employee, pk=d.validated_data["employee_id"],
                                               entity_id=shift.entity_id)
        if d.validated_data.get("date"):
            kw["date"] = d.validated_data["date"]
        shift, warnings = roster.update_shift(actor=request.user, shift=shift,
                                              reason=d.validated_data.get("reason", ""), **kw)
        return Response({**s.ShiftSerializer(shift).data, "warnings": warnings})

    def destroy(self, request, pk=None):
        out = roster.cancel_shift(actor=request.user, shift=self.get_object(),
                                  reason=str(request.query_params.get("reason") or request.data.get("reason", "")))
        return Response(s.ShiftSerializer(out).data if out else None,
                        status=status.HTTP_200_OK if out else status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        return Response(list(self.get_object().changes.values("kind", "before", "after", "reason", "created_at")))


# ── Swaps (F11) ─────────────────────────────────────────────────────────────────────────────
class SwapViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = s.SwapSerializer
    pagination_class = None

    def get_queryset(self):
        entity_id = _entity(self.request)
        qs = m.SwapRequest.objects.filter(entity_id=entity_id).select_related(
            "shift__roster", "their_shift", "requester", "colleague")
        if self.request.query_params.get("scope") == "to_approve":
            return qs.filter(status="accepted", shift__roster__unit_id__in=units_with(
                self.request.user, perms.APPROVE, entity_id))
        return qs.filter(Q(requester__user_id=self.request.user.pk) | Q(colleague__user_id=self.request.user.pk))

    def get_object(self):
        return _get(m.SwapRequest.objects.select_related("shift__roster", "requester", "colleague"), self.request,
                    self.kwargs["pk"])

    def create(self, request):
        shift = _get(m.Shift.objects.select_related("roster", "employee"), request, request.data.get("shift_id"))
        colleague = get_object_or_404(Employee, pk=request.data.get("colleague_id"), entity_id=shift.entity_id)
        theirs = _get(m.Shift.objects.select_related("roster"), request, request.data["their_shift_id"]) \
            if request.data.get("their_shift_id") else None
        req = swap.request_swap(actor=request.user, shift=shift, colleague=colleague, their_shift=theirs,
                                note=str(request.data.get("note", "")))
        return Response(s.SwapSerializer(req, context={"request": request}).data, status=status.HTTP_201_CREATED)

    def _out(self, req):
        return Response(s.SwapSerializer(req, context={"request": self.request}).data)

    @action(detail=True, methods=["post"])
    def answer(self, request, pk=None):
        return self._out(swap.answer(actor=request.user, req=self.get_object(),
                                     accept=request.data.get("accept") in (True, "true", "1")))

    @action(detail=True, methods=["post"])
    def decide(self, request, pk=None):
        return self._out(swap.decide(actor=request.user, req=self.get_object(),
                                     approve=request.data.get("approve") in (True, "true", "1"),
                                     note=str(request.data.get("note", ""))))

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return self._out(swap.cancel(actor=request.user, req=self.get_object()))


# ── References (F01–F04) ────────────────────────────────────────────────────────────────────
REFERENCES = {"shift-types": (m.ShiftType, s.ShiftTypeSerializer), "posts": (m.WorkPost, s.WorkPostSerializer),
              "teams": (m.Team, s.TeamSerializer), "cycles": (m.RotationCycle, s.CycleSerializer),
              "requirements": (m.Requirement, s.RequirementSerializer)}


def _reference_viewset(model_cls, serializer):
    class ReferenceViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
        serializer_class = serializer
        pagination_class = None

        def get_queryset(self):
            qs = model_cls.objects.filter(entity_id__in=_entities(self.request))
            if ent := self.request.query_params.get("entity"):
                qs = qs.filter(entity_id=ent)
            return qs

        def _check_refs(self, entity_id: int, data: dict) -> None:
            from omni.core.models import Unit
            if "unit_id" in data and not Unit.objects.filter(pk=data["unit_id"], entity_id=entity_id).exists():
                raise ValidationError({"unit_id": ["Unknown unit."]})
            for key, model in (("post_id", m.WorkPost), ("shift_type_id", m.ShiftType)):
                if key in data and not model.objects.filter(pk=data[key], entity_id=entity_id).exists():
                    raise ValidationError({key: ["Unknown value."]})

        @transaction.atomic
        def create(self, request):
            entity_id = _entity(request)
            require_entity(request.user, perms.MANAGE_REFERENCE, entity_id)
            ser = serializer(data=request.data)
            ser.is_valid(raise_exception=True)
            self._check_refs(entity_id, ser.validated_data)
            obj = model_cls(entity_id=entity_id, created_by=request.user, **ser.validated_data)
            obj.full_clean()
            obj.save()
            if model_cls is m.RotationCycle:
                _save_days(obj, request.data.get("days") or [])
            return Response(serializer(obj).data, status=status.HTTP_201_CREATED)

        @transaction.atomic
        def partial_update(self, request, pk=None):
            obj = get_object_or_404(self.get_queryset(), pk=pk)
            require_entity(request.user, perms.MANAGE_REFERENCE, obj.entity_id)
            ser = serializer(obj, data=request.data, partial=True)
            ser.is_valid(raise_exception=True)
            self._check_refs(obj.entity_id, ser.validated_data)
            if model_cls is m.ShiftType and is_used(obj):
                locked = [k for k in ("starts_at", "ends_at", "break_minutes", "kind")
                          if k in ser.validated_data and ser.validated_data[k] != getattr(obj, k)]
                if locked:
                    raise ValidationError({k: ["Used shift type: create a new one."] for k in locked})
            for k, v in ser.validated_data.items():
                setattr(obj, k, v)
            obj.updated_by = request.user
            obj.full_clean()
            obj.save()
            if model_cls is m.RotationCycle and "days" in request.data:
                if is_used(obj):
                    raise ValidationError({"days": ["Used cycle: create a new one."]})
                _save_days(obj, request.data.get("days") or [])
            return Response(serializer(obj).data)

        def destroy(self, request, pk=None):
            obj = get_object_or_404(self.get_queryset(), pk=pk)
            require_entity(request.user, perms.MANAGE_REFERENCE, obj.entity_id)
            if getattr(obj, "is_system", False) or is_used(obj):
                raise ValidationError({"__all__": ["This value is used: archive it instead."]})
            obj.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        @action(detail=True, methods=["post"])
        def members(self, request, pk=None):
            """Teams only: `{employee_id, cycle_offset}` to add, `{remove: employee_id}` to remove."""
            team = get_object_or_404(self.get_queryset(), pk=pk)
            if model_cls is not m.Team:
                raise NotFound("members")
            require_unit(request.user, perms.PLAN, team.entity_id, team.unit_id)
            if rid := request.data.get("remove"):
                m.TeamMember.objects.filter(team=team, employee_id=rid).delete()
            else:
                e = get_object_or_404(Employee, pk=request.data.get("employee_id"), entity_id=team.entity_id)
                m.TeamMember.objects.update_or_create(team=team, employee=e, defaults={
                    "cycle_offset": int(request.data.get("cycle_offset") or 0)})
            return Response(s.TeamSerializer(team).data)

    ReferenceViewSet.__name__ = f"{model_cls.__name__}ViewSet"
    return ReferenceViewSet


def _save_days(cycle: m.RotationCycle, days: list) -> None:
    """`days`: shift type codes or ids in order, "" for a rest day (1 to 56 days)."""
    if not 1 <= len(days) <= 56:
        raise ValidationError({"days": ["A cycle has 1 to 56 days."]})
    types = {t.code: t for t in m.ShiftType.objects.filter(entity_id=cycle.entity_id)}
    types |= {str(t.pk): t for t in types.values()}
    rows = []
    for i, d in enumerate(days):
        if d and str(d) not in types:
            raise ValidationError({"days": [f"Unknown shift type: {d}"]})
        rows.append(m.CycleDay(cycle=cycle, index=i, shift_type=types.get(str(d)) if d else None))
    if not any(r.shift_type for r in rows):
        raise ValidationError({"days": ["A cycle needs at least one worked day."]})
    cycle.days.all().delete()
    m.CycleDay.objects.bulk_create(rows)


@api_view(["POST"])
def install_defaults(request):
    entity_id = _entity(request)
    require_entity(request.user, perms.ADMIN, entity_id)
    return Response(defaults.install(entity_id))


# ── Reports (F13) ───────────────────────────────────────────────────────────────────────────
@api_view(["GET"])
def report(request, name: str):
    entity_id = _entity(request)
    unit = int(request.query_params["unit"]) if request.query_params.get("unit") else None
    allowed = units_with(request.user, perms.REPORT, entity_id)
    if unit is None and not can_unit(request.user, perms.REPORT, entity_id, None):
        if not allowed:
            raise PermissionDenied(perms.REPORT)
        unit = allowed[0]
    if unit is not None and unit not in allowed:
        raise PermissionDenied(perms.REPORT)
    start, end = _range(request)
    builders = {"summary": reports.summary, "coverage": reports.coverage, "hours": reports.hours}
    if name not in builders:
        raise NotFound(name)
    return Response(builders[name](entity_id, start, end, unit))
