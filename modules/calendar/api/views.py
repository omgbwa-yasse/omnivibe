"""Thin views: validate input, call a service or selector, serialize. No business rules here."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponse
from django.utils import timezone
from django.utils.translation import gettext as _
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from omni.core.audit import history
from omni.core.permissions import accessible_entities, ensure_perm, entity_members, permissions_in
from omni.core.serializers import HistorySerializer

from .. import permissions as perms
from .. import selectors
from ..ics import render as render_ics
from ..models import Calendar, EventCategory
from ..services import calendar as svc
from ..settings import setting, timezone_name, tz
from .serializers import (
    AnswerSerializer,
    CalendarCreateSerializer,
    CalendarSerializer,
    CalendarUpdateSerializer,
    CancelSerializer,
    CategorySerializer,
    ConflictCheckSerializer,
    EventDetailSerializer,
    EventSerializer,
    EventWriteSerializer,
    RemindersSerializer,
)

RANGE = [OpenApiParameter(p, str, description=d) for p, d in [
    ("entity", "Entity id"), ("start", "ISO date or datetime (entity zone)"), ("end", "ISO date or datetime"),
    ("calendars", "Comma-separated calendar ids"), ("category", "Category id"), ("invited", "true"),
    ("cancelled", "true = include cancelled"), ("q", "Search in title and location"),
]]


def _entity_id(request, raw) -> int:
    if not accessible_entities(request.user).filter(pk=raw or 0).exists():
        raise Http404
    return int(raw)


def _bound(raw: str | None, entity_id: int, default: dt.datetime) -> dt.datetime:
    if not raw:
        return default
    try:
        value = dt.datetime.fromisoformat(raw)
    except ValueError:
        raise ValidationError({"start": [_("Enter a valid date.")]}) from None
    return value if value.tzinfo else value.replace(tzinfo=tz(entity_id))


def _input(serializer_class, request, entity_id: int | None = None, partial: bool = False):
    s = serializer_class(data=request.data, partial=partial, context={"entity_id": entity_id, "request": request})
    s.is_valid(raise_exception=True)
    return s.validated_data


class CalendarViewSet(viewsets.ViewSet):
    """F01 — calendars visible to the user; unit and entity calendars are managed here (A14, A15)."""

    @extend_schema(parameters=[OpenApiParameter("entity", int), OpenApiParameter("all", str)])
    def list(self, request):
        entity_id = _entity_id(request, request.query_params.get("entity"))
        svc.ensure_personal_calendar(user=request.user, entity_id=entity_id)       # RG01
        qs = selectors.visible_calendars(request.user, entity_id,
                                         include_inactive=request.query_params.get("all") in {"1", "true"})
        return Response(CalendarSerializer(qs, many=True, context={"request": request}).data)

    @extend_schema(request=CalendarCreateSerializer, responses={201: CalendarSerializer})
    def create(self, request):
        data = _input(CalendarCreateSerializer, request)
        entity_id = _entity_id(request, data.pop("entity_id"))
        cal = svc.create_calendar(actor=request.user, entity_id=entity_id, **data)
        return Response(CalendarSerializer(cal, context={"request": request}).data, status=201)

    def _get(self, request, pk) -> Calendar:
        cal = Calendar.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
        if cal is None:
            raise Http404
        return cal

    @extend_schema(request=CalendarUpdateSerializer, responses=CalendarSerializer)
    def partial_update(self, request, pk=None):
        cal = svc.update_calendar(actor=request.user, calendar=self._get(request, pk),
                                  **_input(CalendarUpdateSerializer, request, partial=True))
        return Response(CalendarSerializer(cal, context={"request": request}).data)

    @extend_schema(request=None, responses=CalendarSerializer)
    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        cal = svc.set_calendar_active(actor=request.user, calendar=self._get(request, pk), active=False)
        return Response(CalendarSerializer(cal, context={"request": request}).data)

    @extend_schema(request=None, responses=CalendarSerializer)
    @action(detail=True, methods=["post"])
    def reactivate(self, request, pk=None):
        cal = svc.set_calendar_active(actor=request.user, calendar=self._get(request, pk), active=True)
        return Response(CalendarSerializer(cal, context={"request": request}).data)

    @extend_schema(parameters=[OpenApiParameter("entity", int)])
    @action(detail=False, methods=["get"])
    def context(self, request):
        """What the screens need: rights, categories, people to invite, display parameters, due reminders."""
        entity_id = _entity_id(request, request.query_params.get("entity"))
        user = request.user
        rights = permissions_in(user, entity_id, perms.ALL)
        cats = EventCategory.objects.filter(entity_id=entity_id, is_active=True)
        start, end = (setting("display.workday_start", entity_id), setting("display.workday_end", entity_id))
        reminders = selectors.due_reminders(user)
        return Response({
            "rights": rights,
            "categories": CategorySerializer(cats, many=True).data,
            "members": [{"id": u.pk, "name": u.get_full_name() or u.get_username()}
                        for u in entity_members(entity_id)],
            "settings": {"default_duration": setting("event.default_duration", entity_id, user),
                         "reminders": [int(m) for m in setting("reminders.default", entity_id, user)],
                         "week_start": setting("display.week_start", entity_id, user),
                         "default_view": setting("display.default_view", entity_id, user),
                         "default_visibility": setting("event.default_visibility", entity_id, user),
                         "workday_start": start, "workday_end": end, "timezone": timezone_name(entity_id),
                         "conflicts": setting("conflicts.policy", entity_id),
                         "ics": bool(setting("export.ics_enabled", entity_id))},
            "due_reminders": [{"id": r.id, "event_id": str(r.event_id), "title": r.event.title
                               if selectors.can_see_detail(user, r.event) else _("Busy"),
                               "start": r.event.start.astimezone(tz(entity_id)).isoformat(),
                               "minutes_before": r.minutes_before} for r in reminders
                              if r.event.entity_id == entity_id],
        })


class EventViewSet(viewsets.ViewSet):
    """F02–F11. One POST action per transition of docs/05-etats.md; no delete (RG08)."""

    def _get(self, request, pk):
        for entity_id in accessible_entities(request.user).values_list("pk", flat=True):
            ev = selectors.visible_events(request.user, entity_id).filter(pk=pk).first()
            if ev:
                return ev
        raise Http404

    def _detail(self, request, ev, code=200):
        ev = self._get(request, ev.pk)
        return Response(EventDetailSerializer(ev, context={"request": request}).data, status=code)

    @extend_schema(parameters=RANGE, responses=EventSerializer(many=True))
    def list(self, request):
        """F07 — events overlapping [start, end) in the visible calendars."""
        p = request.query_params
        entity_id = _entity_id(request, p.get("entity"))
        now = timezone.now()
        start = _bound(p.get("start"), entity_id, now - dt.timedelta(days=7))
        end = _bound(p.get("end"), entity_id, start + dt.timedelta(days=42))
        if end <= start or end - start > dt.timedelta(days=400):
            raise ValidationError({"end": [_("Choose a period of at most 400 days.")]})
        qs = selectors.filter_events(selectors.in_range(selectors.visible_events(request.user, entity_id), start, end),
                                     p, request.user).order_by("start", "end")
        return Response(EventSerializer(qs[:2000], many=True, context={"request": request}).data)

    @extend_schema(responses=EventDetailSerializer)
    def retrieve(self, request, pk=None):
        return self._detail(request, self._get(request, pk))

    @extend_schema(request=EventWriteSerializer, responses={201: EventDetailSerializer})
    def create(self, request):
        entity_id = _entity_id(request, request.data.get("entity_id"))
        data = _input(EventWriteSerializer, request, entity_id)
        data.pop("entity_id", None)
        for f in ("title", "start", "end"):
            data.setdefault(f, None if f != "title" else "")
        ev = svc.create_event(actor=request.user, entity_id=entity_id, **data)
        return self._detail(request, ev, 201)

    @extend_schema(request=EventWriteSerializer, responses=EventDetailSerializer)
    def partial_update(self, request, pk=None):
        ev = self._get(request, pk)
        data = _input(EventWriteSerializer, request, ev.entity_id, partial=True)
        for f in ("entity_id", "tentative", "reminders"):
            data.pop(f, None)
        participants = data.pop("participants", None)
        externals = data.pop("externals", None)
        ev = svc.update_event(actor=request.user, event=ev, changes=data, participants=participants,
                              externals=externals)
        return self._detail(request, ev)

    @extend_schema(request=None, responses=EventDetailSerializer)
    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        return self._detail(request, svc.confirm_event(actor=request.user, event=self._get(request, pk)))

    @extend_schema(request=CancelSerializer, responses=EventDetailSerializer)
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        data = _input(CancelSerializer, request)
        return self._detail(request, svc.cancel_event(actor=request.user, event=self._get(request, pk),
                                                      reason=data["reason"]))

    @extend_schema(request=AnswerSerializer, responses=EventDetailSerializer)
    @action(detail=True, methods=["post"])
    def answer(self, request, pk=None):
        data = _input(AnswerSerializer, request)
        ev = self._get(request, pk)
        svc.answer_invitation(actor=request.user, event=ev, **data)
        return self._detail(request, ev)

    @extend_schema(request=RemindersSerializer, responses=EventDetailSerializer)
    @action(detail=True, methods=["post"])
    def reminders(self, request, pk=None):
        ev = self._get(request, pk)
        svc.set_my_reminders(actor=request.user, event=ev, minutes=_input(RemindersSerializer, request)["minutes"])
        return self._detail(request, ev)

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        """F10 — journal of the event (hidden for a masked private event)."""
        ev = self._get(request, pk)
        if not selectors.can_see_detail(request.user, ev):
            return Response([])
        return Response(HistorySerializer(history(ev), many=True).data)

    @extend_schema(responses={(200, "text/calendar"): bytes})
    @action(detail=True, methods=["get"])
    def ics(self, request, pk=None):
        """F11 — one event as an .ics file."""
        ev = self._get(request, pk)
        return self._ics(request, [ev], ev.entity_id, f"{ev.pk}.ics")

    @extend_schema(parameters=RANGE, responses={(200, "text/calendar"): bytes})
    @action(detail=False, methods=["get"], url_path="export")
    def export(self, request):
        """F11.2 — a period as an .ics file."""
        p = request.query_params
        entity_id = _entity_id(request, p.get("entity"))
        start = _bound(p.get("start"), entity_id, timezone.now())
        end = _bound(p.get("end"), entity_id, start + dt.timedelta(days=31))
        qs = selectors.filter_events(selectors.in_range(selectors.visible_events(request.user, entity_id), start, end),
                                     p, request.user)
        return self._ics(request, qs, entity_id, "omni-agenda.ics")

    def _ics(self, request, events, entity_id: int, filename: str) -> HttpResponse:
        if not setting("export.ics_enabled", entity_id):                            # P12
            raise ValidationError({"__all__": [_("The iCalendar export is disabled for this entity.")]})
        body = render_ics(events, can_see=lambda e: selectors.can_see_detail(request.user, e),
                          tz_name=timezone_name(entity_id))
        response = HttpResponse(body, content_type="text/calendar; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response

    @extend_schema(request=ConflictCheckSerializer)
    @action(detail=False, methods=["post"])
    def conflicts(self, request):
        """F03 — overlaps for the organizer and the participants, before saving."""
        entity_id = _entity_id(request, request.data.get("entity_id"))
        data = _input(ConflictCheckSerializer, request, entity_id)
        found = selectors.conflicts(entity_id=entity_id, start=data["start"], end=data["end"],
                                    user_ids={request.user.pk, *data["participants"]},
                                    exclude_event_id=data.get("exclude_event_id"))
        members = {u.pk: u.get_full_name() or u.get_username() for u in entity_members(entity_id)}
        zone = tz(entity_id)
        return Response({"policy": setting("conflicts.policy", entity_id), "conflicts": [
            {"user_id": c.user_id, "user": members.get(c.user_id, ""), "event_id": str(c.event.pk),
             "title": c.event.title if selectors.can_see_detail(request.user, c.event) else _("Busy"),
             "start": c.event.start.astimezone(zone).isoformat(), "end": c.event.end.astimezone(zone).isoformat()}
            for c in found]})


class ReminderViewSet(viewsets.ViewSet):
    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def acknowledge(self, request, pk=None):
        """F08.3 — personal acknowledgement of a due reminder."""
        rem = svc.acknowledge_reminder(actor=request.user, reminder_id=int(pk))
        return Response({"id": rem.id, "acknowledged_at": rem.acknowledged_at})


class ReportViewSet(viewsets.ViewSet):
    @extend_schema(parameters=RANGE)
    def list(self, request):
        """R01 and R02 over a period (calendar.report)."""
        p = request.query_params
        entity_id = _entity_id(request, p.get("entity"))
        ensure_perm(request.user, perms.REPORT, entity_id=entity_id)
        today = timezone.localdate()
        start = _bound(p.get("start"), entity_id, dt.datetime.combine(today.replace(day=1), dt.time(),
                                                                       tzinfo=tz(entity_id)))
        end = _bound(p.get("end"), entity_id, start + dt.timedelta(days=31))
        return Response({"activity": selectors.report_activity(entity_id, start, end),
                         "answers": selectors.report_answers(entity_id, start, end)})

