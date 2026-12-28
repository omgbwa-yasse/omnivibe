"""Module 3 — modules switched on per entity, enforced by the permission engine."""
from __future__ import annotations

import json

import pytest
from django.core.exceptions import ValidationError
from django.test import Client
from rest_framework.test import APIClient

from modules.contacts import permissions as KP
from modules.contacts.models import Contact
from modules.contacts.services.contact import create_contact
from omni import search
from omni.core.activation import is_enabled, set_enabled_modules
from omni.core.models import Assignment, AuditLog, Grant
from omni.core.permissions import PermissionDenied, filter_queryset, has_perm, permissions_in
from omni.testing import EntityFactory, PositionFactory, UnitFactory, UserFactory, holder


@pytest.fixture
def two(db):
    on, off = EntityFactory(name="On"), EntityFactory(name="Off")
    user = holder(PositionFactory(unit=UnitFactory(entity=on)), KP.VIEW, KP.ADD)
    pos_off = PositionFactory(unit=UnitFactory(entity=off))
    for p in (KP.VIEW, KP.ADD):
        Grant.objects.create(position=pos_off, permission=p)
    Assignment.objects.create(user=user, position=pos_off)
    root = UserFactory(is_superuser=True)
    return type("T", (), dict(on=on, off=off, user=user, root=root))


def test_empty_list_means_everything(two):
    assert is_enabled("contacts", two.on.pk) and has_perm(two.user, KP.ADD, entity_id=two.off.pk)


def test_switched_off_module_refuses_every_right_even_for_superusers(two):
    create_contact(actor=two.user, entity_id=two.off.pk, kind="company", name="Zébulon-Avant")
    set_enabled_modules(actor=two.root, entity=two.off, modules=["tasks"])
    assert not has_perm(two.user, KP.VIEW, entity_id=two.off.pk)
    assert not has_perm(two.root, KP.VIEW, entity_id=two.off.pk)
    assert has_perm(two.user, KP.VIEW, entity_id=two.on.pk)
    with pytest.raises(PermissionDenied):
        create_contact(actor=two.user, entity_id=two.off.pk, kind="company", name="Après")
    assert filter_queryset(Contact.objects.all(), two.user, KP.VIEW).count() == 0
    assert filter_queryset(Contact.objects.all(), two.root, KP.VIEW).count() == 0
    assert permissions_in(two.user, two.off.pk, [KP.VIEW, "tasks.view_task"]) == []
    assert search.search(user=two.root, query="Zébulon-Avant") == {}
    assert is_enabled("notifications", two.off.pk)                 # core: always on


def test_dependencies_are_added_and_unknown_refused(two):
    set_enabled_modules(actor=two.root, entity=two.off, modules=["correspondence"])
    two.off.refresh_from_db()
    assert {"correspondence", "contacts"} <= set(two.off.enabled_modules)
    assert AuditLog.objects.filter(action="entity.modules_changed", object_id=str(two.off.pk)).exists()
    with pytest.raises(ValidationError):
        set_enabled_modules(actor=two.root, entity=two.off, modules=["nope"])
    with pytest.raises(ValidationError):
        set_enabled_modules(actor=two.root, entity=two.off, modules=["notifications"])   # core: not optional
    with pytest.raises(PermissionDenied):
        set_enabled_modules(actor=two.user, entity=two.off, modules=["contacts"])


def test_api(two):
    from rest_framework.authtoken.models import Token
    c = Client(HTTP_AUTHORIZATION=f"Token {Token.objects.create(user=two.root).key}")
    r = c.patch(f"/api/v1/entities/{two.off.pk}", json.dumps({"enabled_modules": ["tasks"]}),
                content_type="application/json")
    assert r.status_code == 200 and r.json()["enabled_modules"] == ["tasks"]
    mods = {m["name"]: m["enabled"] for m in c.get(f"/api/v1/modules?entity={two.off.pk}").json()["data"]}
    assert mods["tasks"] and not mods["contacts"] and mods["notifications"]
    assert c.patch(f"/api/v1/entities/{two.off.pk}", json.dumps({"enabled_modules": ["zzz"]}),
                   content_type="application/json").status_code == 422
    u = Client(HTTP_AUTHORIZATION=f"Token {Token.objects.create(user=two.user).key}")
    assert u.patch(f"/api/v1/entities/{two.off.pk}", json.dumps({"enabled_modules": []}),
                   content_type="application/json").status_code == 403
    api = APIClient()
    api.force_authenticate(two.user)
    assert api.post("/api/v1/contacts", {"entity_id": two.off.pk, "kind": "company", "name": "X"},
                    format="json").status_code == 403


def test_own_tasks_and_own_calendar_follow_the_switch(two):
    import datetime as dt

    from django.utils import timezone

    from modules.calendar.selectors import visible_events
    from modules.calendar.services import calendar as cal
    from modules.tasks.selectors import allowed_actions, visible_tasks
    from modules.tasks.services import task as tasks
    from omni.core.models import Grant
    for p in ("tasks.add_task", "calendar.view_event", "calendar.add_event"):
        Grant.objects.create(user=two.user, entity=two.off, permission=p)
    mine = tasks.create_task(actor=two.user, entity_id=two.off.pk, title="La mienne")
    start = timezone.now() + dt.timedelta(days=1)
    cal.create_event(actor=two.user, entity_id=two.off.pk, title="Mon rendez-vous", start=start,
                     end=start + dt.timedelta(hours=1))
    assert visible_tasks(two.user).filter(pk=mine.pk).exists()
    set_enabled_modules(actor=two.root, entity=two.off, modules=["contacts"])
    assert not visible_tasks(two.user).filter(pk=mine.pk).exists()          # own task hidden too
    assert allowed_actions(two.user, mine) == []
    with pytest.raises(PermissionDenied):
        tasks.cancel_task(actor=two.user, task=mine, reason="x")
    with pytest.raises(PermissionDenied):
        tasks.create_task(actor=None, system=True, entity_id=two.off.pk, title="Add-on")
    assert visible_events(two.user, two.off.pk).count() == 0
    with pytest.raises(PermissionDenied):
        cal.create_event(actor=two.user, entity_id=two.off.pk, title="x", start=start,
                         end=start + dt.timedelta(hours=1))
