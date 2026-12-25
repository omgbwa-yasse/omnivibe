"""Module 6 — append-only journal (RG01), reading rights (RG02, RG03), sign-ins (F02), purge (F04), API."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from modules.audit import services as svc
from modules.audit.models import LoginEvent
from omni.core import audit
from omni.core.models import AppendOnly, AuditLog
from omni.core.permissions import PermissionDenied
from omni.testing_core import api_as, build_hall


@pytest.fixture
def h(db):
    h = build_hall()
    h.line = audit.log(actor=h.hr_head, action="test.done", obj=h.hall, data={"x": 1})
    h.other_line = audit.log(actor=h.outsider, action="test.done", obj=h.other)
    return h


def test_rg01_append_only(h):
    h.line.action = "changed"
    with pytest.raises(AppendOnly):
        h.line.save()
    with pytest.raises(AppendOnly):
        h.line.delete()
    with pytest.raises(AppendOnly):
        AuditLog.objects.all().delete()
    with pytest.raises(AppendOnly):
        AuditLog.objects.update(action="x")


def test_rg02_reading_is_scoped(h):
    assert set(svc.actions(actor=h.hr_head, entity_id=h.hall.id)) >= {h.line}
    assert h.other_line not in svc.actions(actor=h.hr_head, entity_id=h.hall.id)
    with pytest.raises(PermissionDenied):
        svc.actions(actor=h.agent, entity_id=h.hall.id)
    with pytest.raises(PermissionDenied):
        svc.actions(actor=h.hr_head, entity_id=None)          # installation-wide: administrators only
    assert svc.actions(actor=h.root, entity_id=None).count() >= 2


def test_f01_filters_and_csv(h):
    qs = svc.actions(actor=h.hr_head, entity_id=h.hall.id, params={"action": "test.", "actor": str(h.hr_head.pk)})
    assert list(qs) == [h.line]
    text = svc.to_csv(qs)
    assert text.startswith("\ufeffat;actor") and "test.done" in text


def test_f02_sign_ins_are_recorded(db):
    c = APIClient()
    from omni.testing import UserFactory
    u = UserFactory(username="kotto")
    u.set_password("pass")
    u.save()
    assert c.post("/api/v1/auth/login", {"username": "kotto", "password": "bad"}, format="json").status_code == 422
    assert c.post("/api/v1/auth/login", {"username": "kotto", "password": "pass"}, format="json").status_code == 200
    assert list(LoginEvent.objects.filter(username="kotto").values_list("outcome", flat=True)) == ["success",
                                                                                                    "failure"]


def test_rg03_sign_ins_scoped(h):
    svc.record_login(username=h.agent.username, user=h.agent, outcome="success")
    svc.record_login(username=h.outsider.username, user=h.outsider, outcome="success")
    seen = {e.username for e in svc.logins(actor=h.hr_head, entity_id=h.hall.id)}
    assert h.agent.username in seen and h.outsider.username not in seen
    with pytest.raises(PermissionDenied):
        svc.logins(actor=h.agent, entity_id=h.hall.id)


def test_f04_purge_respects_retention(h):
    old = timezone.now() + dt.timedelta(days=3651)
    LoginEvent.objects.create(username="x", outcome="failure")
    assert svc.purge(now=timezone.now()) == (0, 0)
    deleted, logins = svc.purge(now=old)
    assert deleted >= 2 and logins == 1
    call_command("audit_purge")


def test_api(h):
    c = api_as(h.hr_head)
    r = c.get(f"/api/v1/audit/logs?entity={h.hall.id}")
    assert r.status_code == 200 and r.json()["total"] >= 1 and "audit.view_log" in r.json()["can"]
    assert c.get(f"/api/v1/audit/logs.csv?entity={h.hall.id}")["Content-Type"].startswith("text/csv")
    assert c.get(f"/api/v1/audit/logins?entity={h.hall.id}").status_code == 200
    assert api_as(h.agent).get(f"/api/v1/audit/logs?entity={h.hall.id}").status_code == 403
    assert c.get(f"/api/v1/audit/logs?entity={h.hall.id}&from=bad").status_code == 422
