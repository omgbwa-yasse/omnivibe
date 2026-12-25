"""Services: acceptance criteria of docs/02, rules RG01–RG16, transitions of docs/05."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from modules.maintenance import defaults
from modules.maintenance.models import (
    Equipment,
    EquipmentType,
    FailureCause,
    FailureMode,
    MaintenanceRequest,
    Remedy,
    TaskList,
    TaskListStep,
    WorkOrder,
)
from modules.maintenance.services import assets, work
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting

S = WorkOrder.Status


def codes(plant):
    e = plant.ent
    return {"failure_mode_id": FailureMode.objects.get(entity=e, code="leak").id,
            "failure_cause_id": FailureCause.objects.get(entity=e, code="wear").id,
            "remedy_id": Remedy.objects.get(entity=e, code="replace").id}


def run(plant, wo, actor=None):
    actor = actor or plant.leader
    wo = work.plan_work_order(actor=plant.manager, work_order=wo, technician_id=plant.technician.pk,
                              planned_start=dt.datetime(2026, 12, 21, 8, tzinfo=dt.UTC))
    return work.start_work_order(actor=plant.technician, work_order=wo)


# ── Defaults (T11) ────────────────────────────────────────────────────────────────────────
def test_defaults_idempotent_and_never_overwrite(plant):
    t = EquipmentType.objects.get(entity=plant.ent, code="machine")
    t.labels = {"fr": "Machine de production"}
    t.save()
    counts = defaults.install(plant.ent)
    assert counts == {"types": 0, "failure_modes": 0, "failure_causes": 0, "remedies": 0}
    t.refresh_from_db()
    assert t.labels["fr"] == "Machine de production" and t.labels["en"] == "Machine"


# ── F02 equipment ─────────────────────────────────────────────────────────────────────────
def test_f02_code_from_type_prefix_and_default_criticality_and_meter(plant):
    assert plant.pump.code == "MACH-00001"
    assert plant.pump.criticality == "B"
    assert plant.pump.meters.get().unit == "h"


def test_f02_rg02_location_of_another_site_refused(plant):
    other_site = assets.create_site(actor=plant.manager, entity_id=plant.ent.id, code="depot", name="Dépôt",
                                    unit_id=plant.tech_unit.id)
    with pytest.raises(ValidationError) as e:
        assets.create_equipment(actor=plant.manager, entity_id=plant.ent.id, name="Compresseur",
                                type_id=plant.machine.id, site_id=other_site.id, location_id=plant.hall.id)
    assert "location_id" in e.value.message_dict


def test_f02_rg03_no_loop_in_tree(plant):
    child = assets.create_equipment(actor=plant.manager, entity_id=plant.ent.id, name="Moteur",
                                    type_id=plant.machine.id, site_id=plant.site.id, parent_id=plant.pump.id)
    with pytest.raises(ValidationError) as e:
        assets.update_equipment(actor=plant.manager, equipment=plant.pump, changes={"parent_id": child.id})
    assert "parent_id" in e.value.message_dict


def test_f02_specs_validated_by_type(plant):
    plant.machine.spec_fields = [{"code": "power_kw", "label": "Puissance", "type": "decimal", "required": True}]
    plant.machine.save()
    with pytest.raises(ValidationError):
        assets.create_equipment(actor=plant.manager, entity_id=plant.ent.id, name="X", type_id=plant.machine.id,
                                site_id=plant.site.id, specs={})
    eq = assets.create_equipment(actor=plant.manager, entity_id=plant.ent.id, name="X", type_id=plant.machine.id,
                                 site_id=plant.site.id, specs={"power_kw": "7.5"})
    assert eq.specs == {"power_kw": "7.5"}


def test_f02_needs_manage_assets(plant):
    with pytest.raises(PermissionDenied):
        assets.create_equipment(actor=plant.employee, entity_id=plant.ent.id, name="X", type_id=plant.machine.id,
                                site_id=plant.site.id)


# ── F03 status, scrap, move ──────────────────────────────────────────────────────────────
def test_f03_rg05_scrap_refused_with_open_order(plant):
    plant.wo()
    with pytest.raises(ValidationError):
        assets.scrap_equipment(actor=plant.manager, equipment=plant.pump, reason="Obsolète")


def test_f03_rg04_scrapped_equipment_accepts_nothing(plant):
    eq = assets.scrap_equipment(actor=plant.manager, equipment=plant.pump, reason="Obsolète")
    assert eq.status == Equipment.Status.SCRAPPED and eq.scrapped_on
    with pytest.raises(ValidationError):
        plant.wo()
    with pytest.raises(InvalidTransition):
        assets.record_meter_reading(actor=plant.manager, meter=eq.meters.get(), value=10)
    with pytest.raises(InvalidTransition):
        assets.scrap_equipment(actor=plant.manager, equipment=eq, reason="encore")


def test_f03_move_traced(plant):
    hall_b = assets.create_location(actor=plant.manager, site=plant.site, code="hall-b", name="Hall B")
    eq = assets.move_equipment(actor=plant.manager, equipment=plant.pump, location=hall_b, reason="Réorganisation")
    assert eq.location == hall_b
    assert eq.moves.get().from_location == plant.hall


def test_f03_out_of_service_needs_reason(plant):
    with pytest.raises(ValidationError):
        assets.set_equipment_status(actor=plant.manager, equipment=plant.pump, status="out_of_service")


# ── F04 meters ────────────────────────────────────────────────────────────────────────────
def test_f04_rg06_decreasing_reading_refused(plant):
    meter = plant.pump.meters.get()
    assets.record_meter_reading(actor=plant.manager, meter=meter, value=1200)
    with pytest.raises(ValidationError):
        assets.record_meter_reading(actor=plant.manager, meter=meter, value=1100)


def test_f04_p10_off_allows_decreasing(plant):
    set_setting("maintenance", "meter.strictly_increasing", False, actor=plant.manager, target_id=plant.ent.id)
    meter = plant.pump.meters.get()
    assets.record_meter_reading(actor=plant.manager, meter=meter, value=1200)
    assets.record_meter_reading(actor=plant.manager, meter=meter, value=1100)
    meter.refresh_from_db()
    assert meter.current_value == Decimal("1100")


# ── F06 / F07 requests ────────────────────────────────────────────────────────────────────
def test_f06_employee_reports_failure(plant):
    req = work.create_request(actor=plant.employee, entity_id=plant.ent.id, description="La pompe fuit",
                              equipment_id=plant.pump.id, urgency="stopped")
    assert req.number.startswith("DI-") and req.status == MaintenanceRequest.Status.NEW


def test_f06_p09_equipment_required(plant):
    set_setting("maintenance", "request.equipment_optional", False, actor=plant.manager, target_id=plant.ent.id)
    with pytest.raises(ValidationError) as e:
        work.create_request(actor=plant.employee, entity_id=plant.ent.id, description="Bruit")
    assert "equipment_id" in e.value.message_dict


def test_f07_rg07_rg08_accept_once(plant):
    req = work.create_request(actor=plant.employee, entity_id=plant.ent.id, description="La pompe fuit",
                              equipment_id=plant.pump.id, urgency="stopped")
    wo = work.accept_request(actor=plant.leader, request=req)
    req.refresh_from_db()
    assert (wo.priority, wo.stops_equipment, wo.kind) == ("urgent", True, "corrective")
    assert req.status == "converted" and req.work_order == wo
    with pytest.raises(InvalidTransition):
        work.reject_request(actor=plant.leader, request=req, reason="x")


def test_f07_reject_needs_reason_and_right(plant):
    req = work.create_request(actor=plant.employee, entity_id=plant.ent.id, description="Bruit")
    with pytest.raises(PermissionDenied):
        work.reject_request(actor=plant.employee, request=req, reason="non")
    with pytest.raises(ValidationError):
        work.reject_request(actor=plant.leader, request=req, reason=" ")
    assert work.reject_request(actor=plant.leader, request=req, reason="Doublon").status == "rejected"


# ── F08–F12 work orders ───────────────────────────────────────────────────────────────────
def test_f08_numbering_and_task_list_copied(plant):
    tl = TaskList.objects.create(entity=plant.ent, name="Vidange")
    TaskListStep.objects.create(entity=plant.ent, task_list=tl, order=1, label="Vidanger")
    TaskListStep.objects.create(entity=plant.ent, task_list=tl, order=2, label="Mesurer la pression",
                                expects_measure=True)
    a, b = plant.wo(task_list_id=tl.id), plant.wo()
    assert a.number.endswith("00001") and b.number.endswith("00002")
    assert list(a.operations.values_list("label", flat=True)) == ["Vidanger", "Mesurer la pression"]


def test_f09_rg09_stopping_order_puts_equipment_down_and_back(plant):
    wo = run(plant, plant.wo(stops_equipment=True))
    plant.pump.refresh_from_db()
    assert (wo.status, plant.pump.status) == (S.IN_PROGRESS, "down")
    wo = work.complete_work_order(actor=plant.technician, work_order=wo, report="Joint changé", **codes(plant))
    plant.pump.refresh_from_db()
    assert plant.pump.status == "in_service" and wo.downtime_minutes is not None


def test_f09_technician_assigned_can_execute_without_right(plant):
    wo = run(plant, plant.wo())
    entry = work.add_labor(actor=plant.technician, work_order=wo, minutes=90, hourly_rate=Decimal("4000"))
    assert entry.cost == Decimal("6000.00")


def test_f09_rg10_costs_frozen(plant):
    from modules.maintenance.selectors import wo_costs
    set_setting("maintenance", "labor.hourly_rate", "3000", actor=plant.manager, target_id=plant.ent.id)
    part = assets.create_spare_part(actor=plant.manager, entity_id=plant.ent.id, code="J-12", name="Joint",
                                    unit_cost=Decimal("2500"))
    wo = run(plant, plant.wo())
    work.add_labor(actor=plant.technician, work_order=wo, minutes=60)
    work.add_part_usage(actor=plant.technician, work_order=wo, part=part, quantity=Decimal(2))
    part.unit_cost = Decimal("9999")
    part.save()
    assert wo_costs(wo) == {"labor": Decimal("3000.00"), "parts": Decimal("5000.00"), "external": Decimal("0.00"),
                            "total": Decimal("8000.00")}


def test_f09_nothing_recorded_outside_in_progress(plant):
    wo = plant.wo()
    with pytest.raises(InvalidTransition):
        work.add_labor(actor=plant.manager, work_order=wo, minutes=10)


def test_f09_hold_resume(plant):
    wo = run(plant, plant.wo())
    with pytest.raises(ValidationError):
        work.hold_work_order(actor=plant.technician, work_order=wo, reason="")
    wo = work.hold_work_order(actor=plant.technician, work_order=wo, reason="Attente pièce")
    assert wo.status == S.ON_HOLD
    assert work.resume_work_order(actor=plant.technician, work_order=wo).status == S.IN_PROGRESS


def test_f10_rg12_failure_codes_required(plant):
    wo = run(plant, plant.wo())
    with pytest.raises(ValidationError) as e:
        work.complete_work_order(actor=plant.technician, work_order=wo, report="Réparé")
    assert {"failure_mode_id", "failure_cause_id", "remedy_id"} <= set(e.value.message_dict)


def test_f10_rg13_mandatory_operations(plant):
    wo = plant.wo(kind="improvement")
    work.add_operation(actor=plant.manager, work_order=wo, label="Nettoyer", mandatory=True)
    wo = run(plant, wo)
    with pytest.raises(ValidationError) as e:
        work.complete_work_order(actor=plant.technician, work_order=wo, report="Fait")
    assert "operations" in e.value.message_dict
    op = wo.operations.get()
    work.record_operation(actor=plant.technician, operation=op, done=True)
    assert work.complete_work_order(actor=plant.technician, work_order=wo, report="Fait").status == S.DONE


def test_f10_rg14_regulatory_needs_result_and_certificate(plant):
    wo = run(plant, plant.wo(kind="regulatory", title="Contrôle électrique"))
    with pytest.raises(ValidationError) as e:
        work.complete_work_order(actor=plant.technician, work_order=wo, report="Contrôle fait")
    assert {"inspection_result", "certificate_ref"} <= set(e.value.message_dict)


def test_f10_p05_off_validates_directly(plant):
    set_setting("maintenance", "work_order.validation_required", False, actor=plant.manager, target_id=plant.ent.id)
    wo = run(plant, plant.wo(kind="improvement"))
    assert work.complete_work_order(actor=plant.technician, work_order=wo, report="ok").status == S.VALIDATED


def test_f11_rg15_worker_cannot_validate(plant):
    wo = run(plant, plant.wo(kind="improvement"))
    work.add_labor(actor=plant.technician, work_order=wo, minutes=30, technician_id=plant.manager.pk)
    wo = work.complete_work_order(actor=plant.technician, work_order=wo, report="ok")
    with pytest.raises(ValidationError):
        work.validate_work_order(actor=plant.manager, work_order=wo)        # logged time on it
    with pytest.raises(PermissionDenied):
        work.validate_work_order(actor=plant.leader, work_order=wo)         # no validate right


def test_f11_validate_and_reopen(plant):
    wo = run(plant, plant.wo(kind="improvement"))
    wo = work.complete_work_order(actor=plant.technician, work_order=wo, report="ok")
    wo = work.reopen_work_order(actor=plant.manager, work_order=wo, reason="Fuite persiste")
    assert wo.status == S.IN_PROGRESS
    wo = work.complete_work_order(actor=plant.technician, work_order=wo, report="ok")
    assert work.validate_work_order(actor=plant.manager, work_order=wo).status == S.VALIDATED


@pytest.mark.parametrize("state", ["in_progress", "done"])
def test_f12_forbidden_cancel(plant, state):
    wo = run(plant, plant.wo(kind="improvement"))
    if state == "done":
        wo = work.complete_work_order(actor=plant.technician, work_order=wo, report="ok")
    with pytest.raises(InvalidTransition):
        work.cancel_work_order(actor=plant.manager, work_order=wo, reason="x")


def test_f12_cancel_draft_with_reason(plant):
    wo = plant.wo()
    with pytest.raises(ValidationError):
        work.cancel_work_order(actor=plant.manager, work_order=wo, reason="")
    assert work.cancel_work_order(actor=plant.manager, work_order=wo, reason="Doublon").status == S.CANCELLED


def test_forbidden_draft_to_in_progress(plant):
    with pytest.raises(InvalidTransition):
        work.start_work_order(actor=plant.manager, work_order=plant.wo())


def test_p08_tasks_created_and_completed(plant):
    from modules.tasks.models import Task
    set_setting("maintenance", "work_order.create_tasks", True, actor=plant.manager, target_id=plant.ent.id)
    wo = plant.wo(kind="improvement")
    work.add_operation(actor=plant.manager, work_order=wo, label="Graisser")
    wo = run(plant, wo)
    op = wo.operations.get()
    task = Task.objects.get(pk=op.task_id)
    assert task.assignee == plant.technician and task.source_id == str(wo.id)
    work.record_operation(actor=plant.technician, operation=op, done=True)
    task.refresh_from_db()
    assert task.status == "done"


# ── F14 / F15 plans ───────────────────────────────────────────────────────────────────────
def test_f15_rg16_calendar_plan_generates_once(plant):
    plan = work.save_plan(actor=plant.manager, entity_id=plant.ent.id, name="Révision mensuelle",
                          equipment_id=plant.pump.id, interval_days=30, last_done_on=dt.date(2026, 11, 1))
    assert plan.next_due_on == dt.date(2026, 12, 1)
    first = work.generate_due_preventive(entity_id=plant.ent.id, today=dt.date(2026, 11, 25))   # P07 = 7 days
    again = work.generate_due_preventive(entity_id=plant.ent.id, today=dt.date(2026, 11, 26))
    assert len(first) == 1 and again == []
    assert (first[0].kind, first[0].plan, first[0].due_on) == ("preventive", plan, dt.date(2026, 12, 1))


def test_f15_not_due_yet(plant):
    work.save_plan(actor=plant.manager, entity_id=plant.ent.id, name="Révision", equipment_id=plant.pump.id,
                   interval_days=30, last_done_on=dt.date(2026, 11, 1))
    assert work.generate_due_preventive(entity_id=plant.ent.id, today=dt.date(2026, 11, 20)) == []


def test_f14_rg11_meter_plan_and_completion_updates_plan(plant):
    meter = plant.pump.meters.get()
    plan = work.save_plan(actor=plant.manager, entity_id=plant.ent.id, name="Vidange 500 h",
                          equipment_id=plant.pump.id, trigger="meter", meter_id=meter.id, interval_value=500)
    assets.record_meter_reading(actor=plant.manager, meter=meter, value=499)
    assert work.generate_due_preventive(entity_id=plant.ent.id) == []
    assets.record_meter_reading(actor=plant.manager, meter=meter, value=510)
    [wo] = work.generate_due_preventive(entity_id=plant.ent.id)
    wo = run(plant, wo)
    work.complete_work_order(actor=plant.technician, work_order=wo, report="Vidange faite")
    plan.refresh_from_db()
    assert plan.last_done_value == Decimal("510") and plan.next_due_value == Decimal("1010")


def test_f14_calendar_plan_needs_interval(plant):
    with pytest.raises(ValidationError) as e:
        work.save_plan(actor=plant.manager, entity_id=plant.ent.id, name="X", equipment_id=plant.pump.id)
    assert "interval_days" in e.value.message_dict


def test_scrap_deactivates_plans(plant):
    plan = work.save_plan(actor=plant.manager, entity_id=plant.ent.id, name="X", equipment_id=plant.pump.id,
                          interval_days=10)
    assets.scrap_equipment(actor=plant.manager, equipment=plant.pump, reason="HS")
    plan.refresh_from_db()
    assert not plan.is_active


# ── Configuration checks ──────────────────────────────────────────────────────────────────
def test_configuration_checks(plant):
    from omni.core.configuration import status
    results = {r.code: r.ok for r in status("maintenance", plant.ent.id)}
    assert results == {"C01": True, "C02": True, "C03": True, "C04": True}
    assert not {r.code: r.ok for r in status("maintenance", plant.other.id)}["C01"]
