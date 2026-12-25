"""Module 1 — units (F01), positions (F02), assignments (F03), entity (F04), checks, API."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.organizations import services as svc
from omni.core.configuration import status
from omni.core.models import Assignment, AuditLog
from omni.core.permissions import PermissionDenied, has_perm
from omni.events import bus
from omni.testing import PositionFactory, UserFactory
from omni.testing_core import api_as, build_hall


@pytest.fixture
def h(db):
    return build_hall()


def test_f01_create_unit_logs_and_emits(h, django_capture_on_commit_callbacks):
    seen = []
    bus.subscribe("org.unit_created", lambda e, p: seen.append(p))
    with django_capture_on_commit_callbacks(execute=True):
        u = svc.create_unit(actor=h.hr_head, entity_id=h.hall.id, name=" Service technique ", parent_id=h.sg.id)
    assert u.name == "Service technique" and u.parent == h.sg
    assert AuditLog.objects.filter(action="org.unit_created", entity_id=h.hall.id).exists()
    assert seen[-1]["unit_id"] == u.pk


def test_f01_isolation_and_rights(h):
    with pytest.raises(PermissionDenied):
        svc.create_unit(actor=h.agent, entity_id=h.hall.id, name="X")
    with pytest.raises(PermissionDenied):
        svc.create_unit(actor=h.outsider, entity_id=h.hall.id, name="X")


def test_f01_rg01_rg02_parent_rules(h):
    with pytest.raises(ValidationError):
        svc.create_unit(actor=h.hr_head, entity_id=h.hall.id, name="X", parent_id=h.other_unit.id)  # RG01
    with pytest.raises(ValidationError):
        svc.update_unit(actor=h.hr_head, unit=h.sg, parent_id=h.hr.id)                              # RG02 cycle
    with pytest.raises(ValidationError):
        svc.update_unit(actor=h.hr_head, unit=h.sg, parent_id=h.sg.id)
    moved = svc.update_unit(actor=h.hr_head, unit=h.hr, parent_id=None, name="DRH")
    assert moved.parent_id is None and moved.name == "DRH"


def test_f01_rg03_archive_unit(h):
    with pytest.raises(ValidationError):
        svc.archive_unit(actor=h.hr_head, unit=h.sg)        # active sub-unit + held position
    tech = svc.create_unit(actor=h.hr_head, entity_id=h.hall.id, name="Tech")
    pos = svc.create_position(actor=h.hr_head, unit=tech, title="Technicien")
    svc.archive_unit(actor=h.hr_head, unit=tech)
    pos.refresh_from_db()
    assert not tech.is_active and not pos.is_active
    with pytest.raises(ValidationError):
        svc.create_position(actor=h.hr_head, unit=tech, title="Y")
    assert svc.restore_unit(actor=h.hr_head, unit=tech).is_active


def test_f02_rg04_held_position_not_archived(h):
    with pytest.raises(ValidationError):
        svc.archive_position(actor=h.hr_head, position=h.agent_pos)
    today = timezone.localdate()
    Assignment.objects.filter(position=h.agent_pos).update(starts_on=today - dt.timedelta(days=10),
                                                           ends_on=today - dt.timedelta(days=1))
    assert not svc.archive_position(actor=h.hr_head, position=h.agent_pos).is_active


def test_f03_assign_and_rights_follow(h):
    newcomer = UserFactory()
    svc.assign(actor=h.hr_head, position=h.hr_head_pos, user=newcomer)
    assert has_perm(newcomer, "users.view_users", entity_id=h.hall.id)
    a = Assignment.objects.get(user=newcomer)
    svc.end_assignment(actor=h.hr_head, assignment=a, ends_on=timezone.localdate() - dt.timedelta(days=1))
    a.refresh_from_db()
    assert a.ends_on == a.starts_on  # ended before it started: closed on its first day
    with pytest.raises(ValidationError):
        svc.end_assignment(actor=h.hr_head, assignment=a, ends_on=timezone.localdate() + dt.timedelta(days=5))


def test_f03_rg05_interim(h):
    today = timezone.localdate()
    u = UserFactory()
    with pytest.raises(ValidationError):
        svc.assign(actor=h.hr_head, position=h.agent_pos, user=u, kind="interim")
    with pytest.raises(ValidationError):
        svc.assign(actor=h.hr_head, position=h.agent_pos, user=u, kind="interim", ends_on=today + dt.timedelta(days=91))
    a = svc.assign(actor=h.hr_head, position=h.agent_pos, user=u, kind="interim", ends_on=today + dt.timedelta(days=30))
    assert a.delegated_by == h.hr_head


def test_f03_rg06_rg07_rg08(h):
    with pytest.raises(ValidationError):
        svc.assign(actor=h.hr_head, position=h.agent_pos, user=h.agent)                 # RG06 overlap
    with pytest.raises(PermissionDenied):
        svc.assign(actor=h.hr_head, position=h.agent_pos, user=h.hr_head)               # RG07 self
    off = UserFactory(is_active=False)
    with pytest.raises(ValidationError):
        svc.assign(actor=h.hr_head, position=h.agent_pos, user=off)                     # RG08
    assert svc.assign(actor=h.root, position=PositionFactory(unit=h.sg), user=h.root)  # administrator may


def test_f04_entity_admin_only(h):
    with pytest.raises(PermissionDenied):
        svc.update_entity(actor=h.hr_head, entity=h.hall, name="X")
    e = svc.update_entity(actor=h.root, entity=h.hall, code="dla1", currency="xaf")
    assert e.code == "dla1" and e.currency == "XAF"
    with pytest.raises(ValidationError):
        svc.update_entity(actor=h.root, entity=h.hall, owner="x")


def test_checks(h):
    by_code = {c.code: c.ok for c in status("organizations", h.hall.id)}
    assert by_code == {"C01": True, "C02": True}
    from omni.testing import EntityFactory
    empty = EntityFactory()
    assert {c.code: c.ok for c in status("organizations", empty.id)} == {"C01": False, "C02": False}


def test_api_tree_and_actions(h):
    c = api_as(h.hr_head)
    r = c.get(f"/api/v1/org/tree?entity={h.hall.id}")
    assert r.status_code == 200 and "organizations.manage_structure" in r.json()["can"]
    names = {u["name"] for u in r.json()["units"]}
    assert names == {"Secrétariat général", "Ressources humaines"}
    r = c.post("/api/v1/org/units", {"entity_id": h.hall.id, "name": "Voirie"}, format="json")
    assert r.status_code == 201
    uid = r.json()["id"]
    assert c.post("/api/v1/org/positions", {"unit_id": uid, "title": "Chef voirie"}, format="json").status_code == 201
    assert c.post(f"/api/v1/org/units/{uid}/archive").status_code == 200     # its position is not held
    assert c.post(f"/api/v1/org/units/{h.sg.id}/archive").status_code == 422
    assert c.post(f"/api/v1/org/units/{uid}/nope").status_code == 404
    assert api_as(h.agent).get(f"/api/v1/org/tree?entity={h.hall.id}").status_code == 403
    assert api_as(h.outsider).get(f"/api/v1/org/tree?entity={h.hall.id}").status_code == 403
    r = c.post("/api/v1/org/assignments", {"position_id": h.agent_pos.id, "user_id": UserFactory().id,
                                           "kind": "interim", "ends_on": "2000-01-01"}, format="json")
    assert r.status_code == 422 and "ends_on" in r.json()["errors"]
