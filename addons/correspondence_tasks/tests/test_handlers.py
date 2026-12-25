"""Add-on "Processing tasks": mail events drive tasks, and a failure never breaks the mail."""
from __future__ import annotations

import datetime as dt

import pytest

from modules.correspondence import permissions as MP
from modules.correspondence.services import mail as mails
from modules.tasks.models import Task
from omni.core.models import Grant
from omni.testing import EntityFactory, PositionFactory, UnitFactory, contact, holder


@pytest.fixture
def setup(db):
    hall = EntityFactory()
    sg, tech, fin = (UnitFactory(entity=hall, name=n) for n in ("SG", "Technique", "Finances"))
    chief = holder(PositionFactory(unit=sg), *MP.ALL)
    head_pos = PositionFactory(unit=tech)
    head = holder(head_pos, MP.VIEW, MP.PROCESS, MP.CLOSE, scope=Grant.Scope.UNIT)
    Grant.objects.create(position=head_pos, permission=MP.ADD)
    sender = contact(hall)

    def register(**kw):
        return mails.register_mail(actor=chief, entity_id=hall.id, direction="in", correspondent_id=sender.id,
                                   subject="Budget", date=dt.date(2026, 11, 20), **kw)
    return hall, tech, fin, chief, head, register


def tasks_of(mail):
    return Task.objects.filter(source_type="correspondence.mail", source_id=str(mail.id))


def test_assignment_creates_one_task_for_the_unit(setup, django_capture_on_commit_callbacks):
    hall, tech, fin, chief, head, register = setup
    with django_capture_on_commit_callbacks(execute=True):
        mail = mails.assign_mail(mail=register(), unit_id=tech.id, actor=chief)
    task = tasks_of(mail).get()
    assert (task.unit, task.status, task.source_label, task.created_by) == (tech, "todo", mail.number, None)
    assert mail.number in task.title


def test_reassignment_moves_the_task(setup, django_capture_on_commit_callbacks):
    hall, tech, fin, chief, head, register = setup
    with django_capture_on_commit_callbacks(execute=True):
        mail = mails.assign_mail(mail=register(), unit_id=tech.id, actor=chief)
    with django_capture_on_commit_callbacks(execute=True):
        mails.assign_mail(mail=mail, unit_id=fin.id, actor=chief)
    assert tasks_of(mail).get().unit == fin  # moved, not duplicated


def test_answer_completes_the_task(setup, django_capture_on_commit_callbacks):
    hall, tech, fin, chief, head, register = setup
    with django_capture_on_commit_callbacks(execute=True):
        mail = mails.assign_mail(mail=register(), unit_id=tech.id, actor=chief)
    with django_capture_on_commit_callbacks(execute=True):
        mails.answer_mail(mail=mail, actor=head, subject="Réponse")
    assert tasks_of(mail).get().status == "done"


def test_dismiss_completes_the_task(setup, django_capture_on_commit_callbacks):
    hall, tech, fin, chief, head, register = setup
    with django_capture_on_commit_callbacks(execute=True):
        mail = register(assigned_unit_id=tech.id)
    with django_capture_on_commit_callbacks(execute=True):
        mails.dismiss_mail(mail=mail, reason="Publicité", actor=chief)
    assert tasks_of(mail).get().status == "done"


def test_handler_failure_does_not_break_the_mail(setup, django_capture_on_commit_callbacks, monkeypatch, caplog):
    hall, tech, fin, chief, head, register = setup
    from modules.tasks.services import task as task_services

    def boom(**kwargs):
        raise RuntimeError("tasks down")
    monkeypatch.setattr(task_services, "create_task", boom)
    with django_capture_on_commit_callbacks(execute=True):
        mail = mails.assign_mail(mail=register(), unit_id=tech.id, actor=chief)
    mail.refresh_from_db()
    assert mail.status == "assigned"                       # the mail is untouched
    assert "add-on handler failed" in caplog.text
