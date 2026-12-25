"""Rights (spec §13): allowed, refused, explicit deny, unit scope, sensitive fields, isolation, dates."""
from __future__ import annotations

import datetime as dt

import pytest
from django.utils import timezone

from modules.correspondence import permissions as P
from modules.correspondence.selectors import allowed_actions, visible_mails
from modules.correspondence.services import mail as svc
from omni.core.models import Assignment
from omni.core.permissions import PermissionDenied, has_perm

from .conftest import api_as


def test_clerk_registers_but_cannot_assign(town, register):
    mail = register()
    with pytest.raises(PermissionDenied):
        svc.assign_mail(mail=mail, unit_id=town.tech.id, actor=town.clerk)


def test_explicit_deny_beats_allow(town, register):
    """The mayor holds assign_mail and an explicit deny: the deny wins."""
    assert not has_perm(town.director, P.ASSIGN, entity_id=town.hall.id)
    with pytest.raises(PermissionDenied):
        svc.assign_mail(mail=register(), unit_id=town.tech.id, actor=town.director)


def test_unit_scope_head_only_sees_and_processes_own_unit(town, register, assigned):
    finance_mail = svc.assign_mail(mail=register(subject="Facture"), unit_id=town.finance.id, actor=town.chief)
    seen = set(visible_mails(town.head_tech).values_list("number", flat=True))
    assert assigned.number in seen and finance_mail.number not in seen
    with pytest.raises(PermissionDenied):
        svc.start_mail(mail=finance_mail, actor=town.head_tech)
    assert svc.start_mail(mail=assigned, actor=town.head_tech).status == "in_progress"


def test_isolation_between_entities(town, register):
    register()
    assert visible_mails(town.outsider).count() == 0
    with pytest.raises(PermissionDenied):
        svc.register_mail(actor=town.outsider, entity_id=town.hall.id, direction="in",
                          correspondent_id=town.ministry.id, subject="Intrusion")
    r = api_as(town.outsider).get(f"/api/v1/correspondence/mails?entity={town.hall.id}")
    assert r.status_code == 200 and r.json()["total"] == 0


def test_confidential_subject_masked_without_right(town, register):
    mail = register(subject="Enquête disciplinaire", summary="Détails", confidential=True)
    as_clerk = api_as(town.clerk).get(f"/api/v1/correspondence/mails/{mail.id}").json()
    as_chief = api_as(town.chief).get(f"/api/v1/correspondence/mails/{mail.id}").json()
    assert as_clerk["masked"] is True and as_clerk["subject"] != "Enquête disciplinaire" and as_clerk["summary"] == ""
    assert as_chief["masked"] is False and as_chief["subject"] == "Enquête disciplinaire"
    listed = api_as(town.clerk).get("/api/v1/correspondence/mails").json()["data"][0]
    assert listed["subject"] != "Enquête disciplinaire"


def test_rights_end_with_the_assignment(town, register):
    mail = register()
    Assignment.objects.filter(user=town.chief).update(ends_on=timezone.localdate() - dt.timedelta(days=1))
    with pytest.raises(PermissionDenied):
        svc.assign_mail(mail=mail, unit_id=town.tech.id, actor=town.chief)


def test_allowed_actions_follow_state_and_rights(town, register, assigned):
    assert allowed_actions(town.chief, register()) == ["assign", "set_due_date", "dismiss", "update"]
    assert allowed_actions(town.clerk, assigned) == ["update"]
    assert set(allowed_actions(town.head_tech, assigned)) == {"start", "answer"}
    assert allowed_actions(town.director, assigned) == []


def test_api_requires_authentication(client):
    assert client.get("/api/v1/correspondence/mails").status_code == 401


def test_api_returns_403_for_missing_right(town, register):
    mail = register()
    r = api_as(town.clerk).post(f"/api/v1/correspondence/mails/{mail.id}/assign", {"unit_id": town.tech.id},
                                format="json")
    assert r.status_code == 403 and r.json()["permission"] == P.ASSIGN
