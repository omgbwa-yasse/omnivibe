"""Services: one group per activity (A01–A14) and every forbidden transition of docs/03-etats.md."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from modules.projects.models import Milestone, Project, ProjectMember
from modules.projects.services import project as svc
from modules.tasks.models import Task
from modules.tasks.services import task as task_svc
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

S = Project.Status
M = Milestone.Status


# ── A01 / A02 ─────────────────────────────────────────────────────────────────────────────
def test_a01_create_generates_a_code_and_the_manager_member(office):
    project = office.make()
    assert project.status == S.DRAFT
    assert project.code.startswith("PRJ-2026-")
    assert project.manager == office.chief
    assert ProjectMember.objects.get(project=project, user=office.chief).role == ProjectMember.Role.MANAGER


def test_a01_code_is_gapless_per_entity_and_year(office):
    first = office.make()
    second = office.make(name="Deuxième projet")
    elsewhere = office.make(entity_id=office.other.id, name="Projet de Yaoundé", actor=office.outsider)
    assert first.code.endswith("0001") and second.code.endswith("0002")
    assert elsewhere.code.endswith("0001")


def test_a01_dates_and_name_are_validated(office):
    with pytest.raises(ValidationError) as e:
        office.make(start_date=dt.date(2026, 6, 1), end_date=dt.date(2026, 1, 1))
    assert "end_date" in e.value.message_dict
    with pytest.raises(ValidationError) as e:
        office.make(name="   ")
    assert "name" in e.value.message_dict


def test_a01_manager_must_belong_to_the_entity(office):
    with pytest.raises(ValidationError) as e:
        office.make(manager_id=office.outsider.pk)
    assert "manager_id" in e.value.message_dict


def test_a01_outsider_cannot_create(office):
    with pytest.raises(PermissionDenied):
        office.make(actor=office.agent)


def test_a02_update_and_locked_fields(office):
    project = office.make()
    project = svc.update_project(project=project, actor=office.chief,
                                 changes={"name": "Marché rénové", "end_date": dt.date(2026, 8, 31)})
    assert project.name == "Marché rénové"
    with pytest.raises(ValidationError) as e:
        svc.update_project(project=project, actor=office.chief, changes={"code": "X"})
    assert "code" in e.value.message_dict


def test_a02_budget_requires_change_budget(office):
    project = office.make()
    with pytest.raises(PermissionDenied):
        svc.set_budget(project=project, actor=office.head, budget_amount=1000)
    assert svc.set_budget(project=project, actor=office.chief, budget_amount=1000).budget_amount == Decimal("1000")


# ── A04 / A11 / A12 ──────────────────────────────────────────────────────────────────────
def test_a04_activate_then_forbidden_again(office):
    project = svc.activate_project(project=office.make(), actor=office.chief)
    assert project.status == S.ACTIVE
    with pytest.raises(InvalidTransition):
        svc.activate_project(project=project, actor=office.chief)


def test_a11_a12_hold_requires_a_reason_and_resume_only_from_hold(office):
    project = svc.activate_project(project=office.make(), actor=office.chief)
    with pytest.raises(ValidationError):
        svc.hold_project(project=project, actor=office.chief, reason=" ")
    project = svc.hold_project(project=project, actor=office.chief, reason="Budget en attente")
    assert (project.status, project.hold_reason) == (S.ON_HOLD, "Budget en attente")
    project = svc.resume_project(project=project, actor=office.chief)
    assert (project.status, project.hold_reason) == (S.ACTIVE, "")
    with pytest.raises(InvalidTransition):
        svc.resume_project(project=project, actor=office.chief)


# ── A05 / A06 / A07 — milestones ─────────────────────────────────────────────────────────
def test_a05_milestones_order_and_reorder(office):
    project = svc.activate_project(project=office.make(), actor=office.chief)
    first = svc.create_milestone(project=project, actor=office.chief, name="Étude", due_date=dt.date(2026, 2, 1))
    second = svc.create_milestone(project=project, actor=office.chief, name="Travaux", due_date=dt.date(2026, 4, 1))
    third = svc.create_milestone(project=project, actor=office.chief, name="Réception", due_date=dt.date(2026, 6, 1))
    assert (first.order, second.order, third.order) == (1, 2, 3)
    ordered = svc.reorder_milestones(project=project, actor=office.chief,
                                     milestone_ids=[third.pk, first.pk, second.pk])
    assert [m.pk for m in ordered] == [third.pk, first.pk, second.pk]
    assert [m.order for m in ordered] == [1, 2, 3]


def test_a06_mark_reached_and_missed(office):
    project = svc.activate_project(project=office.make(), actor=office.chief)
    milestone = svc.create_milestone(project=project, actor=office.chief, name="Étude",
                                     due_date=dt.date(2026, 2, 1))
    milestone = svc.mark_milestone(milestone=milestone, actor=office.chief, status=M.REACHED)
    assert milestone.status == M.REACHED and milestone.reached_at is not None
    with pytest.raises(InvalidTransition):
        svc.mark_milestone(milestone=milestone, actor=office.chief, status=M.MISSED)


def test_a07_missed_requires_a_past_due_date_and_can_be_corrected(office):
    project = svc.activate_project(
        project=office.make(start_date=dt.date(2020, 1, 1), end_date=dt.date(2020, 12, 31)), actor=office.chief)
    milestone = svc.create_milestone(project=project, actor=office.chief, name="Étude",
                                     due_date=dt.date(2020, 6, 1))
    milestone = svc.mark_milestone(milestone=milestone, actor=office.chief, status=M.MISSED)
    assert milestone.status == M.MISSED
    milestone = svc.mark_milestone(milestone=milestone, actor=office.chief, status=M.REACHED)
    assert milestone.status == M.REACHED


def test_a05_milestone_cannot_precede_the_project_start(office):
    project = office.make()
    with pytest.raises(ValidationError):
        svc.create_milestone(project=project, actor=office.chief, name="Trop tôt",
                             due_date=dt.date(2025, 12, 1))


# ── A06 — tasks ──────────────────────────────────────────────────────────────────────────
def test_a06_link_an_existing_task_once_and_unlink_keeps_it(office):
    project = svc.activate_project(project=office.make(), actor=office.chief)
    task = task_svc.create_task(actor=office.chief, entity_id=office.hall.id, title="Préparer le dossier")
    link = svc.link_task(project=project, actor=office.chief, task_id=task.pk)
    with pytest.raises(ValidationError):
        svc.link_task(project=project, actor=office.chief, task_id=task.pk)
    svc.unlink_task(link=link, actor=office.chief)
    assert Task.objects.filter(pk=task.pk).exists()


def test_a06_task_of_another_entity_is_refused(office):
    project = office.make()
    foreign = task_svc.create_task(actor=office.outsider, entity_id=office.other.id, title="Tâche de Yaoundé")
    with pytest.raises(ValidationError) as e:
        svc.link_task(project=project, actor=office.chief, task_id=foreign.pk)
    assert "task_id" in e.value.message_dict


def test_a06_create_task_through_module_12_sets_the_source(office):
    project = office.make()
    link = svc.create_task(project=project, actor=office.chief, title="Étude technique",
                           due_on=dt.date(2026, 3, 1))
    assert (link.task.source_type, link.task.source_id) == ("projects.project", str(project.pk))
    assert link.task.entity_id == office.hall.id


# ── A09 / A10 — budget entries ───────────────────────────────────────────────────────────
def test_a09_record_expense_and_overrun(office):
    project = office.make(budget_amount=1000)
    svc.record_expense(project=project, actor=office.chief, incurred_on=dt.date(2026, 2, 1),
                       label="Ciment", amount=400)
    svc.record_expense(project=project, actor=office.chief, incurred_on=None, label="Sable", amount=700)
    assert project.budget_entries.count() == 2
    assert sum(e.amount for e in project.budget_entries.all()) == Decimal("1100")


def test_a09_expense_requires_change_budget_and_positive_amount(office):
    project = office.make()
    with pytest.raises(PermissionDenied):
        svc.record_expense(project=project, actor=office.agent, incurred_on=None, label="X", amount=10)
    with pytest.raises(ValidationError):
        svc.record_expense(project=project, actor=office.chief, incurred_on=None, label="X", amount=0)


# ── A13 / A14 ────────────────────────────────────────────────────────────────────────────
def test_a13_close_refused_with_open_tasks_then_definitive(office):
    project = svc.activate_project(project=office.make(), actor=office.chief)
    link = svc.create_task(project=project, actor=office.chief, title="Rapport")
    with pytest.raises(ValidationError):
        svc.close_project(project=project, actor=office.chief)
    task_svc.complete_task(task=link.task, actor=office.chief)
    project = svc.close_project(project=project, actor=office.chief)
    assert project.status == S.CLOSED and project.closed_at is not None
    with pytest.raises(InvalidTransition):
        svc.update_project(project=project, actor=office.chief, changes={"name": "X"})


def test_a14_cancel_requires_a_reason_and_cancels_open_tasks(office):
    project = svc.activate_project(project=office.make(), actor=office.chief)
    link = svc.create_task(project=project, actor=office.chief, title="Rapport")
    with pytest.raises(ValidationError):
        svc.cancel_project(project=project, actor=office.chief, reason="")
    project = svc.cancel_project(project=project, actor=office.chief, reason="Marché attribué ailleurs")
    assert project.status == S.CANCELLED and project.cancelled_at is not None
    link.task.refresh_from_db()
    assert link.task.status == Task.Status.CANCELLED


def test_a14_head_with_unit_scope_cannot_cancel_a_project_of_another_unit(office):
    project = svc.activate_project(project=office.make(), actor=office.chief)
    with pytest.raises(PermissionDenied):
        svc.cancel_project(project=project, actor=office.head, reason="Non")
