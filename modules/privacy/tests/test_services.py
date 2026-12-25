"""Services of module 125: record of processing, impact assessments, requests, breaches, reminders, erasure."""
from __future__ import annotations

import datetime as dt
from unittest import mock

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.contacts.models import Contact
from modules.privacy import defaults, discovery
from modules.privacy import settings as conf
from modules.privacy.models import Breach, Processing, SubjectRequest
from modules.privacy.selectors import (
    report_breaches,
    report_registry,
    report_requests,
    visible_breaches,
    visible_processings,
    visible_requests,
)
from modules.privacy.services import breaches as brs
from modules.privacy.services import followup
from modules.privacy.services import registry as reg
from modules.privacy.services import requests as reqs
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

TODAY = timezone.localdate()


def test_defaults_and_checks(co):
    assert defaults.install(co.ent) == {"categories": 0}
    assert co.cat["health"].sensitive and not co.cat["identity"].sensitive
    assert conf.patterns_valid(co.ent.id) and conf.has_categories(co.ent.id) and conf.has_dpo(co.ent.id)
    assert not conf.has_processing(co.ent.id)


def test_f02_record_and_activation_rules(co):
    p = co.processing()
    assert p.number == "TRT-0001" and p.status == "draft"
    assert co.processing(name="Recrutement").number == "TRT-0002"
    with pytest.raises(ValidationError, match="legal basis"):
        co.processing(legal_basis="")
    with pytest.raises(PermissionDenied):
        co.processing(actor=co.correspondent)
    reg.update_processing(actor=co.dpo, processing=p, transfer_countries="France")
    with pytest.raises(ValidationError, match="safeguard"):
        reg.activate_processing(actor=co.dpo, processing=p)
    reg.update_processing(actor=co.dpo, processing=p, transfer_safeguard="Clauses contractuelles types")
    p = reg.activate_processing(actor=co.dpo, processing=p)
    assert p.status == "active" and p.next_review_on == reg.add_months(TODAY, 12)
    assert conf.has_processing(co.ent.id)
    with pytest.raises(ValidationError, match="retention"):
        reg.update_processing(actor=co.dpo, processing=p, retention="")
    reg.retire_processing(actor=co.dpo, processing=p, reason="Paie externalisée")
    with pytest.raises(InvalidTransition):
        reg.update_processing(actor=co.dpo, processing=p, name="x")


def test_rg03_rg12_impact_assessment(co):
    p = co.processing(name="Médecine du travail", category_ids=[co.cat["health"].id])
    with pytest.raises(ValidationError, match="impact assessment"):
        reg.activate_processing(actor=co.dpo, processing=p)
    reg.save_dpia(actor=co.hr_head, processing=p, necessity="Obligation légale", risks="Divulgation")
    with pytest.raises(ValidationError, match="Complete"):
        reg.submit_dpia(actor=co.hr_head, processing=p)
    reg.save_dpia(actor=co.dpo, processing=p, necessity="Obligation légale", risks="Divulgation",
                  measures="Accès restreint", residual_risk="high")
    reg.submit_dpia(actor=co.dpo, processing=p)
    with pytest.raises(ValidationError, match="author cannot"):
        reg.review_dpia(actor=co.dpo, processing=p, accepted=True)
    with pytest.raises(ValidationError, match="prior consultation"):
        reg.review_dpia(actor=co.dpo2, processing=p, accepted=True)
    reg.review_dpia(actor=co.dpo2, processing=p, accepted=False, note="Cocher la consultation")
    reg.save_dpia(actor=co.dpo, processing=p, necessity="Obligation légale", risks="Divulgation",
                  measures="Accès restreint", residual_risk="high", prior_consultation=True)
    reg.submit_dpia(actor=co.dpo, processing=p)
    a = reg.review_dpia(actor=co.dpo2, processing=p, accepted=True)
    assert a.status == "validated" and a.version == 1
    assert reg.activate_processing(actor=co.dpo, processing=p).status == "active"
    assert reg.save_dpia(actor=co.dpo, processing=p, necessity="Révision").version == 2   # a revision is a new version


def test_visibility(co):
    p = co.processing()
    assert p in visible_processings(co.hr_head) and p in visible_processings(co.management)
    assert p not in visible_processings(co.employee) and p not in visible_processings(co.outsider)
    r = reqs.create_request(actor=co.dpo, entity_id=co.ent.id, kind="access", requester_name="Jean Ndzi")
    assert r not in visible_requests(co.correspondent) and r not in visible_requests(co.management)
    reqs.assign_request(actor=co.dpo, request=r, handler_id=co.correspondent.pk)
    assert r in visible_requests(co.correspondent)
    b = brs.declare_breach(actor=co.employee, entity_id=co.ent.id, title="Clé USB perdue", description="Fichier paie")
    assert b in visible_breaches(co.employee) and b in visible_breaches(co.dpo)
    assert b not in visible_breaches(co.hr_head)


def test_f05_f08_request_lifecycle(co, django_capture_on_commit_callbacks):
    with mock.patch("modules.privacy.events.bus.publish") as pub, django_capture_on_commit_callbacks(execute=True):
        r = reqs.create_request(actor=co.dpo, entity_id=co.ent.id, kind="access", requester_name="Jean Ndzi",
                                requester_contact="jean@example.cm", received_on=TODAY - dt.timedelta(days=2))
        reqs.assign_request(actor=co.dpo, request=r, handler_id=co.correspondent.pk)
    assert r.number == f"DDP-{TODAY.year}-0001" and r.due_on == TODAY + dt.timedelta(days=28)
    ev = [c.args for c in pub.call_args_list]
    assert ev[1][0] == "privacy.request_assigned" and ev[1][1]["recipient_ids"] == [co.correspondent.pk]
    assert "Jean" not in ev[1][1]["title"]                                    # never the requester's identity
    with pytest.raises(ValidationError, match="allowed to handle"):
        reqs.assign_request(actor=co.dpo, request=r, handler_id=co.employee.pk)
    with pytest.raises(ValidationError, match="Verify"):
        reqs.answer_request(actor=co.correspondent, request=r, response="Voici vos données")
    reqs.verify_identity(actor=co.correspondent, request=r, method="Pièce présentée à l'accueil")
    with pytest.raises(ValidationError, match="Between 1 and 60"):
        reqs.extend_request(actor=co.correspondent, request=r, days=90, reason="Volume")
    reqs.extend_request(actor=co.correspondent, request=r, days=30, reason="Données dans 4 systèmes")
    with pytest.raises(ValidationError, match="already been extended"):
        reqs.extend_request(actor=co.correspondent, request=r, days=10, reason="x")
    r = reqs.answer_request(actor=co.correspondent, request=r, response="Export transmis")
    assert r.status == "answered" and r.due_on == TODAY + dt.timedelta(days=58)
    assert reqs.close_request(actor=co.correspondent, request=r).status == "closed"
    with pytest.raises(InvalidTransition):
        reqs.answer_request(actor=co.correspondent, request=r, response="x")


def test_objection_without_identity_and_rejection(co):
    r = reqs.create_request(actor=co.dpo, entity_id=co.ent.id, kind="objection", requester_name="Awa")
    assert reqs.answer_request(actor=co.dpo, request=r, response="Opposition enregistrée").status == "answered"
    r2 = reqs.create_request(actor=co.dpo, entity_id=co.ent.id, kind="erasure", requester_name="Paul")
    with pytest.raises(ValidationError, match="reason"):
        reqs.reject_request(actor=co.dpo, request=r2, reason="")
    assert reqs.reject_request(actor=co.dpo, request=r2, reason="Obligation légale de conservation").status == \
        "rejected"


def test_f07_discovery(co):
    Contact.objects.create(entity=co.ent, kind="person", name="Jean Ndzi", email="jean@example.cm")
    Contact.objects.create(entity=co.other, kind="person", name="Jean Ndzi", email="jean@example.cm")
    found = discovery.find(co.ent.id, email="JEAN@example.cm")
    assert [f["module"] for f in found] == ["contacts"] and found[0]["label"] == "Jean Ndzi"
    assert discovery.find(co.ent.id, email="not-an-email") == []


def test_f09_f10_breach(co, django_capture_on_commit_callbacks):
    found_at = timezone.now() - dt.timedelta(hours=80)
    with mock.patch("modules.privacy.events.bus.publish") as pub, django_capture_on_commit_callbacks(execute=True):
        b = brs.declare_breach(actor=co.employee, entity_id=co.ent.id, title="Fichier envoyé au mauvais destinataire",
                               description="Bulletins de paie", discovered_at=found_at)
    assert b.notify_deadline == found_at + dt.timedelta(hours=72)
    assert set(pub.call_args.args[1]["recipient_ids"]) == {co.dpo.pk, co.dpo2.pk}
    with pytest.raises(PermissionDenied):
        brs.assess_breach(actor=co.employee, breach=b, risk="risk", nature=["confidentiality"])
    with pytest.raises(ValidationError, match="Assess"):
        brs.close_breach(actor=co.dpo, breach=b)
    with pytest.raises(ValidationError, match="nature"):
        brs.assess_breach(actor=co.dpo, breach=b, risk="high", nature=["leak"])
    brs.assess_breach(actor=co.dpo, breach=b, risk="high", nature=["confidentiality"], subjects_count=12,
                      category_ids=[co.cat["financial"].id])
    with pytest.raises(ValidationError, match="supervisory authority"):
        brs.close_breach(actor=co.dpo, breach=b)
    with pytest.raises(ValidationError, match="late"):
        brs.notify_authority(actor=co.dpo, breach=b, reference="2026-114")
    brs.notify_authority(actor=co.dpo, breach=b, reference="2026-114", late_reason="Découverte un vendredi soir")
    with pytest.raises(ValidationError, match="Inform the data subjects"):
        brs.close_breach(actor=co.dpo, breach=b)
    brs.notify_subjects(actor=co.dpo, breach=b)
    assert brs.close_breach(actor=co.dpo, breach=b).status == "closed"
    r = report_breaches(co.ent.id, TODAY - dt.timedelta(days=5), TODAY)
    assert r["total"] == 1 and r["notified"] == 1 and r["on_time"] == 0


def test_breach_without_risk_closes_without_notification(co):
    b = brs.declare_breach(actor=co.dpo, entity_id=co.ent.id, title="Courriel chiffré perdu", description="x")
    brs.assess_breach(actor=co.dpo, breach=b, risk="none", nature=["availability"])
    assert brs.close_breach(actor=co.dpo, breach=b).status == "closed"
    with pytest.raises(PermissionDenied):
        brs.declare_breach(actor=co.management, entity_id=co.ent.id, title="x", description="y")


def test_f11_daily_and_f12_purge(co, django_capture_on_commit_callbacks):
    r = reqs.create_request(actor=co.dpo, entity_id=co.ent.id, kind="access", requester_name="Jean",
                            received_on=TODAY - dt.timedelta(days=23))           # due in 7 days
    late = reqs.create_request(actor=co.dpo, entity_id=co.ent.id, kind="access", requester_name="Awa",
                               received_on=TODAY - dt.timedelta(days=31))
    brs.declare_breach(actor=co.dpo, entity_id=co.ent.id, title="Intrusion", description="x",
                       discovered_at=timezone.now() - dt.timedelta(hours=60))
    p = reg.activate_processing(actor=co.dpo, processing=co.processing())
    Processing.objects.filter(pk=p.pk).update(next_review_on=TODAY - dt.timedelta(days=1))
    with mock.patch("modules.privacy.events.bus.publish"), django_capture_on_commit_callbacks(execute=True):
        assert followup.daily() == {"due_soon": 1, "overdue": 1, "breaches": 1, "reviews": 1, "purged": 0}
        assert followup.daily() == {"due_soon": 0, "overdue": 0, "breaches": 0, "reviews": 0, "purged": 0}
    reqs.reject_request(actor=co.dpo, request=late, reason="Identité non établie")
    reqs.close_request(actor=co.dpo, request=late)
    assert reqs.purge(TODAY + dt.timedelta(days=365 * 3 + 2)) == 1
    late.refresh_from_db()
    assert late.purged and late.requester_name == "" and late.number and late.status == "closed"
    assert SubjectRequest.objects.get(pk=r.pk).requester_name == "Jean"


def test_reports(co):
    reg.activate_processing(actor=co.dpo, processing=co.processing(transfer_countries="France",
                                                                   transfer_safeguard="CCT"))
    co.processing(name="Vidéosurveillance", category_ids=[co.cat["image"].id])
    r = report_registry(co.ent.id)
    assert r["active"] == 1 and r["draft"] == 1 and r["transfers"] == 1 and r["by_basis"] == {"legal_obligation": 1}
    req = reqs.create_request(actor=co.dpo, entity_id=co.ent.id, kind="access", requester_name="Jean")
    reqs.verify_identity(actor=co.dpo, request=req, method="Pièce")
    reqs.answer_request(actor=co.dpo, request=req, response="ok")
    rr = report_requests(co.ent.id, TODAY, TODAY)
    assert rr["received"] == 1 and rr["on_time_rate"] == 100.0 and rr["by_kind"] == {"access": 1}
    assert Breach.objects.count() == 0
