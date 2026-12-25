"""Module 2 — edge cases of accounts and rights, and the API routes not covered elsewhere."""
from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError

from modules.users import services as svc
from omni.core.models import AuditLog, Grant
from omni.core.permissions import PermissionDenied
from omni.testing import UserFactory
from omni.testing_core import api_as, build_hall

STRONG = "Douala-2026-Secret"


@pytest.fixture
def h(db):
    return build_hall()


def test_f01_rg01_blank_username_and_foreign_position(h):
    with pytest.raises(ValidationError):
        svc.create_user(actor=h.hr_head, entity_id=h.hall.id, username="   ", password=STRONG)
    with pytest.raises(ValidationError):
        svc.create_user(actor=h.hr_head, entity_id=h.hall.id, username="mbarga", password=STRONG,
                        position=h.other_unit.positions.first() or _other_position(h))


def _other_position(h):
    from omni.testing import PositionFactory
    return PositionFactory(unit=h.other_unit, title="Agent Yaoundé")


def test_f01_update_profile_logs_changes_only(h):
    svc.update_profile(actor=h.hr_head, user=h.agent, entity_id=h.hall.id, first_name=" Awa ", is_staff=True)
    h.agent.refresh_from_db()
    assert h.agent.first_name == "Awa" and not h.agent.is_staff
    assert AuditLog.objects.filter(action="user.updated").count() == 1
    svc.update_profile(actor=h.hr_head, user=h.agent, entity_id=h.hall.id, first_name="Awa")
    assert AuditLog.objects.filter(action="user.updated").count() == 1


def test_f01_rg02_outside_entity_refused(h):
    with pytest.raises(PermissionDenied):
        svc.deactivate_user(actor=h.hr_head, user=h.outsider, entity_id=h.hall.id)


def test_f03_grant_rules(h):
    with pytest.raises(ValidationError):
        svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="users.view_users")       # no target
    with pytest.raises(ValidationError):
        svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="nope.nope", user=h.agent)
    with pytest.raises(ValidationError):
        svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="users.view_users", user=h.agent,
                      scope=Grant.Scope.UNIT)                                                       # RG05
    with pytest.raises(PermissionDenied):
        svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="users.view_users", user=h.hr_head)
    with pytest.raises(PermissionDenied):
        svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="users.view_users",
                      position=h.hr_head_pos)                                                       # RG04
    with pytest.raises(ValidationError):
        svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="users.view_users",
                      position=_other_position(h))
    import datetime as dt
    with pytest.raises(ValidationError):
        svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="users.view_users", user=h.agent,
                      valid_from=dt.date(2026, 5, 1), valid_until=dt.date(2026, 4, 1))
    svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="users.view_users", user=h.agent)
    with pytest.raises(ValidationError):
        svc.add_grant(actor=h.hr_head, entity_id=h.hall.id, permission="users.view_users", user=h.agent)


def test_f03_remove_grant_rules(h):
    g = Grant.objects.create(user=h.hr_head, entity_id=h.hall.id, permission="tasks.view")
    with pytest.raises(PermissionDenied):
        svc.remove_grant(actor=h.hr_head, grant=g)                                                # own grant
    g2 = Grant.objects.create(user=h.agent, entity_id=h.hall.id, permission="accounting.post_entries")
    with pytest.raises(PermissionDenied):
        svc.remove_grant(actor=h.hr_head, grant=g2)                                               # RG03
    deny = Grant.objects.create(user=h.agent, entity_id=h.hall.id, permission="tasks.view", deny=True)
    svc.remove_grant(actor=h.hr_head, grant=deny)
    assert not Grant.objects.filter(pk=deny.pk).exists()


# ---- API --------------------------------------------------------------------------------------

def test_api_users_filters_and_actions(h):
    c = api_as(h.hr_head)
    r = c.get(f"/api/v1/users?entity={h.hall.id}&q={h.agent.username}&active=true")
    assert r.status_code == 200 and [u["id"] for u in r.json()["data"]] == [h.agent.id]
    assert c.get(f"/api/v1/users?entity={h.hall.id}&limit=abc").status_code == 422
    r = c.patch(f"/api/v1/users/{h.agent.id}?entity={h.hall.id}", {"last_name": "Ngo"}, format="json")
    assert r.status_code == 200 and r.json()["last_name"] == "Ngo"
    assert c.get(f"/api/v1/users/{h.outsider.id}?entity={h.hall.id}").status_code == 404
    r = c.post(f"/api/v1/users/{h.agent.id}/password?entity={h.hall.id}", {"password": STRONG}, format="json")
    assert r.status_code == 200
    assert c.post(f"/api/v1/users/{h.agent.id}/reactivate?entity={h.hall.id}").status_code == 200


def test_api_grants_filters(h):
    c = api_as(h.hr_head)
    r = c.post(f"/api/v1/grants?entity={h.hall.id}", {"permission": "users.view_users", "user_id": h.agent.id},
               format="json")
    assert r.status_code == 201
    data = c.get(f"/api/v1/grants?entity={h.hall.id}&user={h.agent.id}").json()["data"]
    assert [g["permission"] for g in data] == ["users.view_users"]
    assert c.get(f"/api/v1/grants?entity={h.hall.id}&position={h.agent_pos.id}").json()["data"] == []
    assert len(UserFactory._meta.model.objects.filter(pk=h.agent.id)) == 1
