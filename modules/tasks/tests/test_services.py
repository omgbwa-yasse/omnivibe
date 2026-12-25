"""Services: one group per activity (A01–A08) and every forbidden transition of docs/05-etats.md."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.exceptions import ValidationError

from modules.tasks.models import Task
from modules.tasks.services import task as svc
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

S = Task.Status


# ── A01 / A02 ─────────────────────────────────────────────────────────────────────────────
def test_a01_create_for_a_unit_and_a_person(office):
    t = office.make(unit_id=office.tech.id, assignee_id=office.head.pk, due_on=dt.date(2026, 12, 1), priority="high")
    assert (t.status, t.unit, t.assignee, t.created_by) == (S.TODO, office.tech, office.head, office.chief)


def test_a01_title_required(office):
    with pytest.raises(ValidationError) as e:
        office.make(title="   ")
    assert "title" in e.value.message_dict


def test_a01_unit_and_person_must_belong_to_the_entity(office):
    with pytest.raises(ValidationError) as e:
        office.make(unit_id=office.other_unit.id)
    assert "unit" in e.value.message_dict
    with pytest.raises(ValidationError) as e:
        office.make(assignee_id=office.outsider.pk)
    assert "assignee" in e.value.message_dict


def test_a01_assigning_someone_else_needs_assign_right(office):
    office.make(actor=office.agent, assignee_id=office.agent.pk)  # to oneself: fine
    with pytest.raises(PermissionDenied):
        office.make(actor=office.agent, assignee_id=office.head.pk)


def test_a02_subtask_one_level_only(office):
    parent = office.make()
    sub = office.make("Rassembler les chiffres", parent=parent)
    assert sub.parent == parent
    with pytest.raises(InvalidTransition):
        office.make("Trop profond", parent=sub)


def test_a01_source_reference(office):
    t = office.make(source=("correspondence.mail", "abc", "IN-2026-00004"))
    assert (t.source_type, t.source_id, t.source_label) == ("correspondence.mail", "abc", "IN-2026-00004")


# ── A03 / A04 ─────────────────────────────────────────────────────────────────────────────
def test_a03_assign(office):
    t = svc.assign_task(task=office.make(), actor=office.chief, assignee_id=office.head.pk, unit_id=office.tech.id)
    assert (t.assignee, t.unit) == (office.head, office.tech)


def test_a04_update_by_assignee_without_change_right(office):
    t = office.make(assignee_id=office.agent.pk)
    assert svc.update_task(task=t, actor=office.agent, changes={"priority": "high"}).priority == "high"


@pytest.mark.parametrize("field", ["status", "assignee_id", "source_id", "entity_id"])
def test_a04_locked_fields(office, field):
    with pytest.raises(ValidationError) as e:
        svc.update_task(task=office.make(), actor=office.chief, changes={field: "x"})
    assert field in e.value.message_dict


# ── A05 – A08 ─────────────────────────────────────────────────────────────────────────────
def test_a05_start_unassigned_unit_task_makes_it_mine(office):
    t = office.make(unit_id=office.tech.id)
    t = svc.start_task(task=t, actor=office.agent)  # agent of the unit, no change right
    assert (t.status, t.assignee) == (S.IN_PROGRESS, office.agent)


def test_a06_complete(office):
    t = svc.complete_task(task=office.make(assignee_id=office.head.pk), actor=office.head)
    assert t.status == S.DONE and t.completed_at


def test_a06_parent_waits_for_subtasks(office):
    parent = office.make()
    sub = office.make("Sous-tâche", parent=parent)
    with pytest.raises(ValidationError):
        svc.complete_task(task=parent, actor=office.chief)
    svc.complete_task(task=sub, actor=office.chief)
    assert svc.complete_task(task=parent, actor=office.chief).status == S.DONE


def test_a07_cancel_requires_reason_and_cancels_subtasks(office):
    parent = office.make()
    sub = office.make("Sous-tâche", parent=parent)
    with pytest.raises(ValidationError):
        svc.cancel_task(task=parent, actor=office.chief, reason=" ")
    svc.cancel_task(task=parent, actor=office.chief, reason="Sans objet")
    sub.refresh_from_db()
    assert sub.status == S.CANCELLED and sub.cancel_reason == "Sans objet"


def test_a08_reopen(office):
    t = svc.complete_task(task=office.make(), actor=office.chief)
    t = svc.reopen_task(task=t, actor=office.chief)
    assert (t.status, t.completed_at) == (S.TODO, None)


def test_a08_subtask_of_closed_parent_cannot_reopen(office):
    parent = office.make()
    sub = office.make("Sous-tâche", parent=parent)
    svc.cancel_task(task=parent, actor=office.chief, reason="Sans objet")
    with pytest.raises(InvalidTransition):
        svc.reopen_task(task=Task.objects.get(pk=sub.pk), actor=office.chief)


# ── Forbidden transitions ─────────────────────────────────────────────────────────────────
def _in(state, office):
    t = office.make()
    if state == S.IN_PROGRESS:
        return svc.start_task(task=t, actor=office.chief)
    if state == S.DONE:
        return svc.complete_task(task=t, actor=office.chief)
    if state == S.CANCELLED:
        return svc.cancel_task(task=t, actor=office.chief, reason="x")
    return t


RUN = {
    "start": lambda t, o: svc.start_task(task=t, actor=o.chief),
    "complete": lambda t, o: svc.complete_task(task=t, actor=o.chief),
    "cancel": lambda t, o: svc.cancel_task(task=t, actor=o.chief, reason="x"),
    "reopen": lambda t, o: svc.reopen_task(task=t, actor=o.chief),
    "assign": lambda t, o: svc.assign_task(task=t, actor=o.chief, assignee_id=o.head.pk),
    "update": lambda t, o: svc.update_task(task=t, actor=o.chief, changes={"title": "x"}),
}
FORBIDDEN = ([(S.IN_PROGRESS, "start"), (S.DONE, "start"), (S.CANCELLED, "start"), (S.TODO, "reopen"),
              (S.IN_PROGRESS, "reopen")]
             + [(s, a) for s in (S.DONE, S.CANCELLED) for a in ("complete", "cancel", "assign", "update")])


@pytest.mark.parametrize("state,action", FORBIDDEN)
def test_forbidden_transition(office, state, action):
    t = _in(state, office)
    with pytest.raises(InvalidTransition):
        RUN[action](t, office)
    assert Task.objects.get(pk=t.pk).status == state
