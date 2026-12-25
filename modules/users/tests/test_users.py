"""Module 2 — accounts (F01), catalogue (F02), rights (F03), effective rights (F04), API."""
from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError
from rest_framework.authtoken.models import Token

from modules.users import services as svc
from omni.core.models import AuditLog, Grant
from omni.core.permissions import PermissionDenied, has_perm
from omni.testing import UserFactory
from omni.testing_core import api_as, build_hall

STRONG = "Douala-2026-Secret"


@pytest.fixture
def h(db):
    return build_hall()


def test_f02_catalog_reads_manifests():
    names = svc.catalog_names()
    assert {"users.manage_grants", "organizations.manage_structure", "audit.view_log"} <= names
    assert any(p["permission"].startswith("tasks.") for p in svc.catalog())


def test_f01_create_user_with_position(h):
    u = svc.create_user(actor=h.hr_head, entity_id=h.hall.id, username="mbarga", password=STRONG,
                        first_name="Paul", position=h.agent_pos)
    assert u.check_password(STRONG) and svc.members(h.hall.id).filter(pk=u.pk).exists()
    assert AuditLog.objects.filter(action="user.created", entity_id=h.hall.id).exists()


def test_f01_rg01_password_and_username(h):
    with pytest.raises(ValidationError):
        svc.create_user(actor=h.hr_head, entity_id=h.hall.id, username="x", password="short")
    with pytest.raises(ValidationError):
        svc.create_user(actor=h.hr_head, entity_id=h.hall.id, username=h.agent.username.upper(), password=STRONG)
    with pytest.raises(PermissionDenied):
        svc.create_user(actor=h.agent, entity_id=h.hall.id, username="y", password=STRONG)


def test_f01_deactivate_revokes_tokens(h):
    Token.objects.create(user=h.agent)
    svc.deactivate_user(actor=h.hr_head, user=h.agent, entity_id=h.hall.id)
    h.agent.refresh_from_db()
    assert not h.agent.is_active and not Token.objects.filter(user=h.agent).exists()
    assert svc.reactivate_user(actor=h.hr_head, user=h.agent, entity_id=h.hall.id).is_active


def test_f01_rg02_rg04_who_can_be_managed(h):
    with pytest.raises(PermissionDenied):
        svc.deactivate_user(actor=h.hr_head, user=h.hr_head, entity_id=h.hall.id)       # self
    with pytest.raises(PermissionDenied):
        svc.deactivate_user(actor=h.hr_head, user=h.root, entity_id=h.hall.id)          # administrator
    with pytest.raises(PermissionDenied):
        svc.deactivate_user(actor=h.hr_head, user=h.outsider, entity_id=h.hall.id)      # not a member
    with pytest.raises(PermissionDenied):
        svc.deactivate_user(actor=h.outsider, user=h.agent, entity_id=h.hall.id)        # other entity


def test_f01_reset_password(h):
    Token.objects.create(user=h.agent)
    svc.reset_password(actor=h.hr_head, user=h.agent, entity_id=h.hall.id, password=STRONG)
    h.agent.refresh_from_db()
    assert h.agent.check_password(STRONG) and not Token.objects.filter(user=h.agent).exists()


def test_f03_add_and_remove_grant(h):
    g = svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="audit.view_log", position=h.agent_pos)
    assert has_perm(h.agent, "audit.view_log", entity_id=h.hall.id)
    svc.remove_grant(actor=h.hr_head, grant=g)
    assert not has_perm(h.agent, "audit.view_log", entity_id=h.hall.id)
    assert AuditLog.objects.filter(action="grant.removed").exists()


def test_f03_rg03_only_rights_one_holds(h):
    with pytest.raises(PermissionDenied):
        svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="tasks.add_task", position=h.agent_pos)
    # a deny can always be given
    svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="tasks.add_task", position=h.agent_pos, deny=True)
    assert svc.add_grant(actor=h.root, entity_id=h.hall.id, permission="tasks.add_task", position=h.agent_pos)


def test_f03_rg04_rg05_and_validation(h):
    with pytest.raises(PermissionDenied):
        svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="audit.view_log", user=h.hr_head)
    with pytest.raises(PermissionDenied):
        svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="audit.view_log", position=h.hr_head_pos)
    with pytest.raises(ValidationError):
        svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="audit.view_log", user=h.agent, scope="unit")
    with pytest.raises(ValidationError):
        svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="nope.nope", position=h.agent_pos)
    with pytest.raises(ValidationError):
        svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="audit.view_log",
                      position=h.other_unit.positions.first())
    g = svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="audit.view_log", user=h.agent)
    assert g.entity_id == h.hall.id
    with pytest.raises(ValidationError):
        svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="audit.view_log", user=h.agent)


def test_f04_effective_rights(h):
    Grant.objects.create(position=h.agent_pos, permission="tasks.add_task")
    eff = svc.effective(actor=h.hr_head, user=h.agent, entity_id=h.hall.id)
    assert [p["permission"] for p in eff["permissions"] if p["allowed"]] == ["tasks.add_task"]
    assert eff["positions"][0]["title"] == "Agent"
    with pytest.raises(PermissionDenied):
        svc.effective(actor=h.agent, user=h.hr_head, entity_id=h.hall.id)
    assert svc.effective(actor=h.agent, user=h.agent, entity_id=h.hall.id)    # own rights: always


def test_api(h):
    c = api_as(h.hr_head)
    r = c.get(f"/api/v1/users?entity={h.hall.id}")
    assert r.status_code == 200 and {u["username"] for u in r.json()["data"]} == {h.hr_head.username,
                                                                                 h.agent.username}
    assert api_as(h.agent).get(f"/api/v1/users?entity={h.hall.id}").status_code == 403
    r = c.post("/api/v1/users", {"entity_id": h.hall.id, "username": "nkolo", "password": STRONG,
                                 "position_id": h.agent_pos.id}, format="json")
    assert r.status_code == 201
    uid = r.json()["id"]
    assert c.get(f"/api/v1/users/{uid}?entity={h.hall.id}").json()["rights"]["positions"]
    assert c.post(f"/api/v1/users/{uid}/deactivate?entity={h.hall.id}").json()["is_active"] is False
    assert c.get(f"/api/v1/users/{h.outsider.id}?entity={h.hall.id}").status_code == 404
    r = c.post("/api/v1/grants", {"entity_id": h.hall.id, "permission": "audit.view_log",
                                  "position_id": h.agent_pos.id}, format="json")
    assert r.status_code == 201
    assert c.delete(f"/api/v1/grants/{r.json()['id']}").status_code == 204
    assert api_as(UserFactory()).get("/api/v1/permissions").status_code == 200
    assert api_as(h.root).get("/api/v1/users?unassigned=true").json()["data"][0]["username"] == "root"
    assert c.get("/api/v1/users?unassigned=true").status_code == 403
