"""Calendar sync: demo two-way (create, change, cancel both sides, no echo), Google (mocked), OAuth, ICS feed."""
from __future__ import annotations

import datetime as dt
from unittest import mock

import pytest
from django.core import signing
from django.test import Client

from addons.calendar_sync import services as s
from addons.calendar_sync.models import CalendarLink, DemoExternalEvent, EventLink
from modules.calendar.models import Event
from modules.calendar.services import calendar as cal
from modules.calendar.tests.conftest import api_as, at, english, hall  # noqa: F401
from omni.core import secrets
from omni.core.settings import set_setting

pytestmark = pytest.mark.django_db


def test_demo_two_way_without_echo(hall):  # noqa: F811
    s.connect(hall.sg, hall.entity.pk)
    ev = hall.make(title="Conseil municipal")
    out = s.sync_mine(hall.sg, hall.entity.pk)
    assert out == {"received": 0, "sent": 1}
    ext = DemoExternalEvent.objects.get()
    assert ext.title == "Conseil municipal"
    assert s.sync_mine(hall.sg, hall.entity.pk) == {"received": 0, "sent": 0}       # nothing bounces back
    s.demo_add(hall.sg, hall.entity.pk, {"title": "Dentiste", "in_days": 2, "hour": 15})
    assert s.sync_mine(hall.sg, hall.entity.pk) == {"received": 1, "sent": 0}
    dentist = Event.objects.get(title="Dentiste")
    assert dentist.calendar.owner_user == hall.sg
    cal.update_event(actor=hall.sg, event=ev, changes={"title": "Conseil municipal (salle B)"})
    s.sync_mine(hall.sg, hall.entity.pk)
    ext.refresh_from_db()
    assert ext.title == "Conseil municipal (salle B)" and ext.version == 2
    s.demo_add(hall.sg, hall.entity.pk, {"cancel": DemoExternalEvent.objects.get(title="Dentiste").pk})
    s.sync_mine(hall.sg, hall.entity.pk)
    dentist.refresh_from_db()
    assert dentist.status == "cancelled"
    cal.cancel_event(actor=hall.sg, event=ev, reason="Reporté")
    s.sync_mine(hall.sg, hall.entity.pk)
    ext.refresh_from_db()
    assert ext.cancelled


def test_google_sync_with_tokens_encrypted(hall, monkeypatch):  # noqa: F811
    monkeypatch.setenv("OMNI_GOOGLE_CLIENT_ID", "cid")
    monkeypatch.setenv("OMNI_GOOGLE_CLIENT_SECRET", "csecret")
    set_setting("calendar_sync", "provider", "google", actor=hall.root, target_id=hall.entity.pk)
    start = s.connect(hall.sg, hall.entity.pk)
    assert start["url"].startswith("https://accounts.google.com/") and "client_id=cid" in start["url"]
    state = start["url"].split("state=")[1].split("&")[0]
    from urllib.parse import unquote
    tok = mock.Mock(status_code=200, json=lambda: {"access_token": "at-1", "refresh_token": "rt-1", "expires_in": 3600})
    with mock.patch("addons.calendar_sync.providers.requests.post", return_value=tok):
        link = s.oauth_callback("google", "code-1", unquote(state))
    assert link.active and "at-1" not in link.credentials and secrets.decrypt_json(link.credentials)["refresh_token"] == "rt-1"  # noqa: E501
    hall.make(title="Visite de chantier")
    start_dt = at(3, 9).astimezone(dt.UTC).isoformat()
    end_dt = at(3, 10).astimezone(dt.UTC).isoformat()
    sent = []

    def req(method, url, **kw):
        sent.append((method, kw.get("params", {}).get("syncToken")))
        assert kw["headers"]["Authorization"] == "Bearer at-1"
        if method == "GET":
            return mock.Mock(status_code=200, json=lambda: {"nextSyncToken": "st-1", "items": [
                {"id": "g1", "etag": "e1", "status": "confirmed", "summary": "Rendez-vous banque",
                 "start": {"dateTime": start_dt}, "end": {"dateTime": end_dt}}]})
        return mock.Mock(status_code=200, json=lambda: {"id": "g2", "etag": "e2"})
    with mock.patch("addons.calendar_sync.providers.requests.request", req):
        assert s.sync_mine(hall.sg, hall.entity.pk) == {"received": 1, "sent": 1}
        with mock.patch("addons.calendar_sync.providers.requests.request", req):
            s.sync_mine(hall.sg, hall.entity.pk)
    assert sent[-1] == ("GET", "st-1") and EventLink.objects.count() == 2
    assert Event.objects.filter(title="Rendez-vous banque").exists()


def test_oauth_callback_refuses_a_forged_state(hall):  # noqa: F811
    r = Client().get("/api/v1/calendar_sync/oauth/google/callback?code=x&state=forged")
    assert r.status_code == 302 and "error=autorisation" in r["Location"]
    bad = signing.dumps({"link": 999}, salt="other")
    r = Client().get(f"/api/v1/calendar_sync/oauth/google/callback?code=x&state={bad}")
    assert "error=" in r["Location"] and not CalendarLink.objects.filter(active=True).exists()


def test_ics_feed_and_rights(hall):  # noqa: F811
    hall.make(title="Comité de direction")
    f = s.feed_of(hall.sg, hall.entity.pk)
    r = Client().get(f"/api/v1/calendar_sync/feed/{f.token}.ics")
    assert r.status_code == 200 and b"Comit" in r.content and b"BEGIN:VCALENDAR" in r.content
    old = f.token
    s.new_feed(hall.sg, hall.entity.pk)
    assert Client().get(f"/api/v1/calendar_sync/feed/{old}.ics").status_code == 404
    assert api_as(hall.reader).post("/api/v1/calendar_sync/connect", {"entity": hall.entity.pk},
                                    format="json").status_code == 403
    assert api_as(hall.sg).get(f"/api/v1/calendar_sync/overview?entity={hall.entity.pk}").status_code == 200
