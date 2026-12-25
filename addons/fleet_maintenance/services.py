"""Add-on fleet_maintenance: RG01 a due service gets one open work order (no duplicate); RG02 validation marks the
service done in the fleet (km, next due, cost as repair expense); RG03 cancellation frees the service."""

from __future__ import annotations

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from modules.fleet.models import Service
from modules.fleet.selectors import service_due
from modules.fleet.services import usage, vehicles
from modules.maintenance.models import WorkOrder
from modules.maintenance.services import work
from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.permissions import PermissionDenied
from omni.core.settings import get_setting

from .models import Job

NAME = "fleet_maintenance"


@transaction.atomic
def order_for(service: Service, actor=None) -> Job:
    open_job = Job.objects.filter(service=service, state="open").select_related("work_order").first()
    if open_job:
        return open_job
    v = service.vehicle
    due = " · ".join(
        x
        for x in (
            service.next_due_on and f"le {service.next_due_on:%d/%m/%Y}",
            service.next_due_km and f"à {service.next_due_km} km",
        )
        if x
    )
    wo = work.create_work_order(
        actor=actor,
        entity_id=service.entity_id,
        kind="preventive",
        title=f"{v.plate} · {service.label}"[:200],
        description=f"Entretien périodique du véhicule {v.plate} ({v.make} {v.model}).\nÉchéance : {due or '—'}."
        f"\nCompteur actuel : {v.odometer} km.",
        priority=str(get_setting(NAME, "priority", entity=service.entity_id) or "normal"),
        due_on=service.next_due_on,
        unit_id=v.unit_id,
        system=actor is None,
    )
    job = Job.objects.create(service=service, work_order=wo, entity_id=service.entity_id)
    audit.log(
        actor=actor,
        action="fleet_maintenance.ordered",
        obj=service,
        entity_id=service.entity_id,
        data={"work_order": wo.number, "plate": v.plate},
    )
    return job


def on_due(event: str, payload: dict) -> None:
    eid = payload.get("entity_id")
    if not eid or not is_enabled(NAME, eid) or get_setting(NAME, "auto_create", entity=eid) in (False, "false", "0"):
        return
    service = Service.objects.filter(pk=payload.get("id")).select_related("vehicle").first()
    if service is not None:
        order_for(service)


def _cost(wo: WorkOrder):
    labor = sum((le.cost for le in wo.labor.all()), 0)
    parts = sum((pu.cost for pu in wo.part_usages.all()), 0)
    return labor + parts


def on_validated(event: str, payload: dict) -> None:
    job = (
        Job.objects.filter(work_order_id=payload.get("work_order_id"), state="open")
        .select_related("service__vehicle", "work_order")
        .first()
    )
    if job is None:
        return
    actor = get_user_model().objects.filter(pk__in=usage.managers(job.entity_id)).order_by("pk").first()
    if actor is None:
        job.error = "Aucun gestionnaire de flotte pour enregistrer l'entretien"
    else:
        try:
            on = job.work_order.finished_at.date() if job.work_order.finished_at else None
            vehicles.service_done(actor=actor, service=job.service, on=on, cost=_cost(job.work_order) or None)
            job.error = ""
        except (ValidationError, PermissionDenied) as e:
            job.error = str(e)[:255]
    job.state = "done"
    job.save(update_fields=["state", "error"])


def on_cancelled(event: str, payload: dict) -> None:
    Job.objects.filter(work_order_id=payload.get("work_order_id"), state="open").update(state="cancelled")


def rows(entity_id: int) -> dict:
    jobs = [
        {
            "id": j.pk,
            "plate": j.service.vehicle.plate,
            "vehicle_id": str(j.service.vehicle_id),
            "label": j.service.label,
            "work_order": j.work_order.number,
            "work_order_id": str(j.work_order_id),
            "wo_status": j.work_order.get_status_display(),
            "state": j.state,
            "error": j.error,
        }
        for j in Job.objects.filter(entity_id=entity_id).select_related("service__vehicle", "work_order")[:200]
    ]
    today = timezone.localdate()
    busy = set(Job.objects.filter(entity_id=entity_id, state="open").values_list("service_id", flat=True))
    due = [
        {
            "id": str(s.pk),
            "plate": s.vehicle.plate,
            "label": s.label,
            "next_due_on": s.next_due_on and s.next_due_on.isoformat(),
            "next_due_km": s.next_due_km,
            "odometer": s.vehicle.odometer,
        }
        for s in Service.objects.filter(entity_id=entity_id, is_active=True).select_related("vehicle")
        if s.pk not in busy and service_due(s, today)
    ]
    return {"jobs": jobs, "due": due}
