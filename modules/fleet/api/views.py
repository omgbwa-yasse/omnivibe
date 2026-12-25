"""Thin views: validate input, call a service or selector, serialize."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from omni.core.permissions import PermissionDenied, accessible_entities, ensure_perm, has_perm

from .. import permissions as perms
from .. import selectors
from .. import settings as conf
from ..models import Delivery, DocumentType, Driver, Incident, Service, VehicleType, Zone
from ..services import deliveries as dlv
from ..services import rounds as rnd
from ..services import usage
from ..services import vehicles as veh
from . import serializers as s


def _entity(request) -> int:
    raw = request.query_params.get("entity")
    if not raw or not accessible_entities(request.user).filter(pk=raw).exists():
        raise ValidationError({"entity": ["Choose an entity you have access to."]})
    return int(raw)


def _text(request, key: str) -> str:
    return str(request.data.get(key, "") or "")


def _int(value) -> int | None:
    try:
        return int(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _list(value) -> list:
    if value in (None, ""):
        return []
    if isinstance(value, str):
        return [v for v in value.split(",") if v]
    return list(value)


def _date(value, field: str) -> dt.date | None:
    if not value:
        return None
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError:
        raise ValidationError({field: ["Use YYYY-MM-DD."]}) from None


def _datetime(value, field: str) -> dt.datetime | None:
    if not value:
        return None
    try:
        v = dt.datetime.fromisoformat(str(value))
    except ValueError:
        raise ValidationError({field: ["Use an ISO date and time."]}) from None
    return v if timezone.is_aware(v) else timezone.make_aware(v)


def _paged(rows: list) -> Response:
    return Response({"data": rows[:500], "total": len(rows)})


def _refs(model, entity_id: int) -> list[dict]:
    out = []
    for r in model.objects.filter(entity_id=entity_id):
        row = {"id": r.id, "code": r.code, "label": r.label(), "labels": r.labels, "is_active": r.is_active}
        if model is VehicleType:
            row.update(licence_category=r.licence_category, capacity_kg=r.capacity_kg, capacity_m3=r.capacity_m3)
        if model is DocumentType:
            row["mandatory"] = r.mandatory
        if model is Zone:
            row.update(fee=r.fee, fee_per_kg=r.fee_per_kg)
        out.append(row)
    return out


class ReferenceView(APIView):
    """GET /fleet/references?entity= — lists, drivers, rights and the delivery settings the screens need."""

    def get(self, request):
        e = _entity(request)
        rights = {k: has_perm(request.user, p, entity_id=e) for k, p in
                  (("view", perms.VIEW), ("drive", perms.DRIVE), ("dispatch", perms.DISPATCH),
                   ("manage", perms.MANAGE), ("report", perms.REPORT), ("admin", perms.ADMIN))}
        staff = any(v for k, v in rights.items() if k != "drive")
        return Response({
            "vehicle_types": _refs(VehicleType, e), "document_types": _refs(DocumentType, e), "zones": _refs(Zone, e),
            "drivers": [s.driver_row(d) for d in Driver.objects.filter(entity_id=e).select_related("user")]
            if staff else [],
            "rights": rights, "require_signature": conf.require_signature(e), "max_attempts": conf.max_attempts(e),
            "tracking": conf.tracking_enabled(e),
        })


REFERENCE_EXTRA = ("licence_category", "capacity_kg", "capacity_m3", "mandatory", "fee", "fee_per_kg")


class ReferenceSaveView(APIView):
    def post(self, request, kind: str):
        d = request.data
        r = veh.save_reference(actor=request.user, kind=kind, entity_id=_int(d.get("entity_id")) or 0,
                               code=_text(request, "code"), labels=d.get("labels") or {},
                               is_active=d.get("is_active", True),
                               **{k: d.get(k) for k in REFERENCE_EXTRA if k in d})
        return Response({"id": r.id}, status=status.HTTP_201_CREATED)


VEHICLE_FIELDS = veh.VEHICLE_FIELDS


class VehicleListView(APIView):
    """GET/POST /fleet/vehicles — F02."""

    def get(self, request):
        e = _entity(request)
        qs = selectors.visible_vehicles(request.user).filter(entity_id=e)
        st = request.query_params.get("status")
        qs = qs.filter(status=st) if st else qs.exclude(status="retired")
        return _paged([s.vehicle_row(v) for v in qs])

    def post(self, request):
        d = request.data
        v = veh.create_vehicle(actor=request.user, entity_id=_int(d.get("entity_id")) or 0,
                               plate=_text(request, "plate"),
                               type_id=d.get("type_id"), odometer=d.get("odometer"),
                               **{k: d[k] for k in VEHICLE_FIELDS if k in d and k not in ("plate", "type_id")})
        return Response(s.vehicle_detail(v, request.user), status=status.HTTP_201_CREATED)


class VehicleView(APIView):
    def _get(self, request, pk):
        v = selectors.visible_vehicles(request.user).filter(pk=pk).first()
        if v is None:  # the driver of the day reaches the vehicle of their round
            from ..models import Vehicle
            v = get_object_or_404(Vehicle.objects.select_related("type"), pk=pk)
            if not selectors.round_today(request.user, v):
                raise PermissionDenied(perms.VIEW)
        return v

    def get(self, request, pk):
        return Response(s.vehicle_detail(self._get(request, pk), request.user))

    def patch(self, request, pk):
        v = veh.update_vehicle(actor=request.user, vehicle=self._get(request, pk),
                               **{k: request.data[k] for k in VEHICLE_FIELDS if k in request.data})
        return Response(s.vehicle_detail(v, request.user))

    def post(self, request, pk, step: str):
        v, a, d = self._get(request, pk), request.user, request.data
        if step in ("available", "unavailable"):
            veh.set_availability(actor=a, vehicle=v, available=step == "available", reason=_text(request, "reason"))
        elif step == "retire":
            veh.retire_vehicle(actor=a, vehicle=v, reason=_text(request, "reason"))
        elif step == "document":
            veh.add_document(actor=a, vehicle=v, type_id=d.get("type_id"), reference=_text(request, "reference"),
                             issuer=_text(request, "issuer"), issued_on=_date(d.get("issued_on"), "issued_on"),
                             expires_on=_date(d.get("expires_on"), "expires_on"), cost=d.get("cost"))
        elif step == "service":
            veh.save_service(actor=a, vehicle=v, label=_text(request, "label"), interval_km=d.get("interval_km"),
                             interval_months=d.get("interval_months"),
                             last_done_on=_date(d.get("last_done_on"), "last_done_on"),
                             last_done_km=d.get("last_done_km"), service_id=d.get("service_id") or None)
        elif step == "service-done":
            svc = get_object_or_404(Service, pk=d.get("service_id"), vehicle=v)
            veh.service_done(actor=a, service=svc, on=_date(d.get("on"), "on"), km=d.get("km"), cost=d.get("cost"))
        elif step == "reading":
            usage.add_reading(actor=a, vehicle=v, km=d.get("km"))
        elif step == "fuel":
            usage.add_fuel(actor=a, vehicle=v, litres=d.get("litres"), amount=d.get("amount"),
                           odometer=d.get("odometer"), on=_date(d.get("on"), "on"),
                           full_tank=d.get("full_tank", True), station=_text(request, "station"))
        elif step == "expense":
            usage.add_expense(actor=a, vehicle=v, kind=_text(request, "kind"), amount=d.get("amount"),
                              on=_date(d.get("on"), "on"), label=_text(request, "label"))
        elif step == "incident":
            usage.report_incident(actor=a, vehicle=v, kind=_text(request, "kind"),
                                  description=_text(request, "description"), at=_datetime(d.get("at"), "at"),
                                  severity=_text(request, "severity") or "minor",
                                  liability=_text(request, "liability") or "unknown", cost=d.get("cost"),
                                  make_unavailable=d.get("make_unavailable", False))
        else:
            return Response(status=status.HTTP_404_NOT_FOUND)
        v.refresh_from_db()
        return Response(s.vehicle_detail(v, a))


class IncidentCloseView(APIView):
    def post(self, request, pk):
        i = get_object_or_404(Incident, pk=pk, vehicle__in=selectors.visible_vehicles(request.user))
        usage.close_incident(actor=request.user, incident=i, note=_text(request, "note"), cost=request.data.get("cost"))
        return Response({"id": str(i.pk), "status": "closed"})


class DriverView(APIView):
    """GET/POST /fleet/drivers — F03 (POST creates or updates the driver of a user)."""

    def get(self, request):
        e = _entity(request)
        return _paged([s.driver_row(d) for d in selectors.visible_drivers(request.user).filter(entity_id=e)])

    def post(self, request):
        d = request.data
        drv = veh.save_driver(actor=request.user, entity_id=_int(d.get("entity_id")) or 0,
                              user_id=_int(d.get("user_id")),
                              licence_number=_text(request, "licence_number"),
                              licence_categories=d.get("licence_categories"),
                              licence_expires_on=_date(d.get("licence_expires_on"), "licence_expires_on"),
                              phone=_text(request, "phone"), is_active=d.get("is_active", True))
        return Response({**s.driver_row(drv)}, status=status.HTTP_201_CREATED)


DELIVERY_FIELDS = ("recipient_name", "recipient_phone", "address", "zone_id", "window", "packages", "weight_kg",
                   "volume_m3", "origin", "instructions")


class DeliveryListView(APIView):
    """GET/POST /fleet/deliveries — F09."""

    def get(self, request):
        e = _entity(request)
        q = request.query_params
        qs = selectors.visible_deliveries(request.user).filter(entity_id=e)
        state = q.get("state", "open")
        if state == "open":
            qs = qs.filter(status__in=("pending", "planned", "out", "failed"))
        elif state in Delivery.Status.values:
            qs = qs.filter(status=state)
        if day := _date(q.get("date"), "date"):
            qs = qs.filter(planned_on=day)
        if zone := q.get("zone"):
            qs = qs.filter(zone__code=zone)
        return _paged([s.delivery_row(d, request.user) for d in qs])

    def post(self, request):
        d = request.data
        x = dlv.create_delivery(actor=request.user, entity_id=_int(d.get("entity_id")) or 0,
                                planned_on=_date(d.get("planned_on"), "planned_on"),
                                contact_id=d.get("contact_id") or None,
                                **{k: d[k] for k in DELIVERY_FIELDS if k in d})
        return Response(s.delivery_detail(x, request.user), status=status.HTTP_201_CREATED)


class DeliveryView(APIView):
    def _get(self, request, pk):
        return get_object_or_404(selectors.visible_deliveries(request.user), pk=pk)

    def get(self, request, pk):
        return Response(s.delivery_detail(self._get(request, pk), request.user))

    def patch(self, request, pk):
        d = request.data
        fields = {k: d[k] for k in DELIVERY_FIELDS if k in d}
        if "planned_on" in d:
            fields["planned_on"] = _date(d.get("planned_on"), "planned_on")
        x = dlv.update_delivery(actor=request.user, delivery=self._get(request, pk), **fields)
        return Response(s.delivery_detail(x, request.user))

    def post(self, request, pk, step: str):
        x, a = self._get(request, pk), request.user
        if step == "cancel":
            dlv.cancel_delivery(actor=a, delivery=x, reason=_text(request, "reason"))
        elif step == "reschedule":
            dlv.reschedule(actor=a, delivery=x, planned_on=_date(request.data.get("planned_on"), "planned_on"))
        elif step == "deliver":
            dlv.deliver(actor=a, delivery=x, received_by=_text(request, "received_by"),
                        signature=_text(request, "signature"), note_text=_text(request, "note"))
        elif step == "fail":
            dlv.fail(actor=a, delivery=x, reason=_text(request, "reason"), note_text=_text(request, "note"))
        elif step == "notes":
            dlv.add_note(actor=a, delivery=x, text=_text(request, "text"))
        else:
            return Response(status=status.HTTP_404_NOT_FOUND)
        x.refresh_from_db()
        return Response(s.delivery_detail(x, a))


class RoundListView(APIView):
    """GET/POST /fleet/rounds — F10."""

    def get(self, request):
        e = _entity(request)
        q = request.query_params
        qs = selectors.visible_rounds(request.user).filter(entity_id=e)
        if day := _date(q.get("date"), "date"):
            qs = qs.filter(date=day)
        elif q.get("state", "open") == "open":
            qs = qs.filter(status__in=("planned", "in_progress"))
        return _paged([s.round_row(r) for r in qs])

    def post(self, request):
        d = request.data
        r = rnd.create_round(actor=request.user, entity_id=_int(d.get("entity_id")) or 0,
                             date=_date(d.get("date"), "date"), vehicle_id=d.get("vehicle_id") or None,
                             driver_id=d.get("driver_id") or None, notes=_text(request, "notes"),
                             delivery_ids=_list(d.get("delivery_ids")))
        return Response(s.round_detail(r, request.user), status=status.HTTP_201_CREATED)


class RoundView(APIView):
    def _get(self, request, pk):
        return get_object_or_404(selectors.visible_rounds(request.user), pk=pk)

    def get(self, request, pk):
        return Response(s.round_detail(self._get(request, pk), request.user))

    def post(self, request, pk, step: str):
        r, a, d = self._get(request, pk), request.user, request.data
        if step == "add":
            rnd.add_deliveries(actor=a, round_=r, delivery_ids=_list(d.get("delivery_ids")))
        elif step == "remove":
            delivery = get_object_or_404(Delivery, pk=d.get("delivery_id"), entity_id=r.entity_id)
            rnd.remove_delivery(actor=a, round_=r, delivery=delivery)
        elif step == "reorder":
            rnd.reorder(actor=a, round_=r, delivery_ids=_list(d.get("delivery_ids")))
        elif step == "start":
            rnd.start_round(actor=a, round_=r, start_km=d.get("start_km"))
        elif step == "complete":
            rnd.complete_round(actor=a, round_=r, end_km=d.get("end_km"), notes=_text(request, "notes"))
        elif step == "cancel":
            rnd.cancel_round(actor=a, round_=r, reason=_text(request, "reason"))
        else:
            return Response(status=status.HTTP_404_NOT_FOUND)
        r.refresh_from_db()
        return Response(s.round_detail(r, a))


class MyRoundsView(APIView):
    """GET /fleet/my?entity=&date= — F11: the driver's rounds of the day, with their stops."""

    def get(self, request):
        e = _entity(request)
        day = _date(request.query_params.get("date"), "date") or timezone.localdate()
        qs = selectors.visible_rounds(request.user).filter(entity_id=e, date=day, driver__user_id=request.user.pk)
        return Response([s.round_detail(r, request.user) for r in qs.exclude(status="cancelled")])


class ReportView(APIView):
    """GET /fleet/reports/<code>?entity=&start=&end= — R01–R04."""

    def get(self, request, code: str):
        e = _entity(request)
        if not (has_perm(request.user, perms.REPORT, entity_id=e) or selectors.is_manager(request.user, e)):
            raise PermissionDenied(perms.REPORT)
        today = timezone.localdate()
        start = _date(request.query_params.get("start"), "start") or today.replace(day=1)
        end = _date(request.query_params.get("end"), "end") or today
        reports = {"costs": lambda: selectors.report_costs(e, start, end),
                   "deliveries": lambda: selectors.report_deliveries(e, start, end),
                   "compliance": lambda: selectors.report_compliance(e, today),
                   "rounds": lambda: selectors.report_rounds(e, start, end)}
        if code not in reports:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(reports[code]())


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def track(request, code: str):
    """F12 — public tracking (no session): RG14, no personal data."""
    data = dlv.track(code)
    if data is None:
        return Response({"message": "not found"}, status=status.HTTP_404_NOT_FOUND)
    return Response(data)


# ── Add-ons: fleet_gps, fleet_billing ─────────────────────────────────────────────────────


class PositionsView(APIView):
    def get(self, request):
        from ..services import addons
        return Response({"data": addons.last_positions(request.user, _entity(request))})


class VehiclePositionsView(APIView):
    def get(self, request, pk):
        from ..services import addons
        v = VehicleView()._get(request, pk)
        day = _date(request.query_params.get("date"), "date") or dt.date.today()
        return Response({"data": addons.track_of(request.user, v, day)})

    def post(self, request, pk):
        from ..services import addons
        v = VehicleView()._get(request, pk)
        points = request.data.get("points") or [request.data]
        n = addons.report_positions(actor=request.user, vehicle=v, points=list(points),
                                    source=_text(request, "source") or "phone")
        return Response({"recorded": n}, status=status.HTTP_201_CREATED)


class BillingView(APIView):
    def get(self, request):
        from ..services import addons
        e = _entity(request)
        ensure_perm(request.user, perms.DISPATCH, entity_id=e)
        rows = [{"id": str(d.pk), "number": d.number, "contact_id": d.contact_id, "customer": d.contact.name,
                 "delivered_at": d.delivered_at, "fee": addons.fee_of(d)}
                for d in addons._billable(Delivery.objects.filter(entity_id=e)).select_related("zone", "contact")]
        return Response({"mode": addons.mode(e), "data": [r for r in rows if r["fee"] > 0]})

    def post(self, request):
        from ..services import addons
        numbers = addons.bill_deliveries(actor=request.user, entity_id=_int(request.data.get("entity_id")) or 0,
                                         contact_id=request.data.get("contact_id") or None)
        return Response({"invoices": numbers})
