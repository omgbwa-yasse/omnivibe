"""Module 34 — requisitions, openings, candidates, pipeline, evaluations, offers, hire, privacy, API."""
import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from modules.hr.models import Contract, Employee
from modules.recruitment import defaults
from modules.recruitment.guards import DeletionRefused
from modules.recruitment.models import (
    Application,
    Candidate,
    CandidateMessage,
    Consent,
    JobOffer,
    MessageTemplate,
    Opening,
    Source,
    StageMove,
)
from modules.recruitment.services import (
    applications,
    candidates,
    evaluations,
    interviews,
    offers,
    openings,
    reports,
    requisitions,
    scheduled,
)
from modules.recruitment.settings import has_pipeline
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting

from .conftest import api_as

TODAY = timezone.localdate()


def approved_requisition(t, salary="300000", out_of_plan=False):
    r = requisitions.save_requisition(actor=t.boss, entity_id=t.hq.pk, data={
        "job": t.job, "unit": t.finance, "reason": t.creation, "headcount": 1, "salary": Decimal(salary),
        "out_of_plan": out_of_plan})
    requisitions.requisition_action(actor=t.boss, requisition=r, action="submit")
    r = requisitions.requisition_action(actor=t.recruiter, requisition=r, action="validate")
    if r.status == "hr_ok":
        r = requisitions.requisition_action(actor=t.director, requisition=r, action="approve")
    return r


def opening_for(t, **kw):
    set_setting("recruitment", "requisition.direction_threshold", "500000", actor=t.rec_admin, target_id=t.hq.pk)
    r = approved_requisition(t, **kw)
    o = openings.create_opening(actor=t.recruiter, entity_id=t.hq.pk, data={"scorecard": t.scorecard},
                                template=t.pipeline, requisition=r, panel=[t.juror.pk])
    return openings.opening_action(actor=t.recruiter, opening=o, action="publish")


def candidate(t, last="NGONO", email="ngono@example.cm", phone="+237 690 00 00 01"):
    return candidates.save_candidate(actor=t.recruiter, entity_id=t.hq.pk,
                                     data={"last_name": last, "first_names": "Paul", "email": email, "phone": phone})


def stage(o, role, n=0):
    return list(o.stages.filter(role=role))[n]


# ── F20, C01 ────────────────────────────────────────────────────────────────────────────────
def test_f20_defaults_idempotent_and_c01(rec):
    assert defaults.install(rec.hq.pk) == {}
    assert has_pipeline(rec.hq.pk)
    assert [s.role for s in rec.pipeline.stages.all()][-2:] == ["offer", "hired"]
    with pytest.raises(DeletionRefused):
        Source.objects.get(entity=rec.hq, code="FNE").delete()


# ── F01, RG01, RG02 ─────────────────────────────────────────────────────────────────────────
def test_f01_requisition_flow_rg01_rg02(rec):
    with pytest.raises(PermissionDenied):                       # manager of Finance, not of Technique
        requisitions.save_requisition(actor=rec.boss, entity_id=rec.hq.pk, data={
            "job": rec.job, "unit": rec.tech, "reason": rec.creation})
    r = requisitions.save_requisition(actor=rec.boss, entity_id=rec.hq.pk, data={
        "job": rec.job, "unit": rec.finance, "reason": rec.creation, "out_of_plan": True})
    assert r.number.startswith(f"DR-{TODAY.year}-")
    requisitions.requisition_action(actor=rec.boss, requisition=r, action="submit")
    r = requisitions.requisition_action(actor=rec.director, requisition=r, action="validate")
    assert r.status == "hr_ok"                                   # out of plan → direction
    with pytest.raises(PermissionDenied):                         # RG02: the validator cannot approve
        requisitions.requisition_action(actor=rec.director, requisition=r, action="approve")
    with pytest.raises(PermissionDenied):                         # recruiter validates only
        requisitions.requisition_action(actor=rec.boss, requisition=r, action="approve")
    holder_ok = rec.recruiter
    r = requisitions.requisition_action(actor=holder_ok, requisition=r, action="approve")
    assert r.status == "approved"
    with pytest.raises(InvalidTransition):
        requisitions.save_requisition(actor=rec.boss, entity_id=rec.hq.pk, data={"headcount": 2}, requisition=r)


# ── F02, F03, RG03, P03 ─────────────────────────────────────────────────────────────────────
def test_f02_opening_from_requisition_pipeline_copied(rec):
    with pytest.raises(ValidationError):                         # P03 off: a requisition is required
        openings.create_opening(actor=rec.recruiter, entity_id=rec.hq.pk,
                                data={"title": "X", "job": rec.job, "unit": rec.finance}, template=rec.pipeline)
    o = opening_for(rec)
    assert o.number.startswith(f"OF-{TODAY.year}-") and o.title == "Comptable" and o.status == "published"
    assert o.stages.count() == 6
    with pytest.raises(ValidationError):
        openings.save_pipeline(actor=rec.rec_admin, entity_id=rec.hq.pk, code="BAD", name="Bad",
                               stages=[{"name": "A", "role": "screening"}, {"name": "B", "role": "hired"},
                                       {"name": "C", "role": "offer"}])


# ── F05, RG04, RG13 ─────────────────────────────────────────────────────────────────────────
def test_f05_duplicates_rg04_and_documents_rg13(rec):
    c = candidate(rec)
    with pytest.raises(ValidationError) as err:
        candidates.save_candidate(actor=rec.recruiter, entity_id=rec.hq.pk,
                                  data={"last_name": "AUTRE", "email": "NGONO@Example.cm"})
    assert "duplicate" in err.value.message_dict
    with pytest.raises(ValidationError):                         # same phone, other format
        candidates.save_candidate(actor=rec.recruiter, entity_id=rec.hq.pk,
                                  data={"last_name": "AUTRE", "phone": "690000001"})
    candidates.save_candidate(actor=rec.recruiter, entity_id=rec.hq.pk, confirm_not_duplicate="homonyme",
                              data={"last_name": "AUTRE", "email": "ngono@example.cm"})
    assert Consent.objects.filter(candidate=c, scope="application").exists()
    with pytest.raises(ValidationError):
        candidates.add_document(actor=rec.recruiter, candidate=c,
                                upload=SimpleUploadedFile("cv.exe", b"MZ", content_type="application/octet-stream"))
    d = candidates.add_document(actor=rec.recruiter, candidate=c,
                                upload=SimpleUploadedFile("cv.pdf", b"%PDF-1.4", content_type="application/pdf"))
    assert d.size == 8
    with pytest.raises(DeletionRefused):
        c.delete()


# ── F07, F08, RG06, RG07, RG14 ──────────────────────────────────────────────────────────────
def test_f07_f08_apply_and_move(rec, events, django_capture_on_commit_callbacks):
    o = opening_for(rec)
    c = candidate(rec)
    a = applications.apply(actor=rec.recruiter, opening=o, candidate=c)
    assert a.stage.name == "Nouvelle" and a.moves.count() == 1
    with pytest.raises(ValidationError):                         # RG06
        applications.apply(actor=rec.recruiter, opening=o, candidate=c)
    with pytest.raises(ValidationError):                         # RG07
        applications.move(actor=rec.recruiter, application=a, stage=stage(o, "offer"))
    with django_capture_on_commit_callbacks(execute=True):
        applications.move(actor=rec.recruiter, application=a, stage=stage(o, "interview"))
    assert any(e == "recruitment.application_moved" for e, _p in events)
    with pytest.raises(PermissionDenied):                        # the jury does not manage the pipeline
        applications.move(actor=rec.juror, application=a, stage=stage(o, "screening"))
    o.deadline = TODAY - dt.timedelta(days=1)
    o.save()
    applications.apply(actor=rec.recruiter, opening=o, candidate=candidate(rec, "MBALLA", "m@example.cm", ""))
    set_setting("recruitment", "applications.after_deadline", False, actor=rec.rec_admin, target_id=rec.hq.pk)
    with pytest.raises(ValidationError):                         # RG14
        applications.apply(actor=rec.recruiter, opening=o, candidate=candidate(rec, "ABENA", "a@example.cm", ""))


# ── F09, RG08, S10 ──────────────────────────────────────────────────────────────────────────
def test_f09_bulk_reject_with_message_rg08(rec):
    o = opening_for(rec)
    apps_ = [applications.apply(actor=rec.recruiter, opening=o,
                                candidate=candidate(rec, f"C{i}", f"c{i}@example.cm", "")) for i in range(20)]
    with pytest.raises(ValidationError):                         # P10: a message is required
        applications.reject(actor=rec.recruiter, application=apps_[0], reason=rec.profile)
    tpl = MessageTemplate.objects.get(entity=rec.hq, code="REJECT_SCREEN")
    n = applications.bulk(actor=rec.recruiter, applications=apps_, action="reject", reason=rec.profile,
                          template=tpl)
    assert n == 20
    assert CandidateMessage.objects.filter(application__opening=o).count() == 20
    assert StageMove.objects.filter(application__opening=o, status="rejected").count() == 20
    msg = CandidateMessage.objects.filter(application=apps_[0]).first()
    assert "Comptable" in msg.body and "{{" not in msg.body
    a = applications.reopen(actor=rec.recruiter, application=apps_[0])
    assert a.status == "open"


# ── F11–F13, RG09, D2 ───────────────────────────────────────────────────────────────────────
def test_f13_weighted_score_and_blind_jury(rec):
    o = opening_for(rec)
    o.scorecard = evaluations.save_scorecard(actor=rec.rec_admin, entity_id=rec.hq.pk, code="TWO", name="Deux",
                                             criteria=[{"label": "Technique", "weight": 2},
                                                       {"label": "Communication", "weight": 1}])[0]
    o.save()
    a = applications.apply(actor=rec.recruiter, opening=o, candidate=candidate(rec))
    start = timezone.now() + dt.timedelta(days=2)
    iv, busy = interviews.plan(actor=rec.recruiter, application=a, starts_at=start)
    assert busy == [] and iv.panelists.filter(user=rec.juror).exists()
    _iv2, busy = interviews.plan(actor=rec.recruiter, application=a, starts_at=start + dt.timedelta(minutes=15))
    assert busy == [rec.juror.pk]                                # conflict = warning
    assert "BEGIN:VEVENT" in interviews.ics(iv)
    c1, c2 = list(o.scorecard.criteria.all())
    ev = evaluations.evaluate(actor=rec.recruiter, application=a, scores={str(c1.pk): 4, str(c2.pk): 2},
                              recommendation="yes", submit=True)
    assert ev.overall == Decimal("3.33")
    with pytest.raises(InvalidTransition):
        evaluations.evaluate(actor=rec.recruiter, application=a, scores={str(c1.pk): 5})
    view = evaluations.summary(actor=rec.juror, application=a)
    assert view["hidden"] == 1 and view["shown"] == []           # D2
    evaluations.evaluate(actor=rec.juror, application=a, scores={str(c1.pk): 3, str(c2.pk): 3},
                         recommendation="no", submit=True)
    assert len(evaluations.summary(actor=rec.juror, application=a)["shown"]) == 2
    with pytest.raises(PermissionDenied):
        evaluations.evaluate(actor=rec.alice_user, application=a, scores={})
    assert evaluations.criterion_warnings("Âge inférieur à 35 ans") == ["âge"]


# ── F14, F15, D1, D3, RG10, RG12 ────────────────────────────────────────────────────────────
def test_f14_f15_offer_approval_and_hire(rec, events, django_capture_on_commit_callbacks):
    o = opening_for(rec, salary="300000")
    a = applications.apply(actor=rec.recruiter, opening=o, candidate=candidate(rec))
    other = applications.apply(actor=rec.recruiter, opening=o,
                               candidate=candidate(rec, "OTHER", "o@example.cm", ""))
    offer = offers.save_offer(actor=rec.recruiter, application=a, data={
        "salary": Decimal("350000"), "start_on": TODAY + dt.timedelta(days=30), "contract_type_code": "CDI"})
    assert offer.respond_by == TODAY + dt.timedelta(days=7)      # P13
    offer = offers.offer_action(actor=rec.recruiter, offer=offer, action="submit")
    assert offer.status == "pending_approval"                    # above the indicative salary (D3)
    with pytest.raises(PermissionDenied):
        offers.offer_action(actor=rec.recruiter, offer=offer, action="approve")
    offer = offers.offer_action(actor=rec.director, offer=offer, action="approve")
    with pytest.raises(InvalidTransition):                       # RG12
        offers.hire(actor=rec.recruiter, offer=offer, person={}, weekly_hours=Decimal("40"))
    offers.offer_action(actor=rec.recruiter, offer=offer, action="send",
                        template=MessageTemplate.objects.get(entity=rec.hq, code="OFFER"))
    a.refresh_from_db()
    assert a.stage.role == "offer"
    offer = offers.offer_action(actor=rec.recruiter, offer=offer, action="accept")
    with django_capture_on_commit_callbacks(execute=True):
        result = offers.hire(actor=rec.recruiter, offer=offer, weekly_hours=Decimal("40"), person={
            "sex": "1", "birth_date": dt.date(1995, 5, 5), "nationality": "CM", "employee_type_id": rec.etype.pk})
    e = Employee.objects.get(pk=result["employee_id"])
    assert e.status == "draft" and e.last_name == "NGONO"
    c = Contract.objects.get(pk=result["contract_id"])
    assert c.status == "draft" and c.base_salary == Decimal("350000") and c.job == rec.job
    a.refresh_from_db()
    o.refresh_from_db()
    assert a.status == "hired" and a.stage.role == "hired"
    assert o.status == "filled" and result["opening_filled"]     # RG10
    other.refresh_from_db()
    assert other.status == "open"                                # signalled, not refused
    assert any(ev == "recruitment.hired" for ev, _p in events)


def test_f14_offer_within_salary_needs_no_approval(rec):
    o = opening_for(rec, salary="300000")
    a = applications.apply(actor=rec.recruiter, opening=o, candidate=candidate(rec))
    offer = offers.save_offer(actor=rec.recruiter, application=a, data={"salary": Decimal("280000"),
                                                                        "start_on": TODAY})
    assert offers.offer_action(actor=rec.recruiter, offer=offer, action="submit").status == "approved"
    offers.offer_action(actor=rec.recruiter, offer=offer, action="send")
    offer.refresh_from_db()
    offers.offer_action(actor=rec.recruiter, offer=offer, action="decline")
    a.refresh_from_db()
    assert a.status == "withdrawn"


# ── F04, D5 ─────────────────────────────────────────────────────────────────────────────────
def test_f04_internal_application_manager_informed_at_interview(rec, events, django_capture_on_commit_callbacks):
    o = opening_for(rec)
    o.internal = True
    o.save()
    a = applications.apply_internal(actor=rec.bob_user, opening=o)
    assert a.internal and a.candidate.employee_id == rec.bob.pk
    with pytest.raises(PermissionDenied):
        applications.apply_internal(actor=rec.recruiter, opening=o)   # not an employee
    with django_capture_on_commit_callbacks(execute=True):
        applications.move(actor=rec.recruiter, application=a, stage=stage(o, "screening", 1))
        applications.move(actor=rec.recruiter, application=a, stage=stage(o, "interview"))
    alerts = [p for e, p in events if e == "recruitment.alert" and "interviewed" in str(p.get("title"))]
    assert len(alerts) == 1
    applications.withdraw(actor=rec.bob_user, application=a)
    ref = applications.refer(actor=rec.alice_user, opening=o, data={"last_name": "AMI", "email": "ami@example.cm"})
    assert ref.source.code == "REFERRAL" and ref.referrer == rec.alice_user


# ── F06, RG05, F21 ──────────────────────────────────────────────────────────────────────────
def test_f06_anonymisation_after_retention(rec):
    o = opening_for(rec)
    old = candidate(rec)
    a = applications.apply(actor=rec.recruiter, opening=o, candidate=old)
    applications.reject(actor=rec.recruiter, application=a, reason=rec.profile,
                        template=MessageTemplate.objects.get(entity=rec.hq, code="REJECT_SCREEN"))
    data = candidates.export(actor=rec.recruiter, candidate=old)
    assert data["applications"][0]["status"] == "rejected" and "evaluations" not in data["applications"][0]
    kept = candidate(rec, "POOL", "pool@example.cm", "")
    candidates.add_consent(actor=rec.recruiter, candidate=kept, scope="pool")
    Candidate.objects.filter(pk__in=[old.pk, kept.pk]).update(
        last_activity_at=timezone.now() - dt.timedelta(days=25 * 31))
    out = scheduled.run_daily()
    assert out["anonymized"] == 1
    old.refresh_from_db()
    assert old.anonymized_at and old.email == "" and old.last_name == "ANONYME"
    assert Application.objects.filter(candidate=old).count() == 1          # statistics kept
    assert reports.funnel(rec.hq.pk)["rows"]


def test_scheduled_expires_offers(rec):
    o = opening_for(rec)
    a = applications.apply(actor=rec.recruiter, opening=o, candidate=candidate(rec))
    offer = offers.save_offer(actor=rec.recruiter, application=a, data={"salary": Decimal("1"), "start_on": TODAY,
                                                                        "respond_by": TODAY})
    offers.offer_action(actor=rec.recruiter, offer=offer, action="submit")
    offers.offer_action(actor=rec.recruiter, offer=offer, action="send")
    assert scheduled.run_daily(TODAY + dt.timedelta(days=1))["expired"] == 1
    assert JobOffer.objects.get(pk=offer.pk).status == "expired"


# ── Reports ─────────────────────────────────────────────────────────────────────────────────
def test_reports_r01_to_r06(rec):
    o = opening_for(rec)
    for i in range(3):
        applications.apply(actor=rec.recruiter, opening=o, candidate=candidate(rec, f"R{i}", f"r{i}@example.cm", ""))
    rows = reports.funnel(rec.hq.pk, opening_id=o.pk)["rows"]
    assert rows[0]["applications"] == 3 and rows[0]["rate"] == 100.0
    for name in reports.REPORTS:
        assert "columns" in reports.run(name, rec.hq.pk)


# ── API, cloisonnement ──────────────────────────────────────────────────────────────────────
def test_api_flow_and_isolation(rec):
    o = opening_for(rec)
    api = api_as(rec.recruiter)
    q = f"?entity={rec.hq.pk}"
    assert api.get(f"/api/v1/recruitment/me{q}").json()["rights"]["manage"]
    lists = api.get(f"/api/v1/recruitment/lists{q}").json()
    assert lists["pipelines"][0]["stages"]
    r = api.post(f"/api/v1/recruitment/openings/{o.pk}/applications",
                 {"last_name": "API", "email": "api@example.cm"}, format="json")
    assert r.status_code == 201, r.content
    app_id = r.json()["id"]
    detail = api.get(f"/api/v1/recruitment/openings/{o.pk}").json()
    assert detail["applications"][0]["id"] == app_id and detail["can_manage"]
    r = api.post(f"/api/v1/recruitment/applications/{app_id}/move",
                 {"stage_id": detail["stages"][2]["id"]}, format="json")
    assert r.status_code == 200 and r.json()["stage"] == "Entretien RH"
    assert api.get(f"/api/v1/recruitment/applications/{app_id}").json()["candidate_detail"]["email"] == \
        "api@example.cm"
    r = api.post(f"/api/v1/recruitment/applications/{app_id}/move",
                 {"stage_id": detail["stages"][4]["id"]}, format="json")
    assert r.status_code == 422
    assert api.get(f"/api/v1/recruitment/reports/funnel{q}&as=csv").status_code == 200
    assert api.get(f"/api/v1/recruitment/config{q}").json()["next_opening"].startswith("OF-")
    juror = api_as(rec.juror).get(f"/api/v1/recruitment/applications/{app_id}").json()
    assert "email" not in juror["candidate_detail"]                 # jury sees no contact data
    outsider = api_as(rec.outsider)
    assert outsider.get(f"/api/v1/recruitment/openings{q}").status_code == 404
    assert outsider.get(f"/api/v1/recruitment/applications/{app_id}").status_code == 404
    stranger = api_as(rec.alice_user).get(f"/api/v1/recruitment/applications/{app_id}")
    assert stranger.status_code == 403
    assert api_as(rec.alice_user).get(f"/api/v1/recruitment/internal{q}").json()["employee"] is True
    assert Opening.objects.filter(pk=o.pk).exists()
