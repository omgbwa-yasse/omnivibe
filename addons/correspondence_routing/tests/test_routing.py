"""Add-on « Routing workflow »: a mail type follows a circuit from office to office, with its delays."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from addons.correspondence_routing import services as svc
from modules.correspondence import permissions as MP
from modules.correspondence.models import Mail
from modules.correspondence.services import mail as mails
from modules.workflows import services as wf
from modules.workflows.models import StepTask, WorkflowDefinition, WorkflowStep
from modules.workflows.workflows import definition_flow
from omni.core.models import RecordMessage
from omni.testing import PositionFactory, UnitFactory, contact, holder
from omni.vertical_testing import module_perms, world

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(django_capture_on_commit_callbacks):
    w = world("workflows", "tasks")
    w.rh, w.dg = UnitFactory(entity=w.a, name="DRH"), UnitFactory(entity=w.a, name="DG")
    w.chief = holder(PositionFactory(unit=w.unit, title="Chef courrier"), *MP.ALL, *module_perms("workflows"))
    w.hr = holder(PositionFactory(unit=w.rh, title="DRH"), *module_perms("workflows"))
    w.boss = holder(PositionFactory(unit=w.dg, title="DG"), *module_perms("workflows"))
    d = WorkflowDefinition.objects.create(entity=w.a, code="recrut", name="Recrutement")
    for n, (key, unit, days) in enumerate((("rh", w.rh, 3), ("dg", w.dg, 2)), 1):
        WorkflowStep.objects.create(entity=w.a, definition=d, key=key, name=key.upper(), order=n,
                                    assignment="unit", assignee_unit=unit, due_days=days)
    definition_flow.run(d, "publish", actor=w.manager)
    d.refresh_from_db()
    w.circuit = svc.save_circuit(actor=w.chief, entity_id=w.a.id, code="RECRUT", name="Recrutement",
                                 direction="in", workflow_id=d.id, close_mail_when_done=True)
    sender = contact(w.a)
    w.mail = mails.register_mail(actor=w.chief, entity_id=w.a.id, direction="in", correspondent_id=sender.id,
                                 subject="Candidature", date=dt.date(2026, 12, 20))
    w.capture = django_capture_on_commit_callbacks
    return w


def notes(mail):
    return list(RecordMessage.objects.filter(res_id=str(mail.pk)).values_list("body", flat=True))


def test_circuit_starts_and_shows_offices_and_deadlines(w):
    with w.capture(execute=True):
        run = svc.start(mail=w.mail, circuit=w.circuit, actor=w.chief)
    assert run.instance.source_id == str(w.mail.pk)
    p = svc.progress(w.mail)
    assert [(s["office"], s["state"]) for s in p["steps"]] == [("DRH", "pending"), ("DG", "waiting")]
    assert p["current"]["office"] == "DRH" and p["current"]["due_on"]
    assert any("DRH" in n for n in notes(w.mail))


def test_one_circuit_per_mail_and_direction_checked(w):
    svc.start(mail=w.mail, circuit=w.circuit, actor=w.chief)
    with pytest.raises(ValidationError):
        svc.start(mail=w.mail, circuit=w.circuit, actor=w.chief)
    out = mails.register_mail(actor=w.chief, entity_id=w.a.id, direction="out", correspondent_id=contact(w.a).id,
                              subject="Réponse", date=dt.date(2026, 12, 20))
    with pytest.raises(ValidationError):
        svc.start(mail=out, circuit=w.circuit, actor=w.chief)


def test_late_office_is_flagged_and_relayed_on_the_mail(w):
    with w.capture(execute=True):
        svc.start(mail=w.mail, circuit=w.circuit, actor=w.chief)
    task = StepTask.objects.get(instance__source_id=str(w.mail.pk), status="pending")
    StepTask.objects.filter(pk=task.pk).update(due_on=timezone.localdate() - dt.timedelta(days=2))
    assert svc.progress(w.mail)["late"] and svc.progress(w.mail)["current"]["days_late"] == 2
    with w.capture(execute=True):
        wf.daily(w.a.id)
    assert any(n.startswith("LATE") or "DRH" in n and "due" in n for n in notes(w.mail))


def test_end_of_circuit_closes_the_mail(w):
    with w.capture(execute=True):
        svc.start(mail=w.mail, circuit=w.circuit, actor=w.chief)
        for actor in (w.hr, w.boss):
            task = StepTask.objects.get(instance__source_id=str(w.mail.pk), status="pending")
            wf.decide(task, actor, {})
    w.mail.refresh_from_db()
    assert w.mail.status == Mail.Status.CLOSED
    assert svc.progress(w.mail)["status"] == "approved"


def test_an_add_on_failure_never_breaks_the_circuit(w, monkeypatch):
    monkeypatch.setattr(svc, "on_event", lambda *a: 1 / 0)
    svc.safe_on_event("workflows.step.overdue", {"id": 1})
