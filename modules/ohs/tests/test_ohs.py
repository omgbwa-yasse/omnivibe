"""Module 128 — acceptance criteria and business rules (docs/02, docs/07)."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.attendance.tests.conftest import api_as
from modules.ohs import defaults, events
from modules.ohs.models import Action, HazardCategory, Incident, InspectionTemplate, PermitType, PpeItem, WorkPermit
from modules.ohs.services import actions as act
from modules.ohs.services import incidents as inc
from modules.ohs.services import inspections as insp
from modules.ohs.services import permits as pmt
from modules.ohs.services import ppe, reports, risks, scheduled
from modules.tasks.models import Task
from modules.tasks.services import task as tasks
from modules.training.models import QualificationType
from modules.training.services import qualifications as quals
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

pytestmark = pytest.mark.django_db
NOW = timezone.now


def _report(o, kind="lost_time", actor=None, **kw):
    return inc.report_incident(actor=actor or o.alice_user, entity_id=o.hq.pk, kind=kind, site=o.site, zone=o.zone,
                               occurred_at=NOW() - dt.timedelta(hours=2), title="Chute d'une échelle",
                               description="Glissade sur sol huileux", **kw)


def test_f15_defaults_idempotent(ohs):
    assert defaults.install(ohs.hq.pk) == {}
    assert HazardCategory.objects.filter(entity=ohs.hq).count() == 8
    assert PermitType.objects.get(entity=ohs.hq, code="HEIGHT").qualifications == ["HAUTEUR"]


def test_f04_employee_reports_rg06_deadline(ohs, django_capture_on_commit_callbacks, events):  # noqa: F811
    with django_capture_on_commit_callbacks(execute=True):
        i = _report(ohs)
    assert i.number.startswith("INC-") and i.status == "reported"
    assert i.declaration_due == i.occurred_at + dt.timedelta(hours=72)
    names = [e for e, _p in events]
    assert "ohs.incident_reported" in names and "ohs.alert" in names
    near = _report(ohs, kind="near_miss")
    assert near.declaration_due is None


def test_rg05_future_and_rights(ohs):
    with pytest.raises(ValidationError):
        inc.report_incident(actor=ohs.alice_user, entity_id=ohs.hq.pk, kind="near_miss", site=ohs.site,
                            occurred_at=NOW() + dt.timedelta(days=1), title="x", description="y")
    with pytest.raises(PermissionDenied):
        _report(ohs, actor=ohs.outsider)
    # The reporter sees his incident, not the whole list.
    _report(ohs)
    assert api_as(ohs.alice_user).get(f"/api/v1/ohs/incidents?entity={ohs.hq.pk}").status_code == 403
    assert api_as(ohs.hse).get(f"/api/v1/ohs/incidents?entity={ohs.hq.pk}").status_code == 200


def test_sensitive_fields_masked(ohs):
    i = _report(ohs)
    inc.add_victim(actor=ohs.hse, incident=i, employee=ohs.bob, injury="Fracture du poignet", body_part="Poignet",
                   sick_leave_from=timezone.localdate(), sick_leave_to=timezone.localdate() + dt.timedelta(days=9))
    hse = api_as(ohs.hse).get(f"/api/v1/ohs/incidents/{i.pk}").json()
    assert hse["victims"][0]["injury"] == "Fracture du poignet" and hse["victims"][0]["lost_days"] == 10
    chief = api_as(ohs.chief).get(f"/api/v1/ohs/incidents/{i.pk}").json()
    assert "injury" not in chief["victims"][0] and "lost_days" not in chief["victims"][0]


def test_rg08_cause_tree(ohs):
    i = _report(ohs)
    inc.start_investigation(actor=ohs.hse, incident=i)
    with pytest.raises(ValidationError):
        inc.save_investigation(actor=ohs.hse, incident=i, causes=[{"id": "a", "label": "A", "parent": "b"},
                                                                  {"id": "b", "label": "B", "parent": "a"}])
    inc.save_investigation(actor=ohs.hse, incident=i, causes=[{"id": "a", "label": "Chute"},
                                                              {"id": "b", "label": "Sol huileux", "parent": "a"}],
                           findings="Fuite non signalée")
    i.refresh_from_db()
    assert len(i.causes) == 2


def test_rg10_close_needs_declaration_findings_and_actions(ohs, django_capture_on_commit_callbacks):
    i = _report(ohs)
    inc.add_victim(actor=ohs.hse, incident=i, employee=ohs.bob, lost_days=3)
    inc.start_investigation(actor=ohs.hse, incident=i)
    inc.save_investigation(actor=ohs.hse, incident=i, findings="Sol glissant")
    with pytest.raises(ValidationError):
        inc.close_incident(actor=ohs.hse, incident=i)                       # not declared
    inc.declare(actor=ohs.hse, incident=i, declared_on=timezone.localdate(), reference="CNPS-2026-001")
    a = act.add_action(actor=ohs.hse, entity_id=ohs.hq.pk, incident=i, title="Poser un revêtement antidérapant",
                       owner_id=ohs.hse.pk)
    i.refresh_from_db()
    assert i.status == "actions" and a.task_id
    with pytest.raises(ValidationError):
        inc.close_incident(actor=ohs.hse, incident=i)                       # open action
    with django_capture_on_commit_callbacks(execute=True):                  # RG13: the task drives the action
        tasks.complete_task(task=Task.objects.get(pk=a.task_id), actor=ohs.hse, system=True)
    a.refresh_from_db()
    assert a.status == "done"
    inc.close_incident(actor=ohs.hse, incident=i)
    i.refresh_from_db()
    assert i.status == "closed"
    with pytest.raises(InvalidTransition):
        inc.dismiss_incident(actor=ohs.hse, incident=i, reason="x")


def test_rg09_declaration_needs_injured_employee_rg11_no_dismiss(ohs):
    i = _report(ohs)
    with pytest.raises(ValidationError):
        inc.declare(actor=ohs.hse, incident=i, declared_on=timezone.localdate(), reference="R")
    inc.add_victim(actor=ohs.hse, incident=i, employee=ohs.bob)
    inc.declare(actor=ohs.hse, incident=i, declared_on=timezone.localdate(), reference="R1")
    with pytest.raises(ValidationError):
        inc.dismiss_incident(actor=ohs.hse, incident=i, reason="Erreur")
    near = _report(ohs, kind="near_miss")
    with pytest.raises(ValidationError):
        inc.declare(actor=ohs.hse, incident=near, declared_on=timezone.localdate(), reference="R2")
    inc.dismiss_incident(actor=ohs.hse, incident=near, reason="Doublon")


def test_f02_hazard_rg02_rg03_rg04_and_export(ohs):
    cat = HazardCategory.objects.get(entity=ohs.hq, code="PHYS")
    data = {"site": ohs.site, "zone": ohs.zone, "category": cat, "activity": "Maintenance des presses",
            "description": "Écrasement des mains", "severity": 4, "probability": 3}
    with pytest.raises(ValidationError):
        risks.save_hazard(actor=ohs.hse, entity_id=ohs.hq.pk, data={**data, "severity": 5})
    with pytest.raises(PermissionDenied):
        risks.save_hazard(actor=ohs.chief, entity_id=ohs.hq.pk, data=data)
    h = risks.save_hazard(actor=ohs.hse, entity_id=ohs.hq.pk, data=data)
    assert h.score == 12 and h.review_due.year == h.assessed_on.year + 1
    row = risks.register(ohs.hq.pk)[0]
    assert row["high"] and row["needs_action"]
    act.add_action(actor=ohs.hse, entity_id=ohs.hq.pk, hazard=h, title="Carter de protection", kind="preventive")
    assert not risks.register(ohs.hq.pk)[0]["needs_action"]
    r = api_as(ohs.chief).get(f"/api/v1/ohs/hazards/export?entity={ohs.hq.pk}")
    assert r.status_code == 200 and "Écrasement des mains" in r.content.decode("utf-8")


def test_f09_ppe(ohs):
    shoes = PpeItem.objects.get(entity=ohs.hq, code="SHOES")
    with pytest.raises(ValidationError):
        ppe.issue(actor=ohs.hse, employee=ohs.bob, item=shoes, size="50")
    x = ppe.issue(actor=ohs.hse, employee=ohs.bob, item=shoes, size="42", issued_on=dt.date(2026, 1, 15))
    assert x.renew_on == dt.date(2027, 1, 15)
    with pytest.raises(PermissionDenied):
        ppe.acknowledge(actor=ohs.alice_user, issue=x)                      # not hers
    ppe.acknowledge(actor=ohs.bob_user, issue=x)
    ppe.give_back(actor=ohs.hse, issue=x, lost=True)
    x.refresh_from_db()
    assert x.acknowledged and x.status == "lost"
    mine = api_as(ohs.bob_user).get(f"/api/v1/ohs/me?entity={ohs.hq.pk}").json()
    assert mine["ppe"][0]["item"] == shoes.name


def test_f10_inspection_rg15(ohs):
    tpl = InspectionTemplate.objects.get(entity=ohs.hq, code="WORKSHOP")
    x = insp.plan(actor=ohs.hse, entity_id=ohs.hq.pk, site=ohs.site, template=tpl, planned_on=timezone.localdate())
    with pytest.raises(ValidationError):
        insp.record(actor=ohs.hse, inspection=x, answers={"guards": "ok"})
    answers = {it["code"]: "ok" for it in tpl.items}
    answers["guards"] = "ko"
    insp.record(actor=ohs.hse, inspection=x, answers=answers)
    x.refresh_from_db()
    assert x.score == 80 and [p["code"] for p in insp.failed_points(x)] == ["guards"]
    a = act.add_action(actor=ohs.hse, entity_id=ohs.hq.pk, inspection=x, title="Remettre le carter")
    assert a.inspection_id == x.pk


def test_f11_permit_rules(ohs, django_capture_on_commit_callbacks, events):  # noqa: F811
    height = PermitType.objects.get(entity=ohs.hq, code="HEIGHT")
    start = NOW() + dt.timedelta(hours=1)
    with pytest.raises(ValidationError):                                    # RG16: 12 h max (P10)
        pmt.request_permit(actor=ohs.hse, entity_id=ohs.hq.pk, ptype=height, site=ohs.site, work="Toiture",
                           valid_from=start, valid_to=start + dt.timedelta(hours=20), workers=[ohs.bob])
    p = pmt.request_permit(actor=ohs.hse, entity_id=ohs.hq.pk, ptype=height, site=ohs.site, work="Toiture",
                           valid_from=start, valid_to=start + dt.timedelta(hours=8), workers=[ohs.bob])
    with pytest.raises(PermissionDenied):                                   # RG17: not by the requester
        pmt.approve(actor=ohs.hse, permit=p, precautions=height.checklist)
    with pytest.raises(ValidationError):                                    # RG19: every precaution
        pmt.approve(actor=ohs.chief, permit=p, precautions=height.checklist[:1])
    with pytest.raises(ValidationError):                                    # RG18: bob lacks HAUTEUR
        pmt.approve(actor=ohs.chief, permit=p, precautions=height.checklist)
    qtype = QualificationType.objects.get(entity=ohs.hq, code="HAUTEUR")
    quals.grant(actor=None, employee=ohs.bob, qtype=qtype, obtained_on=timezone.localdate() - dt.timedelta(days=10),
                proof="Attestation")
    with django_capture_on_commit_callbacks(execute=True):
        pmt.approve(actor=ohs.chief, permit=p, precautions=height.checklist)
    assert "ohs.permit_approved" in [e for e, _p in events]
    pmt.close(actor=ohs.hse, permit=p)                                      # the requester closes his permit
    p.refresh_from_db()
    assert p.status == "closed"


def test_permit_expiry_and_daily(ohs):
    hot = PermitType.objects.get(entity=ohs.hq, code="HOT")
    start = NOW() + dt.timedelta(minutes=30)
    p = pmt.request_permit(actor=ohs.hse, entity_id=ohs.hq.pk, ptype=hot, site=ohs.site, work="Soudure",
                           valid_from=start, valid_to=start + dt.timedelta(hours=2), contractor="Soudex",
                           workers=[])
    pmt.approve(actor=ohs.chief, permit=p, precautions=hot.checklist)
    WorkPermit.objects.filter(pk=p.pk).update(valid_from=NOW() - dt.timedelta(hours=5),
                                              valid_to=NOW() - dt.timedelta(hours=1))
    i = _report(ohs)
    Incident.objects.filter(pk=i.pk).update(declaration_due=NOW() - dt.timedelta(hours=1))
    out = scheduled.run_daily(ohs.hq.pk)
    assert out["permits_expired"] == 1 and out["declarations"] == 1
    p.refresh_from_db()
    assert p.status == "expired"


def test_r02_kpis(ohs):
    i = _report(ohs)
    inc.add_victim(actor=ohs.hse, incident=i, employee=ohs.bob, lost_days=10)
    _report(ohs, kind="near_miss")
    k = reports.kpis(ohs.hq.pk)
    assert k["lost_time"] == 1 and k["lost_days"] == 10 and k["near_misses"] == 1
    assert k["days_without_accident"] in (0, 1) and k["declarations_pending"] == 1
    assert k["tf"] is not None and float(k["tf"]) > 0
    r = api_as(ohs.alice_user).get(f"/api/v1/ohs/dashboard?entity={ohs.hq.pk}")
    assert r.status_code == 403


def test_api_flow(ohs):
    c = api_as(ohs.alice_user)
    r = c.post("/api/v1/ohs/incidents", {"entity_id": ohs.hq.pk, "kind": "dangerous", "site_id": str(ohs.site.pk),
                                         "occurred_at": (NOW() - dt.timedelta(hours=1)).isoformat(),
                                         "title": "Câble dénudé", "description": "Près de la presse 2"},
               format="json")
    assert r.status_code == 201, r.content
    pk = r.json()["id"]
    assert c.get(f"/api/v1/ohs/incidents/{pk}").json()["allowed_actions"] == ["victim", "witness"]
    h = api_as(ohs.hse)
    assert h.post(f"/api/v1/ohs/incidents/{pk}/investigate", {}, format="json").status_code == 200
    r = h.post(f"/api/v1/ohs/incidents/{pk}/close", {}, format="json")
    assert r.status_code == 200 and r.json()["status"] == "closed"
    assert Action.objects.count() == 0
    assert events.ALERT == "ohs.alert"
