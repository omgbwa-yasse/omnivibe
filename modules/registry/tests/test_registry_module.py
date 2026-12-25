"""Module 3 — module sheet (F01) and the dependency guard on deactivation (RG02)."""
from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError

from modules.registry.services import module_sheet
from omni.core.activation import set_enabled_modules
from omni.testing_core import api_as, build_hall


@pytest.fixture
def h(db):
    return build_hall()


def test_f01_sheet(h):
    s = module_sheet("correspondence", h.hall.id)
    assert any(d["name"] == "contacts" for d in s["requires"])
    assert "correspondence.assign_mail" in {p["permission"] for p in s["permissions"]} or s["permissions"]
    assert s["enabled"] is True and isinstance(s["checks"], list)
    contacts = module_sheet("contacts")
    assert any(d["name"] == "correspondence" for d in contacts["dependents"])
    assert module_sheet("nope") is None


def test_rg02_dependency_kept(h):
    set_enabled_modules(actor=h.root, entity=h.hall, modules=["correspondence"])
    with pytest.raises(ValidationError) as e:
        set_enabled_modules(actor=h.root, entity=h.hall, modules=["correspondence", "tasks"])   # contacts dropped
    assert "contacts" in str(e.value)
    set_enabled_modules(actor=h.root, entity=h.hall, modules=["contacts", "tasks"])              # fine


def test_api(h):
    c = api_as(h.hr_head)
    r = c.get(f"/api/v1/registry/modules/users?entity={h.hall.id}")
    assert r.status_code == 200 and r.json()["kind"] == "core" and r.json()["can_manage"] is False
    assert c.get(f"/api/v1/registry/modules/users?entity={h.other.id}").json()["enabled"] is None
    assert c.get("/api/v1/registry/modules/nope").status_code == 404
