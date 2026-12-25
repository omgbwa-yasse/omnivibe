"""Module 5 — rules, delivery, preferences, email, API, purge (docs/07-tracabilite.md)."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core import mail as outbox
from django.utils import timezone
from rest_framework.test import APIClient

from modules.notifications import services
from modules.notifications.models import Notification
from modules.notifications.rules import RULES
from omni.core import settings as st
from omni.events import bus
from omni.testing import EntityFactory, PositionFactory, UnitFactory, UserFactory, holder


@pytest.fixture
def org(db):
    entity = EntityFactory()
    unit = UnitFactory(entity=entity, name="Service technique")
    other_unit = UnitFactory(entity=entity, name="État civil")
    head = holder(PositionFactory(unit=unit))
    agent = holder(PositionFactory(unit=unit))
    clerk = holder(PositionFactory(unit=other_unit))
    root = UserFactory(is_superuser=True)
    for u in (head, agent, clerk):
        u.email = f"{u.username}@example.org"
        u.save()
    return type("Org", (), dict(entity=entity, unit=unit, other_unit=other_unit, head=head, agent=agent,
                                clerk=clerk, root=root))


def publish(event: str, **payload):
    bus.publish(event, payload)


def mine(user):
    return list(Notification.objects.filter(recipient=user))


def test_a01_mail_assigned_notifies_the_unit_members_but_not_the_actor(org):
    publish("mail.assigned", mail_id="m1", number="IN-2026-00001", entity_id=org.entity.pk,
            status="assigned", assigned_unit_id=org.unit.pk, actor_id=org.head.pk)
    assert mine(org.head) == []
    [n] = mine(org.agent)
    assert n.kind == "mail_assigned" and n.link == "/mail/m1" and "IN-2026-00001" in n.title
    assert n.params == {"number": "IN-2026-00001"}
    assert mine(org.clerk) == []


def test_a01_task_assigned_to_a_person_or_to_a_unit(org):
    publish("task.assigned", task_id="t1", entity_id=org.entity.pk, status="todo", assignee_id=org.clerk.pk,
            unit_id=None, source_type="", source_id="", actor_id=org.head.pk)
    assert [n.link for n in mine(org.clerk)] == ["/tasks/t1"]
    publish("task.created", task_id="t2", entity_id=org.entity.pk, status="todo", assignee_id=None,
            unit_id=org.unit.pk, source_type="", source_id="", actor_id=None)
    assert {n.object_id for n in mine(org.head)} == {"t2"}
    publish("task.created", task_id="t3", entity_id=org.entity.pk, status="todo", assignee_id=None,
            unit_id=None, source_type="", source_id="", actor_id=org.head.pk)
    assert Notification.objects.filter(object_id="t3").count() == 0


def test_a01_calendar_rules(org):
    base = dict(event_id="e1", entity_id=org.entity.pk, calendar_id="c", status="confirmed", start="", end="",
                organizer_id=org.head.pk, participant_ids=[org.agent.pk, org.clerk.pk], declined_ids=[org.clerk.pk])
    publish("calendar.event_created", **base, actor_id=org.head.pk)
    assert {n.recipient_id for n in Notification.objects.filter(kind="calendar_invitation")} == {
        org.agent.pk, org.clerk.pk}
    publish("calendar.event_updated", **base, actor_id=org.head.pk, changed=["title"])
    assert not Notification.objects.filter(kind="calendar_rescheduled").exists()      # not a new time
    publish("calendar.event_updated", **base, actor_id=org.head.pk, rescheduled=True, changed=["start"])
    assert [n.recipient_id for n in Notification.objects.filter(kind="calendar_rescheduled")] == [org.agent.pk]
    publish("calendar.invitation_answered", event_id="e1", entity_id=org.entity.pk, user_id=org.agent.pk,
            response="accepted", organizer_id=org.head.pk)
    assert Notification.objects.get(kind="calendar_answer").recipient == org.head
    publish("calendar.participant_removed", event_id="e1", entity_id=org.entity.pk, user_id=org.clerk.pk,
            actor_id=org.head.pk)
    assert Notification.objects.get(kind="calendar_removed").recipient == org.clerk
    publish("calendar.event_cancelled", **base, actor_id=org.agent.pk, reason="x")
    assert {n.recipient_id for n in Notification.objects.filter(kind="calendar_cancelled")} == {
        org.head.pk, org.clerk.pk}


def test_every_rule_listens_to_a_declared_event():
    for rule in RULES:
        assert rule.event in bus.catalog, rule.event


def test_p02_muted_rule_is_skipped(org):
    st.set_setting("notifications", "muted", ["mail_assigned"], actor=org.agent, level="user",
                   target_id=org.agent.pk)
    publish("mail.assigned", mail_id="m1", number="N", entity_id=org.entity.pk, status="assigned",
            assigned_unit_id=org.unit.pk, actor_id=None)
    assert mine(org.agent) == [] and len(mine(org.head)) == 1


def test_a02_email_copy_when_p01_enabled(org, django_capture_on_commit_callbacks):
    st.set_setting("notifications", "channels.email", True, actor=org.root, target_id=org.entity.pk)
    with django_capture_on_commit_callbacks(execute=True):
        publish("mail.assigned", mail_id="m1", number="IN-1", entity_id=org.entity.pk, status="assigned",
                assigned_unit_id=org.unit.pk, actor_id=org.head.pk)
    assert [m.to for m in outbox.outbox] == [[org.agent.email]]
    assert "/mail/m1" in outbox.outbox[0].body
    assert Notification.objects.get(recipient=org.agent).emailed_at is not None


def test_a02_email_failure_keeps_the_notification(org, monkeypatch):
    n = Notification.objects.create(entity=org.entity, recipient=org.agent, kind="k", event="e", title="t")

    def boom(**kw):
        raise OSError("smtp down")
    monkeypatch.setattr(services, "send_mail", boom)
    assert services.send_email(notification=n) is False
    n.refresh_from_db()
    assert n.emailed_at is None


def test_handler_failure_never_breaks_the_publisher(org, monkeypatch):
    def boom(**kw):
        raise RuntimeError("bug")
    monkeypatch.setattr(services, "deliver", boom)
    publish("mail.assigned", mail_id="m1", number="N", entity_id=org.entity.pk, status="assigned",
            assigned_unit_id=org.unit.pk, actor_id=None)          # no exception


def test_a03_a04_read_and_isolation(org):
    a = Notification.objects.create(entity=org.entity, recipient=org.agent, kind="k", event="e", title="a")
    Notification.objects.create(entity=org.entity, recipient=org.agent, kind="k", event="e", title="b")
    other = Notification.objects.create(entity=org.entity, recipient=org.clerk, kind="k", event="e", title="c")
    client = APIClient()
    client.force_authenticate(org.agent)
    assert client.get("/api/v1/notifications/unread-count").json() == {"count": 2}
    assert client.post(f"/api/v1/notifications/{other.pk}/read").status_code == 404
    r = client.post(f"/api/v1/notifications/{a.pk}/read")
    assert r.status_code == 200 and r.json()["read_at"]
    body = client.get("/api/v1/notifications?unread=true").json()
    assert [n["title"] for n in body["data"]] == ["b"]
    assert client.post("/api/v1/notifications/read-all").json() == {"updated": 1}
    assert client.get("/api/v1/notifications").json()["total"] == 2
    assert client.get(f"/api/v1/notifications/{other.pk}").status_code == 404


def test_api_requires_authentication(db):
    assert APIClient().get("/api/v1/notifications").status_code in (401, 403)


def test_a05_purge_keeps_unread_and_recent(org):
    old = timezone.now() - dt.timedelta(days=100)
    keep_unread = Notification.objects.create(entity=org.entity, recipient=org.agent, kind="k", event="e", title="u")
    keep_recent = Notification.objects.create(entity=org.entity, recipient=org.agent, kind="k", event="e",
                                              title="r", read_at=timezone.now())
    Notification.objects.create(entity=org.entity, recipient=org.agent, kind="k", event="e", title="o", read_at=old)
    assert services.purge() == 1
    assert set(Notification.objects.values_list("pk", flat=True)) == {keep_unread.pk, keep_recent.pk}


def test_c01_email_server_check(org, settings):
    from modules.notifications.settings import email_server
    assert email_server(org.entity.pk) is True                  # email off: nothing to check
    st.set_setting("notifications", "channels.email", True, actor=org.root, target_id=org.entity.pk)
    settings.EMAIL_BACKEND, settings.EMAIL_HOST = "django.core.mail.backends.console.EmailBackend", ""
    assert email_server(org.entity.pk) is False
    settings.EMAIL_BACKEND, settings.EMAIL_HOST = "django.core.mail.backends.smtp.EmailBackend", "smtp.x"
    assert email_server(org.entity.pk) is True


def test_end_to_end_with_the_tasks_module(org, django_capture_on_commit_callbacks):
    from modules.tasks.services import task as tasks
    with django_capture_on_commit_callbacks(execute=True):
        tasks.create_task(actor=None, system=True, entity_id=org.entity.pk, unit_id=org.unit.pk, title="Réparer")
    assert {n.recipient_id for n in Notification.objects.filter(kind="task_assigned")} == {org.head.pk, org.agent.pk}


def test_system_task_from_another_object_does_not_notify_twice(org):
    publish("task.created", task_id="t9", entity_id=org.entity.pk, status="todo", assignee_id=None,
            unit_id=org.unit.pk, source_type="correspondence.mail", source_id="m1", actor_id=None)
    assert not Notification.objects.filter(object_id="t9").exists()


def test_purge_command(org):
    from io import StringIO

    from django.core.management import call_command
    out = StringIO()
    call_command("notifications_purge", stdout=out)
    assert "0 notification(s) deleted." in out.getvalue()
