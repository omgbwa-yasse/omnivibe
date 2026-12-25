"""Module 1 — edge cases of units, positions and assignments, and the API routes not covered elsewhere."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.organizations import services as svc
from omni.core.models import Assignment
from omni.testing import UserFactory
from omni.testing_core import api_as, build_hall


@pytest.fixture
def h(db):
    return build_hall()


def test_f01_unknown_or_archived_parent(h):
    with pytest.raises(ValidationError):
        svc.create_unit(actor=h.hr_head, entity_id=h.hall.id, name="X", parent_id=999999)
    with pytest.raises(ValidationError):
        svc.update_unit(actor=h.hr_head, unit=h.hr, parent_id=999999)
    tech = svc.create_unit(actor=h.hr_head, entity_id=h.hall.id, name="Tech")
    svc.archive_unit(actor=h.hr_head, unit=tech)
    with pytest.raises(ValidationError):
        svc.create_unit(actor=h.hr_head, entity_id=h.hall.id, name="Y", parent_id=tech.id)


def test_f01_update_code_and_archive_twice(h):
    u = svc.update_unit(actor=h.hr_head, unit=h.hr, code=" RH ")
    assert u.code == "RH"
    tech = svc.create_unit(actor=h.hr_head, entity_id=h.hall.id, name="Tech")
    svc.archive_unit(actor=h.hr_head, unit=tech)
    assert svc.archive_unit(actor=h.hr_head, unit=tech).is_active is False      # idempotent


def test_f01_rg03_held_position_blocks_unit_archive(h):
    tech = svc.create_unit(actor=h.hr_head, entity_id=h.hall.id, name="Tech")
    pos = svc.create_position(actor=h.hr_head, unit=tech, title="Technicien")
    svc.assign(actor=h.hr_head, position=pos, user=UserFactory())
    with pytest.raises(ValidationError):
        svc.archive_unit(actor=h.hr_head, unit=tech)


def test_f01_restore_needs_active_parent(h):
    parent = svc.create_unit(actor=h.hr_head, entity_id=h.hall.id, name="P")
    child = svc.create_unit(actor=h.hr_head, entity_id=h.hall.id, name="C", parent_id=parent.id)
    svc.archive_unit(actor=h.hr_head, unit=child)
    svc.archive_unit(actor=h.hr_head, unit=parent)
    with pytest.raises(ValidationError):
        svc.restore_unit(actor=h.hr_head, unit=child)


def test_f02_rename_and_restore_position(h):
    tech = svc.create_unit(actor=h.hr_head, entity_id=h.hall.id, name="Tech")
    pos = svc.create_position(actor=h.hr_head, unit=tech, title="Technicien")
    assert svc.rename_position(actor=h.hr_head, position=pos, title=" Chef technicien ").title == "Chef technicien"
    svc.archive_position(actor=h.hr_head, position=pos)
    assert svc.restore_position(actor=h.hr_head, position=pos).is_active
    svc.archive_position(actor=h.hr_head, position=pos)
    svc.archive_unit(actor=h.hr_head, unit=tech)
    with pytest.raises(ValidationError):
        svc.restore_position(actor=h.hr_head, position=pos)


def test_f03_rg08_archived_position_inactive_user_bad_kind(h):
    tech = svc.create_unit(actor=h.hr_head, entity_id=h.hall.id, name="Tech")
    pos = svc.create_position(actor=h.hr_head, unit=tech, title="Technicien")
    svc.archive_position(actor=h.hr_head, position=pos)
    with pytest.raises(ValidationError):
        svc.assign(actor=h.hr_head, position=pos, user=UserFactory())
    with pytest.raises(ValidationError):
        svc.assign(actor=h.hr_head, position=h.agent_pos, user=UserFactory(is_active=False))
    with pytest.raises(ValidationError):
        svc.assign(actor=h.hr_head, position=h.agent_pos, user=UserFactory(), kind="boss")
    today = timezone.localdate()
    with pytest.raises(ValidationError):
        svc.assign(actor=h.hr_head, position=h.agent_pos, user=UserFactory(), starts_on=today,
                   ends_on=today - dt.timedelta(days=1))


# ---- API --------------------------------------------------------------------------------------

def test_api_units_positions_round_trip(h):
    c = api_as(h.hr_head)
    unit = c.post("/api/v1/org/units", {"entity_id": h.hall.id, "name": "Voirie"}, format="json").json()
    r = c.patch(f"/api/v1/org/units/{unit['id']}", {"name": "Voirie urbaine", "parent_id": h.sg.id}, format="json")
    assert r.status_code == 200 and r.json()["name"] == "Voirie urbaine"
    pos = c.post("/api/v1/org/positions", {"unit_id": unit["id"], "title": "Cantonnier"}, format="json")
    assert pos.status_code == 201
    pid = pos.json()["id"]
    assert c.patch(f"/api/v1/org/positions/{pid}", {"title": "Chef cantonnier"}, format="json").status_code == 200
    assert c.post(f"/api/v1/org/positions/{pid}/archive").status_code == 200
    assert c.post(f"/api/v1/org/positions/{pid}/restore").status_code == 200
    assert c.post(f"/api/v1/org/positions/{pid}/explode").status_code == 404
    assert c.post(f"/api/v1/org/units/{unit['id']}/restore").status_code == 200


def test_api_assignments_list_and_end(h):
    c = api_as(h.hr_head)
    newcomer = UserFactory()
    r = c.post("/api/v1/org/assignments", {"position_id": h.agent_pos.id, "user_id": newcomer.id}, format="json")
    assert r.status_code == 201
    aid = r.json()["id"]
    listing = c.get(f"/api/v1/org/assignments?entity={h.hall.id}&active=true&user={newcomer.id}").json()
    assert [a["id"] for a in listing["data"]] == [aid]
    end = timezone.localdate().isoformat()
    assert c.post(f"/api/v1/org/assignments/{aid}/end", {"ends_on": end}, format="json").status_code == 200
    assert Assignment.objects.get(pk=aid).ends_on.isoformat() == end
    assert c.post("/api/v1/org/assignments", {"position_id": h.agent_pos.id, "user_id": newcomer.id,
                                               "starts_on": "pas-une-date"}, format="json").status_code == 422


def test_api_entity_detail_admin_only(h):
    assert api_as(h.hr_head).patch(f"/api/v1/org/entities/{h.hall.id}", {"name": "X"}, format="json").status_code == 403
    r = api_as(h.root).patch(f"/api/v1/org/entities/{h.hall.id}", {"name": "Mairie de Douala I"}, format="json")
    assert r.status_code == 200 and r.json()["name"] == "Mairie de Douala I"
