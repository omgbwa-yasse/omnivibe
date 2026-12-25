"""Offline driver app: snapshot of the driver's rounds (today and tomorrow) and the operations the phone
records without network. Every operation goes through the services of module Fleet, as the driver.

The time of a delivery or of a start is the time on the phone (checked by the offline brick: never in the
future, never older than its limit), so that the proof says when it really happened.
"""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.utils import timezone

from addons.offline.services import OfflineApp
from addons.offline.services import register as register_app
from modules.fleet import selectors
from modules.fleet.api.serializers import round_detail
from modules.fleet.models import Delivery, Round, Vehicle
from modules.fleet.services import addons as gps
from modules.fleet.services import deliveries as dlv
from modules.fleet.services import rounds as rnd
from omni.core.models import Entity

REASONS = [("absent", "Destinataire absent"), ("address", "Adresse introuvable"), ("refused", "Refusé"),
           ("damaged", "Colis abîmé"), ("other", "Autre")]


def snapshot(user, entity_id: int) -> dict:
    today = timezone.localdate()
    qs = (selectors.visible_rounds(user)
          .filter(entity_id=entity_id, date__in=[today, today + dt.timedelta(days=1)], driver__user_id=user.pk)
          .exclude(status="cancelled").order_by("date", "number"))
    from modules.fleet import settings as conf
    return {"entity_name": Entity.objects.get(pk=entity_id).name, "today": today.isoformat(),
            "require_signature": bool(conf.require_signature(entity_id)),
            "reasons": [{"id": k, "label": v} for k, v in REASONS],
            "rounds": [round_detail(r, user) for r in qs]}


def _round(user, entity_id: int, rid) -> Round:
    r = selectors.visible_rounds(user).filter(entity_id=entity_id, pk=rid).first()
    if r is None:
        raise ValidationError({"round": "Tournée inconnue."})
    return r


def _delivery(user, entity_id: int, did) -> Delivery:
    d = selectors.visible_deliveries(user).filter(entity_id=entity_id, pk=did).first()
    if d is None:
        raise ValidationError({"delivery": "Livraison inconnue."})
    return d


def _when(obj, field: str, at) -> None:
    """Keep the time of the phone rather than the time of the sync."""
    if at and getattr(obj, field, None) and at < getattr(obj, field):
        type(obj).objects.filter(pk=obj.pk).update(**{field: at})


def op_start(user, entity_id, data, at) -> dict:
    r = rnd.start_round(actor=user, round_=_round(user, entity_id, data.get("round")), start_km=data.get("start_km"))
    _when(r, "started_at", at)
    return {"round": str(r.pk), "status": r.status}


def op_deliver(user, entity_id, data, at) -> dict:
    d = dlv.deliver(actor=user, delivery=_delivery(user, entity_id, data.get("delivery")),
                    received_by=str(data.get("received_by") or ""), signature=str(data.get("signature") or ""),
                    note_text=str(data.get("note") or ""))
    _when(d, "delivered_at", at)
    return {"delivery": str(d.pk), "number": d.number, "status": d.status}


def op_fail(user, entity_id, data, at) -> dict:
    d = dlv.fail(actor=user, delivery=_delivery(user, entity_id, data.get("delivery")),
                 reason=str(data.get("reason") or ""), note_text=str(data.get("note") or ""))
    return {"delivery": str(d.pk), "number": d.number, "status": d.status}


def op_complete(user, entity_id, data, at) -> dict:
    r = rnd.complete_round(actor=user, round_=_round(user, entity_id, data.get("round")),
                           end_km=data.get("end_km"), notes=str(data.get("notes") or ""))
    _when(r, "completed_at", at)
    return {"round": str(r.pk), "status": r.status}


def op_positions(user, entity_id, data, at) -> dict:
    v = selectors.visible_vehicles(user).filter(entity_id=entity_id, pk=data.get("vehicle")).first() \
        or Vehicle.objects.filter(entity_id=entity_id, pk=data.get("vehicle"),
                                  rounds__driver__user_id=user.pk).first()
    if v is None:
        raise ValidationError({"vehicle": "Véhicule inconnu."})
    return {"recorded": gps.report_positions(actor=user, vehicle=v, points=list(data.get("points") or []))}


def register() -> None:
    register_app(OfflineApp(name="fleet", perm="fleet.drive", snapshot=snapshot,
                            handlers={"start": op_start, "deliver": op_deliver, "fail": op_fail,
                                      "complete": op_complete, "positions": op_positions}))
