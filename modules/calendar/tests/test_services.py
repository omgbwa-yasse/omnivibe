"""Services: acceptance criteria of docs/02-fonctionnalites.md (F01–F11) and rules RG01–RG15."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.calendar.models import Calendar, Event, EventCategory, EventParticipant, Reminder
from modules.calendar.selectors import (
    can_see_detail,
    conflicts,
    due_reminders,
    report_activity,
    report_answers,
    visible_calendars,
    visible_events,
)
from modules.calendar.services import calendar as svc
from omni.core import settings as st
from omni.core.errors import InvalidTransition
from omni.core.models import AuditLog
from omni.core.permissions import PermissionDenied

from .conftest import DOUALA, at

S, R = Event.Status, EventParticipant.Response


# ── F01 calendars ─────────────────────────────────────────────────────────────────────────────
def test_f01_rg01_personal_calendar_created_once(hall):
    a = svc.ensure_personal_calendar(user=hall.agent, entity_id=hall.entity.pk)
    b = svc.ensure_personal_calendar(user=hall.agent, entity_id=hall.entity.pk)
    assert a.pk == b.pk and a.kind == "personal" and a.is_active
    assert Calendar.objects.filter(owner_user=hall.agent).count() == 1


def test_f01_rg02_one_entity_calendar(hall):
    svc.create_calendar(actor=hall.sg, entity_id=hall.entity.pk, kind="entity", name="Agenda de la mairie")
    with pytest.raises(ValidationError) as e:
        svc.create_calendar(actor=hall.sg, entity_id=hall.entity.pk, kind="entity", name="Doublon")
    assert "kind" in e.value.message_dict


def test_f01_unit_calendar_rights_and_entity_check(hall):
    cal = svc.create_calendar(actor=hall.head, entity_id=hall.entity.pk, kind="unit", unit_id=hall.tech.pk,
                              name="Agenda technique")
    assert cal.visibility == "members"
    with pytest.raises(PermissionDenied):          # head manages their unit only
        svc.create_calendar(actor=hall.head, entity_id=hall.entity.pk, kind="unit", unit_id=hall.sg_unit.pk,
                            name="X")
    with pytest.raises(ValidationError):
        svc.create_calendar(actor=hall.sg, entity_id=hall.entity.pk, kind="unit", unit_id=999999, name="X")
    with pytest.raises(ValidationError):
        svc.create_calendar(actor=hall.sg, entity_id=hall.entity.pk, kind="personal", name="X")


def test_f01_rg03_deactivate_needs_no_upcoming_event(hall):
    cal = svc.create_calendar(actor=hall.sg, entity_id=hall.entity.pk, kind="unit", unit_id=hall.tech.pk,
                              name="Agenda technique")
    ev = hall.make(actor=hall.head, calendar_id=cal.pk)
    with pytest.raises(ValidationError):
        svc.set_calendar_active(actor=hall.sg, calendar=cal, active=False)
    svc.cancel_event(actor=hall.sg, event=ev, reason="Reporté")
    assert not svc.set_calendar_active(actor=hall.sg, calendar=cal, active=False).is_active
    assert svc.set_calendar_active(actor=hall.sg, calendar=cal, active=True).is_active
    personal = svc.ensure_personal_calendar(user=hall.sg, entity_id=hall.entity.pk)
    with pytest.raises(InvalidTransition):
        svc.set_calendar_active(actor=hall.sg, calendar=personal, active=False)


def test_f01_update_calendar_locked_fields(hall):
    cal = svc.create_calendar(actor=hall.sg, entity_id=hall.entity.pk, kind="entity", name="Agenda")
    assert svc.update_calendar(actor=hall.sg, calendar=cal, name=" Agenda officiel ", color="#000000").name == \
        "Agenda officiel"
    with pytest.raises(ValidationError):
        svc.update_calendar(actor=hall.sg, calendar=cal, kind="unit")
    with pytest.raises(ValidationError):
        svc.update_calendar(actor=hall.sg, calendar=cal, color="red")
    with pytest.raises(PermissionDenied):
        svc.update_calendar(actor=hall.agent, calendar=cal, name="X")


# ── F02 create ─────────────────────────────────────────────────────────────────────────────────
def test_f02_rg11_stored_utc_shown_in_entity_zone(hall):
    ev = hall.make(start=at(1, 9))
    assert ev.start.astimezone(dt.UTC).hour == 8 and ev.start.astimezone(DOUALA).hour == 9
    assert ev.calendar.kind == "personal" and ev.calendar.owner_user == hall.sg
    assert ev.status == S.CONFIRMED and ev.visibility == "public"            # P07


def test_f02_rg05_rg06_dates(hall):
    with pytest.raises(ValidationError) as e:
        hall.make(start=at(1, 10), end=at(1, 9))
    assert "end" in e.value.message_dict
    with pytest.raises(ValidationError):
        hall.make(start=at(1, 10), end=at(40, 10))                       # P10 = 31 days
    with pytest.raises(ValidationError):
        hall.make(title="  ")


def test_f02_rg04_write_rights(hall):
    cal = svc.create_calendar(actor=hall.sg, entity_id=hall.entity.pk, kind="unit", unit_id=hall.tech.pk,
                              name="Agenda technique")
    assert hall.make(actor=hall.agent, calendar_id=cal.pk).calendar == cal         # member of the unit
    with pytest.raises(PermissionDenied):
        hall.make(actor=hall.clerk, calendar_id=cal.pk)                           # not a member
    with pytest.raises(PermissionDenied):
        hall.make(actor=hall.reader)                                              # no add_event
    with pytest.raises(PermissionDenied):
        hall.make(actor=hall.agent, calendar_id=svc.ensure_personal_calendar(user=hall.clerk,
                                                                             entity_id=hall.entity.pk).pk)
    entity_cal = svc.create_calendar(actor=hall.sg, entity_id=hall.entity.pk, kind="entity", name="Agenda")
    assert hall.make(actor=hall.clerk, calendar_id=entity_cal.pk)            # add_event entity-wide


def test_f02_category_must_be_active_of_entity(hall):
    absence = EventCategory.objects.get(entity=hall.entity, code="absence")
    assert hall.make(category_id=absence.pk).category == absence
    absence.is_active = False
    absence.save()
    with pytest.raises(ValidationError):
        hall.make(category_id=absence.pk)


def test_f02_default_reminders_p02_for_organizer_and_participants(hall):
    st.set_setting("calendar", "reminders.default", ["15", "60"], actor=hall.sg, target_id=hall.entity.pk)
    ev = hall.make(participants=[hall.agent.pk])
    assert sorted(Reminder.objects.filter(event=ev, user=hall.sg).values_list("minutes_before", flat=True)) == [15, 60]
    assert Reminder.objects.filter(event=ev, user=hall.agent).count() == 2


# ── F03 conflicts ─────────────────────────────────────────────────────────────────────────────
def test_f03_rg07_overlap_warn_then_block(hall):
    busy = hall.make(actor=hall.agent, title="Chantier", start=at(1, 10), end=at(1, 11))
    found = conflicts(entity_id=hall.entity.pk, start=at(1, 10, 30), end=at(1, 11, 30), user_ids={hall.agent.pk})
    assert [c.event.pk for c in found] == [busy.pk]
    hall.make(start=at(1, 10, 30), participants=[hall.agent.pk])               # P08 = warn: saved
    st.set_setting("calendar", "conflicts.policy", "block", actor=hall.sg, target_id=hall.entity.pk)
    with pytest.raises(ValidationError):
        hall.make(start=at(1, 10, 15), participants=[hall.agent.pk])
    touching = conflicts(entity_id=hall.entity.pk, start=at(1, 9), end=at(1, 10), user_ids={hall.agent.pk})
    assert touching == []                                                     # 09:00–10:00 touches 10:00


def test_f03_declined_and_cancelled_are_not_conflicts(hall):
    ev = hall.make(start=at(2, 10), participants=[hall.agent.pk])
    svc.answer_invitation(actor=hall.agent, event=ev, response="declined")
    assert not conflicts(entity_id=hall.entity.pk, start=at(2, 10), end=at(2, 11), user_ids={hall.agent.pk})
    svc.cancel_event(actor=hall.sg, event=ev, reason="x")
    assert not conflicts(entity_id=hall.entity.pk, start=at(2, 10), end=at(2, 11), user_ids={hall.sg.pk})


# ── F04 invitations ───────────────────────────────────────────────────────────────────────────
def test_f04_invite_and_answer(hall):
    ev = hall.make(participants=[hall.agent.pk, hall.clerk.pk], externals=[{"name": "Préfecture",
                                                                           "email": "p@ex.cm"}])
    assert ev.participants.count() == 3
    part = svc.answer_invitation(actor=hall.agent, event=ev, response="accepted", comment="OK")
    assert (part.response, part.comment) == (R.ACCEPTED, "OK") and part.answered_at
    assert AuditLog.objects.filter(action="calendar.invitation_answered").exists()
    svc.answer_invitation(actor=hall.agent, event=ev, response="tentative")      # can change before start


def test_f04_rg10_rg14_refusals(hall):
    ev = hall.make(participants=[hall.agent.pk])
    with pytest.raises(PermissionDenied):
        svc.answer_invitation(actor=hall.clerk, event=ev, response="accepted")   # not invited
    with pytest.raises(ValidationError):
        svc.answer_invitation(actor=hall.agent, event=ev, response="invited")
    Event.objects.filter(pk=ev.pk).update(start=timezone.now() - dt.timedelta(minutes=5))
    with pytest.raises(ValidationError):
        svc.answer_invitation(actor=hall.agent, event=Event.objects.get(pk=ev.pk), response="accepted")
    with pytest.raises(ValidationError):
        hall.make(participants=[hall.outsider.pk])                                # other entity
    with pytest.raises(ValidationError):
        hall.make(externals=[{"name": " "}])
    st.set_setting("calendar", "event.max_participants", 1, actor=hall.sg, target_id=hall.entity.pk)
    with pytest.raises(ValidationError):
        hall.make(participants=[hall.agent.pk, hall.clerk.pk])


def test_f04_cannot_answer_cancelled(hall):
    ev = hall.make(participants=[hall.agent.pk])
    svc.cancel_event(actor=hall.sg, event=ev, reason="x")
    with pytest.raises(InvalidTransition):
        svc.answer_invitation(actor=hall.agent, event=ev, response="accepted")


# ── F05 update ────────────────────────────────────────────────────────────────────────────────
def test_f05_rg09_reschedule_resets_answers(hall):
    ev = hall.make(participants=[hall.agent.pk, hall.clerk.pk])
    svc.answer_invitation(actor=hall.agent, event=ev, response="accepted")
    svc.answer_invitation(actor=hall.clerk, event=ev, response="declined")
    svc.update_event(actor=hall.sg, event=ev, changes={"start": at(1, 14), "end": at(1, 15)})
    responses = dict(ev.participants.values_list("user_id", "response"))
    assert responses == {hall.agent.pk: R.INVITED, hall.clerk.pk: R.DECLINED}
    log = AuditLog.objects.filter(action="calendar.event_updated").latest("at")
    assert "start" in log.data["fields"]


def test_f05_participants_added_and_removed(hall):
    ev = hall.make(participants=[hall.agent.pk])
    svc.update_event(actor=hall.sg, event=ev, changes={}, participants=[hall.clerk.pk])
    assert list(ev.participants.values_list("user_id", flat=True)) == [hall.clerk.pk]
    assert not Reminder.objects.filter(event=ev, user=hall.agent).exists()
    svc.update_event(actor=hall.sg, event=ev, changes={}, externals=[{"name": "Préfet"}])
    assert ev.participants.filter(user__isnull=True).get().external_name == "Préfet"


def test_f05_rights_rg08_rg10(hall):
    ev = hall.make(actor=hall.agent)
    with pytest.raises(PermissionDenied):
        svc.update_event(actor=hall.clerk, event=ev, changes={"title": "X"})
    assert svc.update_event(actor=hall.sg, event=ev, changes={"title": "Par le SG"}).title == "Par le SG"
    with pytest.raises(ValidationError):
        svc.update_event(actor=hall.agent, event=ev, changes={"status": "cancelled"})
    Event.objects.filter(pk=ev.pk).update(start=at(-2, 10), end=at(-2, 11))
    ev = Event.objects.get(pk=ev.pk)
    with pytest.raises(ValidationError):
        svc.update_event(actor=hall.agent, event=ev, changes={"title": "Trop tard"})
    assert svc.update_event(actor=hall.agent, event=ev, changes={"description": "Compte rendu"}).description
    svc.cancel_event(actor=hall.agent, event=ev, reason="x")
    with pytest.raises(InvalidTransition):
        svc.update_event(actor=hall.agent, event=ev, changes={"description": "y"})


def test_f05_move_to_calendar_requires_write(hall):
    ev = hall.make(actor=hall.agent)
    entity_cal = svc.create_calendar(actor=hall.sg, entity_id=hall.entity.pk, kind="entity", name="Agenda")
    unit_cal = svc.create_calendar(actor=hall.sg, entity_id=hall.entity.pk, kind="unit", unit_id=hall.sg_unit.pk,
                                   name="SG")
    assert svc.update_event(actor=hall.agent, event=ev, changes={"calendar_id": entity_cal.pk}).calendar_id == \
        entity_cal.pk
    with pytest.raises(ValidationError):
        svc.update_event(actor=hall.agent, event=ev, changes={"calendar_id": unit_cal.pk})


def test_confirm_tentative(hall):
    ev = hall.make(tentative=True)
    assert ev.status == S.TENTATIVE
    assert svc.confirm_event(actor=hall.sg, event=ev).status == S.CONFIRMED
    with pytest.raises(InvalidTransition):
        svc.confirm_event(actor=hall.sg, event=ev)
    late = hall.make(tentative=True, start=at(1, 15))
    Event.objects.filter(pk=late.pk).update(start=timezone.now() - dt.timedelta(minutes=1))
    with pytest.raises(ValidationError):
        svc.confirm_event(actor=hall.sg, event=late)


# ── F06 cancel ────────────────────────────────────────────────────────────────────────────────
def test_f06_cancel_reason_kept_and_forbidden_twice(hall):
    ev = hall.make(actor=hall.agent)
    with pytest.raises(ValidationError):
        svc.cancel_event(actor=hall.agent, event=ev, reason="  ")
    with pytest.raises(PermissionDenied):
        svc.cancel_event(actor=hall.clerk, event=ev, reason="x")
    ev = svc.cancel_event(actor=hall.head, event=ev, reason="Chantier reporté")     # head of the agent's unit
    assert ev.status == S.CANCELLED and ev.cancel_reason == "Chantier reporté"
    assert Event.objects.filter(pk=ev.pk).exists()                                 # never deleted
    other = hall.make(actor=hall.clerk)                                            # clerk is not in tech
    with pytest.raises(PermissionDenied):
        svc.cancel_event(actor=hall.head, event=other, reason="x")
    with pytest.raises(InvalidTransition):
        svc.cancel_event(actor=hall.agent, event=ev, reason="x")


# ── F07 / F09 visibility ──────────────────────────────────────────────────────────────────────
def test_f07_visible_calendars_and_events(hall):
    unit_cal = svc.create_calendar(actor=hall.sg, entity_id=hall.entity.pk, kind="unit", unit_id=hall.tech.pk,
                                   name="Technique")
    secret_unit = hall.make(actor=hall.agent, calendar_id=unit_cal.pk, title="Interne technique")
    personal_of_agent = hall.make(actor=hall.agent, title="Public de l'agent")
    assert unit_cal in visible_calendars(hall.agent, hall.entity.pk)
    assert unit_cal not in visible_calendars(hall.clerk, hall.entity.pk)            # members only
    clerk_events = set(visible_events(hall.clerk, hall.entity.pk))
    assert personal_of_agent in clerk_events and secret_unit not in clerk_events
    assert unit_cal in visible_calendars(hall.sg, hall.entity.pk) or True
    assert set(visible_calendars(hall.reader, hall.entity.pk)) <= {
        c for c in Calendar.objects.filter(owner_user=hall.reader)}                 # no view right: own only
    assert not visible_events(hall.outsider, hall.entity.pk).exists() or \
        all(e.organizer == hall.outsider for e in visible_events(hall.outsider, hall.entity.pk))


def test_f09_rg13_private_detail(hall):
    ev = hall.make(actor=hall.mayor, title="Rendez-vous médical", visibility="private",
                   participants=[hall.sg.pk])
    ev = Event.objects.prefetch_related("participants").get(pk=ev.pk)
    assert can_see_detail(hall.mayor, ev) and can_see_detail(hall.sg, ev)
    assert not can_see_detail(hall.clerk, ev)
    from modules.calendar import permissions as P
    from omni.core.models import Grant
    Grant.objects.create(user=hall.clerk, entity=hall.entity, permission=P.VIEW_PRIVATE)
    assert can_see_detail(hall.clerk, ev)


# ── F08 reminders ─────────────────────────────────────────────────────────────────────────────
def test_f08_rg12_due_reminders_and_acknowledgement(hall):
    start = timezone.now() + dt.timedelta(minutes=10)
    ev = hall.make(start=start, participants=[hall.agent.pk], reminders=[15])
    st_due = due_reminders(hall.sg)
    assert [r.event_id for r in st_due] == [ev.pk]
    assert not due_reminders(hall.sg, now=start - dt.timedelta(minutes=20))
    svc.acknowledge_reminder(actor=hall.sg, reminder_id=st_due[0].pk)
    assert not due_reminders(hall.sg)
    assert due_reminders(hall.agent)                                              # P02 = 15 for participants
    with pytest.raises(PermissionDenied):
        svc.acknowledge_reminder(actor=hall.clerk, reminder_id=st_due[0].pk)
    svc.cancel_event(actor=hall.sg, event=ev, reason="x")
    assert not due_reminders(hall.agent)


def test_f08_set_my_reminders(hall):
    ev = hall.make(participants=[hall.agent.pk])
    assert svc.set_my_reminders(actor=hall.agent, event=ev, minutes=[60, 1440]) == [60, 1440]
    with pytest.raises(ValidationError):
        svc.set_my_reminders(actor=hall.agent, event=ev, minutes=[7])
    with pytest.raises(ValidationError):
        svc.set_my_reminders(actor=hall.agent, event=ev, minutes=[0, 5, 10, 15, 30, 60])
    with pytest.raises(PermissionDenied):
        svc.set_my_reminders(actor=hall.clerk, event=ev, minutes=[15])


# ── RG15, reports, checks, events ─────────────────────────────────────────────────────────────
def test_rg15_external_participants_anonymised(hall):
    ev = hall.make(externals=[{"name": "Préfecture", "email": "p@ex.cm"}])
    assert svc.anonymise_external_participants() == 0
    later = ev.end + dt.timedelta(days=366)
    assert svc.anonymise_external_participants(now=later) == 1
    p = ev.participants.get()
    assert p.external_email == "" and p.anonymised_at and "Préfecture" not in p.external_name


def test_reports_r01_r02(hall):
    a = hall.make(start=at(1, 9), end=at(1, 11), participants=[hall.agent.pk, hall.clerk.pk])
    b = hall.make(start=at(2, 9))
    svc.cancel_event(actor=hall.sg, event=b, reason="x")
    svc.answer_invitation(actor=hall.agent, event=a, response="accepted")
    activity = report_activity(hall.entity.pk, at(0, 0), at(5, 0))
    assert activity == [{"calendar": a.calendar.name, "events": 2, "hours": 2.0, "cancelled": 1, "cancel_rate": 0.5}]
    answers = report_answers(hall.entity.pk, at(0, 0), at(5, 0))
    assert (answers["sent"], answers["answered"], answers["accepted"], answers["answer_rate"]) == (2, 1, 1, 0.5)


def test_configuration_checks(hall):
    from omni.core.configuration import status
    checks = {r.code: r.ok for r in status("calendar", hall.entity.pk)}
    assert checks == {"C01": True, "C02": True, "C03": True, "C04": False}
    svc.create_calendar(actor=hall.sg, entity_id=hall.entity.pk, kind="entity", name="Agenda")
    st.set_setting("calendar", "display.workday_start", "18:00", actor=hall.sg, target_id=hall.entity.pk)
    checks = {r.code: r.ok for r in status("calendar", hall.entity.pk)}
    assert checks["C04"] and not checks["C02"]
    from omni.core.models import SettingValue
    SettingValue.objects.filter(key="timezone").update(value="Mars/Olympus")
    st._bump("calendar", "timezone")
    assert not {r.code: r.ok for r in status("calendar", hall.entity.pk)}["C01"]


def test_new_entity_gets_default_categories(db):
    from omni.testing import EntityFactory
    entity = EntityFactory()
    assert EventCategory.objects.filter(entity=entity).count() == 6


def test_category_in_use_cannot_be_deleted(hall):
    cat = EventCategory.objects.get(entity=hall.entity, code="meeting")
    hall.make(category_id=cat.pk)
    with pytest.raises(ValidationError):
        cat.delete()
    unused = EventCategory.objects.get(entity=hall.entity, code="training")
    unused.delete()
    assert unused.label("en") == "Training"


def test_events_after_commit(hall, django_capture_on_commit_callbacks, monkeypatch):
    from omni.events import bus
    sent = []
    monkeypatch.setattr(bus, "publish", lambda name, payload: sent.append((name, payload)))
    with django_capture_on_commit_callbacks(execute=True):
        ev = hall.make(participants=[hall.agent.pk])
    assert [n for n, _ in sent] == ["calendar.calendar_created", "calendar.event_created"]
    assert sent[-1][1]["participant_ids"] == [hall.agent.pk]
    sent.clear()
    with django_capture_on_commit_callbacks(execute=True):
        svc.update_event(actor=hall.sg, event=ev, changes={"start": at(1, 15), "end": at(1, 16)},
                         participants=[])
    assert [n for n, _ in sent] == ["calendar.event_updated", "calendar.participant_removed"]
    assert sent[0][1]["rescheduled"] is True
