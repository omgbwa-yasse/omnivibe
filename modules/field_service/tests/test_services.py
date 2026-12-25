from __future__ import annotations

import datetime as dt
from unittest import mock

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.field_service import defaults
from modules.field_service.models import Intervention, ServiceSite, ServiceType, Visit
from modules.field_service.selectors import (
    allowed_actions,
    planning,
    report_activity,
    report_parts,
    report_service,
    visible_interventions,
)
from modules.field_service.services import interventions as svc
from modules.field_service.services import resources as res
from modules.field_service.settings import has_dispatcher, has_technician, has_type, pattern_valid
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting

S = Intervention.Status
SIG = "data:image/png;base64,iVBORw0KGgo="


def _finish(co, i, **kw):
    svc.arrive(actor=co.paul, intervention=i)
    kw.setdefault("report", "Condensateur remplacé")
    kw.setdefault("checklist", co.checklist)
    kw.setdefault("signature", SIG)
    kw.setdefault("signed_by", "Mme Ngo")
    return svc.complete_intervention(actor=co.paul, intervention=i, **kw)


def test_defaults_idempotent_and_checks(co):
    assert defaults.install(co.ent) == {"types": 0, "reasons": 0}
    assert has_type(co.ent.id) and pattern_valid(co.ent.id) and has_technician(co.ent.id) and has_dispatcher(co.ent.id)
    assert not has_technician(co.other.id)
    t = ServiceType.objects.get(entity=co.ent, code="repair")
    t.labels = {"fr": "Dépannage express", "en": ""}
    t.save()
    defaults.install(co.ent)
    t.refresh_from_db()
    assert t.labels["fr"] == "Dépannage express" and t.labels["en"] == "Repair"


def test_f04_rg01_number_uses_type_prefix(co):
    a, b = co.request(), co.request(type_id=co.install.id)
    year = timezone.localdate().year
    assert a.number == f"DEP-{year}-00001" and b.number == f"INS-{year}-00002"
    assert a.status == S.REQUESTED and a.requester == co.sales


def test_f04_site_created_on_the_fly_and_checks(co):
    i = co.request(site_id=None, site={"name": "Entrepôt", "city": "Yaoundé"})
    assert i.site.name == "Entrepôt" and i.site.customer == co.customer
    other_site = ServiceSite.objects.create(entity=co.ent, customer=co.customer, name="Ancien", is_active=False)
    with pytest.raises(ValidationError):
        co.request(site_id=other_site.id)
    with pytest.raises(ValidationError):
        co.request(wanted_by=timezone.localdate() - dt.timedelta(days=1))
    with pytest.raises(PermissionDenied):
        co.request(actor=co.outsider)


def test_f05_rg02_no_double_booking(co):
    co.scheduled(hour=9)                                   # 9:00–10:00 (repair = 60 min)
    i = co.request()
    with pytest.raises(ValidationError, match="already booked"):
        svc.schedule_intervention(actor=co.dispatcher, intervention=i, technician_id=co.paul.pk, start=co.at(9))
    ok = svc.schedule_intervention(actor=co.dispatcher, intervention=i, technician_id=co.paul.pk, start=co.at(10))
    assert ok.scheduled_end == co.at(11) and ok.unit == co.north
    set_setting("field_service", "schedule.allow_overlap", True, actor=co.boss, target_id=co.ent.id)
    j = co.request()
    assert svc.schedule_intervention(actor=co.dispatcher, intervention=j, technician_id=co.paul.pk,
                                     start=co.at(9)).status == S.SCHEDULED


def test_f05_rg03_skill_and_active(co):
    co.repair.skill = "electricite"
    co.repair.save()
    i = co.request()
    with pytest.raises(ValidationError, match="skill"):
        svc.schedule_intervention(actor=co.dispatcher, intervention=i, technician_id=co.paul.pk, start=co.at(9))
    assert svc.schedule_intervention(actor=co.dispatcher, intervention=i, technician_id=co.eric.pk,
                                     start=co.at(9)).technician == co.eric
    with pytest.raises(ValidationError, match="not an active technician"):
        svc.schedule_intervention(actor=co.dispatcher, intervention=co.request(), technician_id=co.sales.pk,
                                  start=co.at(14))


def test_f05_rescheduling_notifies_both_technicians(co, django_capture_on_commit_callbacks):
    i = co.scheduled()
    with mock.patch("modules.field_service.events.bus.publish") as pub, \
            django_capture_on_commit_callbacks(execute=True):
        svc.schedule_intervention(actor=co.dispatcher, intervention=i, technician_id=co.eric.pk, start=co.at(15))
    (event, payload), = [c.args for c in pub.call_args_list]
    assert event == "field_service.intervention_scheduled"
    assert payload["recipient_ids"] == [co.eric.pk, co.paul.pk]


def test_f06_f07_full_cycle_with_signature_and_proof(co, django_capture_on_commit_callbacks):
    i = co.scheduled()
    assert allowed_actions(co.paul, i) == ["start_travel", "arrive", "fail_visit"]
    assert allowed_actions(co.eric, i) == []                     # another technician's intervention
    svc.start_travel(actor=co.paul, intervention=i)
    i = svc.arrive(actor=co.paul, intervention=i, latitude="4.0501", longitude="9.7001")
    assert i.status == S.ON_SITE and not i.arrived_far
    with mock.patch("modules.field_service.events.bus.publish") as pub, \
            django_capture_on_commit_callbacks(execute=True):
        i = svc.complete_intervention(actor=co.paul, intervention=i, report="Condensateur remplacé",
                                      checklist=co.checklist, signature=SIG, signed_by="Mme Ngo",
                                      parts=[{"label": "Condensateur 35µF", "quantity": "1", "unit_cost": "8500"}])
    assert i.status == S.DONE and i.signed_at and len(i.report_hash) == 64
    assert i.report_hash == svc.report_digest(i, [("Condensateur 35µF", i.parts.get().quantity,
                                                   i.parts.get().unit_cost)])
    assert i.checklist_answers == {"safety": True, "cause": "Condensateur HS", "tested": True}
    payload = pub.call_args.args[1]
    assert co.sales.pk in payload["recipient_ids"] and co.dispatcher.pk in payload["recipient_ids"]
    assert Visit.objects.get(intervention=i).outcome == "done"


def test_rg09_far_arrival_is_flagged_not_refused(co):
    i = svc.arrive(actor=co.paul, intervention=co.scheduled(), latitude="4.10", longitude="9.70")   # ≈ 5.5 km
    assert i.status == S.ON_SITE and i.arrived_far
    set_setting("field_service", "checkin.max_distance_m", 0, actor=co.boss, target_id=co.ent.id)
    j = svc.arrive(actor=co.paul, intervention=co.scheduled(hour=14), latitude="4.10", longitude="9.70")
    assert not j.arrived_far


def test_rg04_rg05_completion_rules(co):
    i = co.scheduled()
    svc.arrive(actor=co.paul, intervention=i)
    with pytest.raises(ValidationError, match="report"):
        svc.complete_intervention(actor=co.paul, intervention=i, report=" ", checklist=co.checklist, signature=SIG,
                                  signed_by="X")
    with pytest.raises(ValidationError, match="Cause"):
        svc.complete_intervention(actor=co.paul, intervention=i, report="ok", checklist={"safety": True,
                                                                                         "tested": True},
                                  signature=SIG, signed_by="X")
    with pytest.raises(ValidationError, match="signature"):
        svc.complete_intervention(actor=co.paul, intervention=i, report="ok", checklist=co.checklist)
    with pytest.raises(ValidationError, match="signature"):
        svc.complete_intervention(actor=co.paul, intervention=i, report="ok", checklist=co.checklist,
                                  signature="data:image/jpeg;base64,xx", signed_by="X")
    with pytest.raises(ValidationError, match="parts"):
        svc.complete_intervention(actor=co.paul, intervention=i, report="ok", checklist=co.checklist,
                                  customer_absent_reason="Parti", parts=[{"label": "Vis", "quantity": "0"}])
    done = svc.complete_intervention(actor=co.paul, intervention=i, report="ok", checklist=co.checklist,
                                     customer_absent_reason="Client parti avant la fin")
    assert done.status == S.DONE and not done.signature_image


def test_forbidden_transitions(co):
    i = co.request()
    with pytest.raises(PermissionDenied):
        svc.arrive(actor=co.paul, intervention=i)                    # not assigned
    i = co.scheduled()
    with pytest.raises(InvalidTransition):
        svc.complete_intervention(actor=co.paul, intervention=i, report="x")   # not on site
    with pytest.raises(PermissionDenied):
        svc.start_travel(actor=co.eric, intervention=i)
    with pytest.raises(PermissionDenied):
        svc.schedule_intervention(actor=co.paul, intervention=i, technician_id=co.paul.pk, start=co.at(15))
    with pytest.raises(PermissionDenied):
        svc.validate_intervention(actor=co.paul, intervention=_finish(co, i))
    closed = svc.validate_intervention(actor=co.dispatcher, intervention=i)
    for call in (lambda: svc.cancel_intervention(actor=co.boss, intervention=closed, reason="x"),
                 lambda: svc.validate_intervention(actor=co.boss, intervention=closed)):
        with pytest.raises(InvalidTransition):
            call()


def test_f08_rg07_failed_visit(co, django_capture_on_commit_callbacks):
    i = co.scheduled()
    svc.start_travel(actor=co.paul, intervention=i)
    with mock.patch("modules.field_service.events.bus.publish") as pub, \
            django_capture_on_commit_callbacks(execute=True):
        i = svc.fail_visit(actor=co.paul, intervention=i, reason_id=co.absent.id, comment="Porte close")
    assert i.status == S.REQUESTED and i.attempts == 1 and i.technician is None and i.travel_started_at is None
    assert pub.call_args.args[0] == "field_service.visit_failed" and co.dispatcher.pk in pub.call_args.args[1][
        "recipient_ids"]
    with pytest.raises(InvalidTransition):
        svc.fail_visit(actor=co.dispatcher, intervention=i, reason_id=co.absent.id)
    svc.schedule_intervention(actor=co.dispatcher, intervention=i, technician_id=co.paul.pk, start=co.at(14))
    _finish(co, i)
    r = report_service(co.ent.id, timezone.localdate(), timezone.localdate() + dt.timedelta(days=2))
    assert r["done"] == 1 and r["first_time_fix"] == 0.0 and r["failed_visits"] == 1


def test_f09_validate_emits_billable_lines(co, django_capture_on_commit_callbacks):
    i = _finish(co, co.scheduled(), parts=[{"label": "Gaz R32", "quantity": "1.5", "unit_cost": "12000"}])
    with mock.patch("modules.field_service.events.bus.publish") as pub, \
            django_capture_on_commit_callbacks(execute=True):
        i = svc.validate_intervention(actor=co.dispatcher, intervention=i)
    assert i.status == S.CLOSED and i.work_minutes is not None
    event, payload = pub.call_args.args
    assert event == "field_service.intervention_closed"
    assert [line["kind"] for line in payload["lines"]] == ["labour", "part"]
    assert report_parts(co.ent.id, timezone.localdate(), timezone.localdate() + dt.timedelta(days=2))[
        "total_cost"] == 18000


def test_f10_cancel_requires_reason(co):
    i = co.scheduled()
    with pytest.raises(ValidationError):
        svc.cancel_intervention(actor=co.dispatcher, intervention=i, reason=" ")
    assert svc.cancel_intervention(actor=co.dispatcher, intervention=i, reason="Doublon").status == S.CANCELLED


def test_rg08_visibility(co):
    north = co.scheduled()
    south = co.scheduled(tech=co.eric)
    queued = co.request()
    assert set(visible_interventions(co.dispatcher)) == {north, south, queued}
    assert set(visible_interventions(co.south_disp)) == {south}             # unit-scoped: the technician's unit
    assert set(visible_interventions(co.paul)) == {north}
    assert set(visible_interventions(co.sales)) == {north, south, queued}   # requester of all three
    assert not visible_interventions(co.outsider).exists()
    with pytest.raises(PermissionDenied):
        svc.schedule_intervention(actor=co.south_disp, intervention=north, technician_id=co.eric.pk,
                                  start=co.at(16))


def test_f11_planning_and_queue_order(co):
    co.scheduled()
    urgent = co.request(priority="urgent")
    low = co.request(priority="low")
    p = planning(co.dispatcher, co.ent.id, timezone.localdate() + dt.timedelta(days=1))
    assert [i.priority for i in p["queue"]] == ["urgent", "low"] and p["queue"][0] == urgent and low
    assert len(p["slots"][co.paul.pk]) == 1


def test_f12_reminders_once_a_day(co, django_capture_on_commit_callbacks):
    i = co.scheduled()
    Intervention.objects.filter(pk=i.pk).update(scheduled_start=co.at(9, day=-2), scheduled_end=co.at(10, day=-2))
    co.request(wanted_by=timezone.localdate())
    tomorrow = timezone.localdate() + dt.timedelta(days=1)
    with django_capture_on_commit_callbacks(execute=True):
        assert svc.remind_late(tomorrow) == 2
        assert svc.remind_late(tomorrow) == 0
    set_setting("field_service", "reminders.enabled", False, actor=co.boss, target_id=co.ent.id)
    assert svc.remind_late(tomorrow + dt.timedelta(days=1)) == 0


def test_resources_validation(co):
    with pytest.raises(ValidationError):
        res.save_technician(actor=co.boss, entity_id=co.ent.id, user_id=co.outsider.pk)
    with pytest.raises(PermissionDenied):
        res.save_technician(actor=co.paul, entity_id=co.ent.id, user_id=co.paul.pk)
    t = res.save_type(actor=co.boss, entity_id=co.ent.id, code="audit", labels={"fr": "Audit"}, prefix="aud",
                      checklist=[{"label": "Photo prise", "kind": "bool", "required": True}])
    assert t.prefix == "AUD" and t.checklist[0]["key"] == "p1" and t.requires_signature
    with pytest.raises(ValidationError):
        res.save_type(actor=co.boss, entity_id=co.ent.id, code="x", labels={"fr": "X"}, prefix="X",
                      checklist=[{"label": "a", "kind": "photo"}])
    with pytest.raises(ValidationError):
        res.update_site(actor=co.boss, site=co.site, changes={"latitude": "120"})


def test_reports_activity(co):
    _finish(co, co.scheduled())
    co.request()
    r = report_activity(co.ent.id, timezone.localdate(), timezone.localdate() + dt.timedelta(days=2))
    assert r["requested"] == 2 and r["done"] == 1 and r["unscheduled"] == 1
    assert r["by_type"] == [{"type": "repair", "count": 1}]
