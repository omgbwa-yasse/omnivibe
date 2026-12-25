"""API: codes, validation, time zone, masking (RG13), isolation, actions, ics, reports, N+1."""
from __future__ import annotations

import datetime as dt

from django.db import connection
from django.test.utils import CaptureQueriesContext

from modules.calendar.models import Event
from modules.calendar.services import calendar as svc
from omni.core import settings as st

from .conftest import api_as, at


def test_create_reads_wall_time_of_entity_and_returns_offset(hall):
    c = api_as(hall.sg)
    day = (at(1)).date().isoformat()
    r = c.post("/api/v1/calendar/events", {"entity_id": hall.entity.pk, "title": "Comité", "start": f"{day}T09:00",
                                           "end": f"{day}T10:00", "participants": [hall.agent.pk]}, format="json")
    assert r.status_code == 201, r.json()
    body = r.json()
    assert body["start"] == f"{day}T09:00:00+01:00" and body["allowed_actions"] == ["update", "cancel"]
    assert Event.objects.get(pk=body["id"]).start.astimezone(dt.UTC).hour == 8
    assert [p["name"] for p in body["participants"]] == [hall.agent.get_full_name() or hall.agent.username]


def test_validation_errors_are_422(hall):
    c = api_as(hall.sg)
    day = at(1).date().isoformat()
    r = c.post("/api/v1/calendar/events", {"entity_id": hall.entity.pk, "title": "X", "start": f"{day}T10:00",
                                           "end": f"{day}T09:00"}, format="json")
    assert r.status_code == 422 and "end" in r.json()["errors"]
    r = c.post("/api/v1/calendar/events", {"entity_id": hall.entity.pk, "title": "X", "start": "demain",
                                           "end": "x"}, format="json")
    assert r.status_code == 422
    assert c.post("/api/v1/calendar/events", {"entity_id": hall.other.pk, "title": "X"},
                  format="json").status_code == 404


def test_list_range_and_private_masking(hall):
    hall.make(actor=hall.mayor, title="Rendez-vous médical", visibility="private", location="Clinique")
    hall.make(title="Réunion publique")
    r = api_as(hall.clerk).get(f"/api/v1/calendar/events?entity={hall.entity.pk}&start={at(0).date()}"
                               f"&end={at(3).date()}")
    rows = {e["title"]: e for e in r.json()}
    assert "Rendez-vous médical" not in rows and rows["Busy"]["masked"] and rows["Busy"]["location"] == ""
    detail = api_as(hall.clerk).get(f"/api/v1/calendar/events/{rows['Busy']['id']}").json()
    assert detail["title"] == "Busy" and detail["participants"] == [] and detail["description"] == ""
    assert api_as(hall.clerk).get(f"/api/v1/calendar/events/{rows['Busy']['id']}/history").json() == []
    mine = api_as(hall.mayor).get(f"/api/v1/calendar/events/{rows['Busy']['id']}").json()
    assert mine["title"] == "Rendez-vous médical"


def test_isolation_between_entities(hall):
    ev = hall.make()
    assert api_as(hall.outsider).get(f"/api/v1/calendar/events/{ev.pk}").status_code == 404
    assert api_as(hall.outsider).get(f"/api/v1/calendar/events?entity={hall.entity.pk}").status_code == 404


def test_transitions_through_api(hall):
    ev = hall.make(participants=[hall.agent.pk], tentative=True)
    agent = api_as(hall.agent)
    r = agent.post(f"/api/v1/calendar/events/{ev.pk}/answer", {"response": "accepted"}, format="json")
    assert r.status_code == 200 and r.json()["my_response"] == "accepted"
    assert agent.post(f"/api/v1/calendar/events/{ev.pk}/cancel", {"reason": "x"}, format="json").status_code == 403
    sg = api_as(hall.sg)
    assert sg.post(f"/api/v1/calendar/events/{ev.pk}/confirm").json()["status"] == "confirmed"
    r = sg.patch(f"/api/v1/calendar/events/{ev.pk}", {"title": "Nouveau titre"}, format="json")
    assert r.json()["title"] == "Nouveau titre"
    r = agent.post(f"/api/v1/calendar/events/{ev.pk}/reminders", {"minutes": [60]}, format="json")
    assert r.json()["my_reminders"] == [60]
    assert sg.post(f"/api/v1/calendar/events/{ev.pk}/cancel", {"reason": ""}, format="json").status_code == 422
    r = sg.post(f"/api/v1/calendar/events/{ev.pk}/cancel", {"reason": "Reporté"}, format="json")
    assert r.json()["status"] == "cancelled" and r.json()["allowed_actions"] == []
    assert sg.post(f"/api/v1/calendar/events/{ev.pk}/cancel", {"reason": "x"}, format="json").status_code == 409
    hist = sg.get(f"/api/v1/calendar/events/{ev.pk}/history").json()
    assert {h["action"] for h in hist} >= {"calendar.event_created", "calendar.event_cancelled"}


def test_conflicts_endpoint(hall):
    hall.make(actor=hall.agent, title="Chantier", start=at(1, 10))
    day = at(1).date().isoformat()
    r = api_as(hall.sg).post("/api/v1/calendar/events/conflicts", {
        "entity_id": hall.entity.pk, "start": f"{day}T10:30", "end": f"{day}T11:30",
        "participants": [hall.agent.pk]}, format="json")
    body = r.json()
    assert body["policy"] == "warn" and [c["title"] for c in body["conflicts"]] == ["Chantier"]


def test_ics_export_and_p12(hall):
    ev = hall.make(title="Conseil, session; budget", location="Salle", participants=[hall.agent.pk])
    r = api_as(hall.sg).get(f"/api/v1/calendar/events/{ev.pk}/ics")
    text = r.content.decode()
    assert r["Content-Type"].startswith("text/calendar") and f"UID:{ev.pk}@omni" in text
    assert "SUMMARY:Conseil\\, session\\; budget" in text and "X-WR-TIMEZONE:Africa/Douala" in text
    assert "PARTSTAT=NEEDS-ACTION" in text and text.endswith("END:VCALENDAR\r\n")
    period = api_as(hall.sg).get(f"/api/v1/calendar/events/export?entity={hall.entity.pk}")
    assert period.status_code == 200 and text.count("BEGIN:VEVENT") == 1
    private = hall.make(actor=hall.mayor, title="Privé", visibility="private")
    assert "SUMMARY:Busy" in api_as(hall.clerk).get(f"/api/v1/calendar/events/{private.pk}/ics").content.decode()
    st.set_setting("calendar", "export.ics_enabled", False, actor=hall.sg, target_id=hall.entity.pk)
    assert api_as(hall.sg).get(f"/api/v1/calendar/events/{ev.pk}/ics").status_code == 422


def test_calendars_endpoints(hall):
    c = api_as(hall.sg)
    rows = c.get(f"/api/v1/calendar/calendars?entity={hall.entity.pk}").json()
    assert [r["kind"] for r in rows] == ["personal"] and rows[0]["can_write"]
    r = c.post("/api/v1/calendar/calendars", {"entity_id": hall.entity.pk, "kind": "unit", "unit_id": hall.tech.pk,
                                              "name": "Technique"}, format="json")
    assert r.status_code == 201
    cid = r.json()["id"]
    assert c.patch(f"/api/v1/calendar/calendars/{cid}", {"color": "#111111"}, format="json").json()["color"] == \
        "#111111"
    assert not c.post(f"/api/v1/calendar/calendars/{cid}/deactivate").json()["is_active"]
    assert c.post(f"/api/v1/calendar/calendars/{cid}/reactivate").json()["is_active"]
    assert api_as(hall.agent).post("/api/v1/calendar/calendars", {
        "entity_id": hall.entity.pk, "kind": "entity", "name": "X"}, format="json").status_code == 403


def test_context_endpoint(hall):
    hall.make(start=dt.datetime.now(dt.UTC) + dt.timedelta(minutes=5), reminders=[15])
    body = api_as(hall.sg).get(f"/api/v1/calendar/calendars/context?entity={hall.entity.pk}").json()
    assert "calendar.add_event" in body["rights"] and len(body["categories"]) == 6
    assert body["settings"]["timezone"] == "Africa/Douala" and body["settings"]["week_start"] == "monday"
    assert len(body["due_reminders"]) == 1
    rid = body["due_reminders"][0]["id"]
    assert api_as(hall.sg).post(f"/api/v1/calendar/reminders/{rid}/acknowledge").status_code == 200
    assert api_as(hall.agent).post(f"/api/v1/calendar/reminders/{rid}/acknowledge").status_code == 403


def test_reports_need_right(hall):
    hall.make()
    assert api_as(hall.agent).get(f"/api/v1/calendar/reports?entity={hall.entity.pk}").status_code == 403
    body = api_as(hall.mayor).get(f"/api/v1/calendar/reports?entity={hall.entity.pk}&start={at(0).date()}").json()
    assert body["activity"][0]["events"] == 1 and "answer_rate" in body["answers"]


def test_list_has_no_n_plus_one(hall):
    for i in range(3):
        hall.make(title=f"E{i}", start=at(1, 8 + i), participants=[hall.agent.pk])
    c = api_as(hall.sg)
    url = f"/api/v1/calendar/events?entity={hall.entity.pk}&start={at(0).date()}&end={at(3).date()}"
    with CaptureQueriesContext(connection) as few:
        c.get(url)
    for i in range(6):
        hall.make(title=f"F{i}", start=at(2, 8 + i), participants=[hall.agent.pk])
    with CaptureQueriesContext(connection) as many:
        assert len(c.get(url).json()) == 9
    assert len(many) <= len(few) + 2


def test_settings_screen_lists_13_parameters(hall):
    rows = api_as(hall.sg).get(f"/api/v1/config/calendar/settings?entity={hall.entity.pk}").json()
    own = [r for r in rows if r.get("module", "calendar") == "calendar" and r.get("section") != "addons"]
    assert [r["code"] for r in own] == [f"P{i:02d}" for i in range(1, 14)]      # add-ons' settings come after
    svc.create_calendar(actor=hall.sg, entity_id=hall.entity.pk, kind="entity", name="Agenda")
    assert api_as(hall.sg).get(f"/api/v1/config/calendar/status?entity={hall.entity.pk}").json()["complete"]
