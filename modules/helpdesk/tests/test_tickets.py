"""Tickets: F01–F09, RG01–RG09, forbidden transitions."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.helpdesk import defaults
from modules.helpdesk.models import SlaRule, Ticket, TicketCategory
from modules.helpdesk.services import tickets as svc
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting

S = Ticket.Status


def test_defaults_idempotent(office):
    c = TicketCategory.objects.get(entity=office.ent, code="email")
    c.labels = {"fr": "Courriel"}
    c.save()
    assert defaults.install(office.ent) == {"categories": 0, "sla_rules": 0, "asset_types": 0}
    c.refresh_from_db()
    assert c.labels["fr"] == "Courriel"


@pytest.mark.parametrize("impact,urgency,expected", [
    ("high", "high", "critical"), ("high", "low", "high"), ("low", "high", "high"),
    ("medium", "medium", "medium"), ("medium", "low", "low"), ("low", "low", "low")])
def test_rg03_priority_matrix(impact, urgency, expected):
    assert svc.priority_of(impact, urgency) == expected


def test_f01_numbering_team_and_sla(office):
    before = timezone.now()
    t = office.ticket(impact="high", urgency="low")
    assert t.number.startswith("HD-") and t.number.endswith("00001")
    assert (t.priority, t.team, t.requester, t.status) == ("high", office.it, office.alice, S.NEW)
    assert dt.timedelta(hours=8) <= t.resolution_due - before < dt.timedelta(hours=8, minutes=1)   # general rule
    assert office.ticket().number.endswith("00002")


def test_f01_sla_category_rule_wins(office):
    SlaRule.objects.create(entity=office.ent, category=office.hardware, priority="low", response_hours=2,
                           resolution_hours=10)
    t = office.ticket()
    assert round((t.resolution_due - t.created_at).total_seconds() / 3600) == 10


def test_f01_title_required_and_foreign_asset_refused(office):
    from modules.helpdesk.services import inventory
    with pytest.raises(ValidationError):
        office.ticket(title=" ")
    pc = inventory.create_asset(actor=office.keeper, entity_id=office.ent.id, name="Portable", type_id=office.laptop.id)
    inventory.assign_asset(actor=office.keeper, asset=pc, user_id=office.bob.pk)
    with pytest.raises(ValidationError) as e:
        office.ticket(asset_id=pc.id)                       # alice does not hold it
    assert "asset_id" in e.value.message_dict
    assert office.ticket(actor=office.bob, asset_id=pc.id).asset == pc


def test_f02_assign_needs_right_and_member(office):
    t = office.ticket()
    with pytest.raises(PermissionDenied):
        svc.assign_ticket(actor=office.agent, ticket=t, assignee_id=office.agent.pk)
    with pytest.raises(ValidationError):
        svc.assign_ticket(actor=office.manager, ticket=t, assignee_id=office.outsider.pk)
    t = svc.assign_ticket(actor=office.manager, ticket=t, assignee_id=office.agent.pk)
    assert (t.status, t.assignee) == (S.ASSIGNED, office.agent)


def test_f02_p07_task_created_and_completed_on_resolve(office):
    from modules.tasks.models import Task
    set_setting("helpdesk", "ticket.create_task", True, actor=office.manager, target_id=office.ent.id)
    t = svc.assign_ticket(actor=office.manager, ticket=office.ticket(), assignee_id=office.agent.pk)
    task = Task.objects.get(pk=t.task_id)
    assert task.assignee == office.agent
    t = svc.start_ticket(actor=office.agent, ticket=t)
    svc.resolve_ticket(actor=office.agent, ticket=t, resolution="Barrette mémoire changée")
    task.refresh_from_db()
    assert task.status == "done"


def test_f03_rg05_start_is_first_response(office):
    t = svc.start_ticket(actor=office.agent, ticket=office.ticket())
    assert (t.status, t.assignee) == (S.IN_PROGRESS, office.agent) and t.first_response_at


def test_f03_rg05_public_agent_comment_is_first_response(office):
    t = office.ticket()
    svc.add_comment(actor=office.agent, ticket=t, body="Note", internal=True)
    t.refresh_from_db()
    assert t.first_response_at is None
    svc.add_comment(actor=office.agent, ticket=t, body="Je regarde.")
    t.refresh_from_db()
    assert t.first_response_at is not None


def test_f03_requester_cannot_write_internal(office):
    with pytest.raises(PermissionDenied):
        svc.add_comment(actor=office.alice, ticket=office.ticket(), body="x", internal=True)


def test_f03_stranger_cannot_comment(office):
    with pytest.raises(PermissionDenied):
        svc.add_comment(actor=office.bob, ticket=office.ticket(), body="x")


def test_f04_rg07_rg08_wait_then_requester_answer_resumes_and_extends(office):
    t = svc.start_ticket(actor=office.agent, ticket=office.ticket())
    due = t.resolution_due
    with pytest.raises(ValidationError):
        svc.wait_ticket(actor=office.agent, ticket=t, message="")
    t = svc.wait_ticket(actor=office.agent, ticket=t, message="Quel est le message d'erreur ?")
    Ticket.objects.filter(pk=t.pk).update(waiting_since=timezone.now() - dt.timedelta(hours=2))
    svc.add_comment(actor=office.alice, ticket=t, body="Écran bleu")
    t.refresh_from_db()
    assert t.status == S.IN_PROGRESS and t.waited_minutes >= 120
    assert t.resolution_due >= due + dt.timedelta(minutes=120)


def test_f05_resolve_needs_text(office):
    t = svc.start_ticket(actor=office.agent, ticket=office.ticket())
    with pytest.raises(ValidationError):
        svc.resolve_ticket(actor=office.agent, ticket=t, resolution="")
    assert svc.resolve_ticket(actor=office.agent, ticket=t, resolution="Redémarré").status == S.RESOLVED


def _resolved(office):
    t = svc.start_ticket(actor=office.agent, ticket=office.ticket())
    return svc.resolve_ticket(actor=office.agent, ticket=t, resolution="Câble remplacé")


def test_f06_requester_closes_and_rates(office):
    t = svc.close_ticket(actor=office.alice, ticket=_resolved(office), satisfaction=5, comment="Merci")
    assert (t.status, t.satisfaction) == (S.CLOSED, 5)


def test_f06_rating_range_and_only_requester(office):
    with pytest.raises(ValidationError):
        svc.close_ticket(actor=office.alice, ticket=_resolved(office), satisfaction=9)
    with pytest.raises(ValidationError):
        svc.close_ticket(actor=office.agent, ticket=_resolved(office), satisfaction=4)


def test_f06_rg09_auto_close(office):
    t = _resolved(office)
    Ticket.objects.filter(pk=t.pk).update(resolved_at=timezone.now() - dt.timedelta(days=8))
    fresh = _resolved(office)
    assert svc.auto_close() == 1
    t.refresh_from_db()
    fresh.refresh_from_db()
    assert (t.status, fresh.status) == (S.CLOSED, S.RESOLVED)


def test_f07_rg09_reopen_window(office):
    t = svc.close_ticket(actor=office.alice, ticket=_resolved(office))
    t = svc.reopen_ticket(actor=office.alice, ticket=t, reason="Ça recommence")
    assert (t.status, t.reopen_count) == (S.IN_PROGRESS, 1)
    t = svc.close_ticket(actor=office.alice, ticket=svc.resolve_ticket(actor=office.agent, ticket=t,
                                                                         resolution="Disque changé"))
    Ticket.objects.filter(pk=t.pk).update(closed_at=timezone.now() - dt.timedelta(days=15))
    t.refresh_from_db()
    with pytest.raises(ValidationError):
        svc.reopen_ticket(actor=office.alice, ticket=t, reason="Encore")


def test_f08_requester_cancels_only_new(office):
    t = office.ticket()
    assert svc.cancel_ticket(actor=office.alice, ticket=t, reason="Résolu seul").status == S.CANCELLED
    t2 = svc.start_ticket(actor=office.agent, ticket=office.ticket())
    with pytest.raises(PermissionDenied):
        svc.cancel_ticket(actor=office.alice, ticket=t2, reason="x")


@pytest.mark.parametrize("action", ["start", "resolve", "reopen"])
def test_forbidden_from_cancelled(office, action):
    t = svc.cancel_ticket(actor=office.alice, ticket=office.ticket(), reason="Doublon")
    kwargs = {"resolve": {"resolution": "x"}, "reopen": {"reason": "x"}}.get(action, {})
    with pytest.raises(InvalidTransition):
        getattr(svc, f"{action}_ticket")(actor=office.manager, ticket=t, **kwargs)


def test_configuration_checks(office):
    from omni.core.configuration import status
    assert {r.code: r.ok for r in status("helpdesk", office.ent.id)} == {"C01": True, "C02": True, "C03": True,
                                                                         "C04": True}
    assert not {r.code: r.ok for r in status("helpdesk", office.other.id)}["C04"]
