"""Module 2 — F05 access profiles per application (Administrator, Manager, Reader, custom) given to positions."""
from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError

from modules.users import profiles as prof
from modules.users.models import AccessProfile, ProfileAssignment
from modules.users.services import effective
from omni.core.models import Grant
from omni.core.permissions import PermissionDenied, has_perm
from omni.testing_core import api_as, build_hall

pytestmark = pytest.mark.django_db


@pytest.fixture
def h(db):
    return build_hall()


def _std(h, module="tasks"):
    prof.ensure_defaults(h.hall.id, [module])
    return {p.level: p for p in AccessProfile.objects.filter(entity=h.hall, module=module, is_system=True)}


def test_rg06_standard_profiles_from_the_manifest(h):
    std = _std(h)
    assert set(std) == {"admin", "manager", "reader"}
    admin, reader = set(std["admin"].permissions), set(std["reader"].permissions)
    assert reader and reader <= admin and all(p.startswith("tasks.") for p in admin)
    assert all(p.split(".", 1)[1].startswith("view") for p in reader)
    prof.ensure_defaults(h.hall.id, ["tasks"])                        # idempotent, never overwrites
    assert AccessProfile.objects.filter(entity=h.hall, module="tasks").count() == 3
    with pytest.raises(ValidationError):
        prof.delete_profile(actor=h.root, profile=std["admin"])


def test_assign_gives_grants_and_follows_the_profile(h):
    reader = _std(h)["reader"]
    a = prof.assign(actor=h.root, position=h.agent_pos, profile=reader)
    perm = reader.permissions[0]
    assert has_perm(h.agent, perm, entity_id=h.hall.id)
    hand = Grant.objects.create(position=h.agent_pos, permission="tasks.view_task", scope="entity")
    custom = prof.create_profile(actor=h.root, entity_id=h.hall.id, module="tasks", label="Suivi",
                                 permissions=[perm])
    prof.update_profile(actor=h.root, profile=reader, permissions=[])
    assert not a.grants.exists() and Grant.objects.filter(pk=hand.pk).exists()     # hand grants untouched
    prof.update_profile(actor=h.root, profile=reader, permissions=[perm])
    assert a.grants.count() == 1
    prof.assign(actor=h.root, position=h.agent_pos, profile=custom, scope="unit")  # one profile per app
    assert list(ProfileAssignment.objects.filter(position=h.agent_pos).values_list("profile", flat=True)) == [
        custom.pk]
    assert Grant.objects.filter(position=h.agent_pos, scope="unit", profile_link__isnull=False).count() == 1
    prof.unassign(actor=h.root, assignment=ProfileAssignment.objects.get(position=h.agent_pos))
    assert not Grant.objects.filter(position=h.agent_pos, profile_link__isnull=False).exists()


def test_rg07_rights_of_the_app_only_and_rg03_rg04(h):
    with pytest.raises(ValidationError):
        prof.create_profile(actor=h.root, entity_id=h.hall.id, module="tasks", label="X",
                            permissions=["users.manage_grants"])
    admin = _std(h)["admin"]
    with pytest.raises(PermissionDenied):                              # agent cannot give rights at all
        prof.assign(actor=h.agent, position=h.hr_head_pos, profile=admin)
    with pytest.raises(PermissionDenied):                              # never to one's own position
        prof.assign(actor=h.hr_head, position=h.hr_head_pos, profile=_std(h, "users")["reader"])


def test_api_lists_apps_profiles_and_assignments(h):
    c = api_as(h.root)
    data = c.get("/api/v1/access-profiles", {"entity": h.hall.id}).json()["data"]
    tasks = next(m for m in data if m["module"] == "tasks")
    assert [p["level"] for p in tasks["profiles"]] == ["admin", "manager", "reader"] and tasks["rights"]
    reader = tasks["profiles"][2]
    r = c.post("/api/v1/profile-assignments", {"position_id": h.agent_pos.pk, "profile_id": reader["id"]},
               format="json")
    assert r.status_code == 201
    rows = c.get("/api/v1/profile-assignments", {"entity": h.hall.id}).json()["data"]
    assert rows[0]["profile"]["label"] == "Lecteur"
    grants = c.get("/api/v1/grants", {"entity": h.hall.id, "position": h.agent_pos.pk}).json()["data"]
    assert any(g["profile"] == {"module": "tasks", "profile": "Lecteur"} for g in grants)
    r = c.patch(f"/api/v1/access-profiles/{reader['id']}", {"permissions": ["users.manage_grants"]}, format="json")
    assert r.status_code == 422



def test_effective_rights_name_their_origin(h):
    """F04 — each right given by a profile names the app and the profile."""
    prof.assign(actor=h.root, position=h.agent_pos, profile=_std(h)["reader"])
    rows = [r for r in effective(actor=h.root, user=h.agent, entity_id=h.hall.id)["permissions"]
            if r["permission"].startswith("tasks.")]
    assert rows and all({"module": "tasks", "profile": "Lecteur"} in r["origins"] for r in rows)
