"""Terminals: ZKTeco ADMS handshake and logs, Hikvision events, file import, badges, duplicates, rights."""
# ruff: noqa: F811
from __future__ import annotations

import datetime as dt
import json

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.utils import timezone

from addons.attendance_biometric import services as s
from addons.attendance_biometric.models import BadgeLink, Device, DeviceLog
from modules.attendance.models import Punch
from modules.attendance.tests.conftest import company  # noqa: F401
from omni.core.settings import set_setting

pytestmark = pytest.mark.django_db
DAY = (timezone.localdate() - dt.timedelta(days=1)).isoformat()


@pytest.fixture
def t(company):
    company.zk = Device.objects.create(entity_id=company.hq.pk, name="Entrée", brand="zkteco", serial="CQZ7232060")
    company.hik = Device.objects.create(entity_id=company.hq.pk, name="Visage", brand="hikvision")
    BadgeLink.objects.create(entity_id=company.hq.pk, pin="12", employee=company.alice)
    return company


def test_zkteco_handshake_and_attlog_push(t):
    c = Client()
    r = c.get("/api/v1/attendance_biometric/iclock/cdata", {"SN": "CQZ7232060", "options": "all"})
    assert r.status_code == 200 and r.content.decode().startswith("GET OPTION FROM: CQZ7232060")
    body = f"12\t{DAY} 08:01:00\t0\t1\t0\t0\n12\t{DAY} 17:30:12\t1\t1\t0\t0\n99\t{DAY} 08:05:00\t0\t1\n"
    r = c.post("/api/v1/attendance_biometric/iclock/cdata?SN=CQZ7232060&table=ATTLOG&Stamp=1", body,
               content_type="text/plain")
    assert r.content == b"OK: 3"
    punches = Punch.objects.filter(employee=t.alice, source="device").order_by("at")
    assert [p.direction for p in punches] == ["in", "out"]
    assert DeviceLog.objects.get(pin="99").status == "unknown"
    c.post("/api/v1/attendance_biometric/iclock/cdata?SN=CQZ7232060&table=ATTLOG", body, content_type="text/plain")
    assert Punch.objects.filter(employee=t.alice, source="device").count() == 2          # resent: kept once
    assert c.get("/api/v1/attendance_biometric/iclock/cdata", {"SN": "NOPE"}).status_code == 404
    assert c.get("/api/v1/attendance_biometric/iclock/getrequest", {"SN": "CQZ7232060"}).content == b"OK"


def test_hikvision_event_and_employee_number(t):
    c = Client()
    t.bob.number = "B-77"
    t.bob.save(update_fields=["number"])
    ev = {"eventType": "AccessControllerEvent", "dateTime": f"{DAY}T07:55:00+01:00",
          "AccessControllerEvent": {"employeeNoString": "B-77", "majorEventType": 5, "subEventType": 75}}
    r = c.post(f"/api/v1/attendance_biometric/hikvision/{t.hik.token}", {"event_log": json.dumps(ev)})
    assert r.json() == {"status": "ok"} and Punch.objects.filter(employee=t.bob, source="device").count() == 1
    beat = {"eventType": "heartBeat", "dateTime": f"{DAY}T08:00:00+01:00"}
    assert c.post(f"/api/v1/attendance_biometric/hikvision/{t.hik.token}", json.dumps(beat),
                  content_type="application/json").json() == {"ignored": True}
    assert c.post("/api/v1/attendance_biometric/hikvision/nope", "{}", content_type="application/json") \
        .status_code == 404


def test_file_import_device_direction_and_refusals(t):
    set_setting("attendance_biometric", "direction", "device", actor=t.manager, target_id=t.hq.pk)
    f = SimpleUploadedFile("attlog.dat", f"12;{DAY} 12:00;1\nligne illisible\n".encode())
    r = s.import_file(t.manager, t.hq.pk, t.zk.pk, f)
    assert r == {"lines": 1, "ok": 1} and Punch.objects.get(employee=t.alice, source="device").direction == "out"
    no_contract = t.person("SANS", "Contrat")
    BadgeLink.objects.create(entity_id=t.hq.pk, pin="55", employee=no_contract)
    log = s.record(t.zk, "55", dt.datetime.fromisoformat(f"{DAY} 08:00"))
    assert log.status == "refused" and log.detail


def test_screen_rights_and_badges(t):
    s.link_badge(t.manager, t.hq.pk, {"pin": "13", "employee": str(t.carol.pk)})
    assert s.employee_of(t.hq.pk, "13") == t.carol
    ov = s.overview(t.manager, t.hq.pk)
    assert len(ov["devices"]) == 2 and ov["devices"][0]["push"]
    with pytest.raises(Exception):  # noqa: B017 - omni PermissionDenied
        s.save_device(t.outsider, t.hq.pk, {"name": "X", "brand": "file"})
    log = s.simulate(t.manager, t.hq.pk, t.zk.pk, "13")
    assert log.status in ("ok", "refused")
