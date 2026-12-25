"""Services of module 118: the engagement from plan to closing, and its business rules."""
from __future__ import annotations

import datetime as dt
from unittest import mock

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.internal_audit import defaults
from modules.internal_audit import settings as conf
from modules.internal_audit.models import Audit, AuditableArea, AuditAction, ChecklistItem
from modules.internal_audit.selectors import (
    allowed_actions,
    report_actions,
    report_coverage,
    report_findings,
    report_plan,
    visible_audits,
)
from modules.internal_audit.services import audits as svc
from modules.internal_audit.services import fieldwork as work
from modules.internal_audit.services import followup as follow
from modules.internal_audit.services import references as refs
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

S = Audit.Status
TODAY = timezone.localdate()
SOON = TODAY + dt.timedelta(days=30)


def _to_reporting(co, a, *, findings=(("major", "Bons de commande non signés"),)):
    svc.start_audit(actor=co.auditor, audit=a)
    for c in a.checks.all():
        work.record_check(actor=co.auditor, check=c, result="conform")
    out = [work.add_finding(actor=co.auditor, audit=a, title=t, severity=sev, condition="Constat",
                            recommendation="Faire signer") for sev, t in findings]
    svc.set_opinion(actor=co.auditor, audit=a, opinion="needs_improvement", conclusion="À renforcer")
    svc.draft_report(actor=co.auditor, audit=a)
    return out


def test_defaults_and_checks(co):
    assert defaults.install(co.ent) == {"types": 0}
    assert co.ops.checklist and co.ops.prefix == "OPS"
    assert conf.has_type(co.ent.id) and conf.pattern_valid(co.ent.id) and conf.has_manager(co.ent.id)
    assert conf.has_area(co.ent.id) and not conf.has_area(co.other.id)


def test_f03_numbering_and_planned_event(co, django_capture_on_commit_callbacks):
    with mock.patch("modules.internal_audit.events.bus.publish") as pub, \
            django_capture_on_commit_callbacks(execute=True):
        a = co.audit(team_ids=[co.cae.pk])
    assert a.number == f"OPS-{TODAY.year}-001" and a.unit == co.purchasing and a.auditee == co.auditee
    ev, payload = pub.call_args_list[0].args
    assert ev == "internal_audit.audit_planned" and set(payload["recipient_ids"]) == {co.auditor.pk, co.auditee.pk}
    assert co.audit().number.endswith("-002")


def test_rg02_rg03_independence(co):
    with pytest.raises(ValidationError, match="own unit"):
        co.audit(team_ids=[co.buyer_auditor.pk])
    with pytest.raises(ValidationError, match="auditee cannot"):
        co.audit(team_ids=[co.auditee.pk])
    conf_patch = mock.patch.object(conf, "block_own_unit", return_value=False)
    with conf_patch:
        assert co.audit(team_ids=[co.buyer_auditor.pk]).team.filter(pk=co.buyer_auditor.pk).exists()
    with pytest.raises(PermissionDenied):
        co.audit(actor=co.auditor)
    with pytest.raises(ValidationError, match="end must follow"):
        co.audit(planned_start=SOON, planned_end=TODAY)


def test_f05_start_copies_the_programme(co):
    a = co.audit()
    with pytest.raises(PermissionDenied):
        svc.start_audit(actor=co.buyer_auditor, audit=a)        # not in the team
    svc.start_audit(actor=co.auditor, audit=a)
    a.refresh_from_db()
    assert a.status == S.FIELDWORK and a.checks.count() == len(co.ops.checklist)
    with pytest.raises(InvalidTransition):
        svc.start_audit(actor=co.auditor, audit=a)


def test_rg05_rg06_draft_report(co):
    a = co.audit()
    svc.start_audit(actor=co.auditor, audit=a)
    with pytest.raises(ValidationError, match="recommendation"):
        work.add_finding(actor=co.auditor, audit=a, title="Sans reco", severity="major")
    f1 = work.add_finding(actor=co.auditor, audit=a, title="Observation", severity="observation")
    f2 = work.add_finding(actor=co.auditor, audit=a, title="Écart", severity="minor", recommendation="Corriger")
    assert (f1.ref, f2.ref) == ("F1", "F2")
    svc.set_opinion(actor=co.auditor, audit=a, opinion="satisfactory")
    with pytest.raises(ValidationError, match="still to do"):
        svc.draft_report(actor=co.auditor, audit=a)
    for c in a.checks.all():
        work.record_check(actor=co.auditor, check=c, result="na")
    svc.draft_report(actor=co.auditor, audit=a)
    a.refresh_from_db()
    assert a.status == S.REPORTING and a.response_due_on == TODAY + dt.timedelta(days=15)


def test_rg11_visibility(co):
    a = co.audit()
    _to_reporting(co, a)
    a.refresh_from_db()
    assert a in visible_audits(co.auditee) and a not in visible_audits(co.committee)
    assert a not in visible_audits(co.outsider) and a not in visible_audits(co.buyer)
    assert "respond" in allowed_actions(co.auditee, a) and "check" not in allowed_actions(co.auditee, a)


def test_f08_rg07_rg08_responses_and_issue(co):
    a = co.audit()
    major, = _to_reporting(co, a)
    with pytest.raises(ValidationError, match="No response yet for: F1"):
        svc.issue_report(actor=co.cae, audit=a)
    with pytest.raises(ValidationError, match="risk is accepted"):
        follow.respond(actor=co.auditee, finding=major, agreed=False)
    follow.respond(actor=co.auditee, finding=major, agreed=True, response="D'accord")
    with pytest.raises(ValidationError, match="without an action: F1"):
        svc.issue_report(actor=co.cae, audit=a)
    with pytest.raises(ValidationError, match="member of the entity"):
        follow.add_action(actor=co.auditee, finding=major, description="x", owner_id=co.outsider.pk, due_on=SOON)
    follow.add_action(actor=co.auditee, finding=major, description="Circuit de signature", owner_id=co.buyer.pk,
                      due_on=SOON)
    with pytest.raises(PermissionDenied):
        svc.issue_report(actor=co.auditor, audit=a)
    svc.issue_report(actor=co.cae, audit=a)
    a.refresh_from_db()
    assert a.status == S.ISSUED and AuditableArea.objects.get(pk=co.area.pk).last_audit_on == TODAY
    assert a in visible_audits(co.committee) and a in visible_audits(co.buyer)


def test_risk_acceptance_needs_no_action(co):
    a = co.audit()
    major, = _to_reporting(co, a)
    follow.respond(actor=co.auditee, finding=major, agreed=False, response="Coût disproportionné")
    with pytest.raises(ValidationError, match="no action is expected"):
        follow.add_action(actor=co.auditee, finding=major, description="x", owner_id=co.buyer.pk, due_on=SOON)
    svc.issue_report(actor=co.cae, audit=a)


def test_f11_rg09_follow_up_and_closing(co):
    a = co.audit()
    major, = _to_reporting(co, a)
    follow.respond(actor=co.auditee, finding=major, agreed=True)
    x = follow.add_action(actor=co.auditee, finding=major, description="Circuit", owner_id=co.buyer.pk, due_on=SOON)
    svc.issue_report(actor=co.cae, audit=a)
    with pytest.raises(PermissionDenied):
        follow.implement_action(actor=co.auditee, action=x, evidence="Fait")
    follow.implement_action(actor=co.buyer, action=x, evidence="Circuit en place")
    with pytest.raises(ValidationError, match="not completed"):
        svc.close_audit(actor=co.cae, audit=a)
    with pytest.raises(ValidationError, match="reason"):
        follow.verify_action(actor=co.auditor, action=x, accepted=False)
    follow.verify_action(actor=co.auditor, action=x, accepted=False, note_text="Preuve insuffisante")
    assert AuditAction.objects.get(pk=x.pk).status == "open"
    follow.implement_action(actor=co.buyer, action=x, evidence="Procédure signée")
    follow.verify_action(actor=co.auditor, action=x, accepted=True)
    svc.close_audit(actor=co.cae, audit=a)
    assert Audit.objects.get(pk=a.pk).status == S.CLOSED


def test_cancel_and_forbidden_transitions(co):
    a = co.audit()
    with pytest.raises(ValidationError):
        svc.cancel_audit(actor=co.cae, audit=a, reason="")
    svc.cancel_audit(actor=co.cae, audit=a, reason="Réorganisation")
    with pytest.raises(InvalidTransition):
        svc.start_audit(actor=co.auditor, audit=a)
    b = co.audit()
    _to_reporting(co, b)
    with pytest.raises(InvalidTransition):
        svc.cancel_audit(actor=co.cae, audit=b, reason="Trop tard")


def test_f13_nonconformity_in_quality(co):
    a = co.audit()
    major, = _to_reporting(co, a, findings=(("major", "Fournisseurs non évalués"),))
    f = work.raise_nonconformity(actor=co.auditor, finding=major)
    from modules.quality.models import NonConformity
    nc = NonConformity.objects.get(number=f.nc_reference)
    assert nc.source == "audit" and nc.source_ref == f"internal_audit.finding:{major.id}" and nc.severity == "major"
    with pytest.raises(ValidationError, match="already exists"):
        work.raise_nonconformity(actor=co.auditor, finding=major)


def test_f12_daily_reminders(co, django_capture_on_commit_callbacks):
    a = co.audit()
    major, = _to_reporting(co, a)
    follow.respond(actor=co.auditee, finding=major, agreed=True)
    x = follow.add_action(actor=co.auditee, finding=major, description="Circuit", owner_id=co.buyer.pk,
                          due_on=TODAY + dt.timedelta(days=3))
    with mock.patch("modules.internal_audit.events.bus.publish") as pub, \
            django_capture_on_commit_callbacks(execute=True):
        assert follow.daily(TODAY) == {"reminders": 1, "overdue": 0, "responses": 0}
        assert follow.daily(TODAY) == {"reminders": 0, "overdue": 0, "responses": 0}
        assert follow.daily(TODAY + dt.timedelta(days=4))["overdue"] == 1
    assert {c.args[0] for c in pub.call_args_list} == {"internal_audit.action_reminder",
                                                       "internal_audit.action_overdue"}
    b = co.audit()
    _to_reporting(co, b)
    assert follow.daily(TODAY + dt.timedelta(days=16))["responses"] == 1
    assert AuditAction.objects.get(pk=x.pk).last_reminder == TODAY + dt.timedelta(days=16)   # still overdue


def test_plans_and_reports(co):
    plan = refs.create_plan(actor=co.cae, entity_id=co.ent.id, year=TODAY.year, title="Plan")
    with pytest.raises(ValidationError, match="already exists"):
        refs.create_plan(actor=co.cae, entity_id=co.ent.id, year=TODAY.year)
    with pytest.raises(ValidationError, match="at least one audit"):
        refs.approve_plan(actor=co.cae, plan=plan)
    a = co.audit(plan_id=plan.id)
    co.audit(plan_id=plan.id)
    refs.approve_plan(actor=co.cae, plan=plan)
    major, = _to_reporting(co, a)
    follow.respond(actor=co.auditee, finding=major, agreed=True)
    follow.add_action(actor=co.auditee, finding=major, description="x", owner_id=co.buyer.pk, due_on=SOON)
    svc.issue_report(actor=co.cae, audit=a)
    r = report_plan(co.ent.id, TODAY.year)
    assert r["planned"] == 2 and r["done"] == 1 and r["completion"] == 50.0 and r["plan_status"] == "approved"
    assert report_findings(co.ent.id, TODAY, TODAY)["by_severity"] == {"major": 1}
    assert report_actions(co.ent.id)["open"] == 1
    refs.save_area(actor=co.cae, entity_id=co.ent.id, code="it", labels={"fr": "SI"}, risk="critical")
    cov = report_coverage(co.ent.id)
    assert cov["total"] == 2 and cov["areas"][0]["code"] == "it" and cov["never"] == 1


def test_references_rules(co):
    with pytest.raises(PermissionDenied):
        refs.save_type(actor=co.auditor, entity_id=co.ent.id, code="x", labels={"fr": "X"}, prefix="X")
    t = refs.save_type(actor=co.cae, entity_id=co.ent.id, code="hse", labels={"fr": "HSE"}, prefix="hse",
                       checklist="Q1\n\nQ2")
    assert t.prefix == "HSE" and t.checklist == ["Q1", "Q2"]
    with pytest.raises(ValidationError, match="Between 1 and 120"):
        refs.save_area(actor=co.cae, entity_id=co.ent.id, code="z", labels={"fr": "Z"}, cycle_months=0)


def test_working_papers_are_team_only(co):
    a = co.audit()
    svc.start_audit(actor=co.auditor, audit=a)
    c = a.checks.first()
    with pytest.raises(PermissionDenied):
        work.record_check(actor=co.auditee, check=c, result="conform")
    work.record_check(actor=co.auditor, check=c, result="nonconform", notes="3 BC sur 10 sans visa")
    assert ChecklistItem.objects.get(pk=c.pk).tested_by == co.auditor

