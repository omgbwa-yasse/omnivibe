"""Module 129 — skills, gaps, needs, plan, sessions, closing, qualifications, evaluations, interface, API."""
import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.models import ProtectedError
from django.utils import timezone

from modules.training import defaults, interface
from modules.training.guards import DeletionRefused
from modules.training.models import (
    Certificate,
    Course,
    EmployeeSkill,
    Enrollment,
    Evaluation,
    JobSkillRequirement,
    Qualification,
    QualificationType,
    Session,
    SkillAssessment,
    SkillFamily,
    TrainingNeed,
    TrainingPlan,
)
from modules.training.services import (
    evaluations,
    handlers,
    history,
    needs,
    qualifications,
    scheduled,
    sessions,
    skills,
)
from modules.training.settings import has_scale, qualifications_confirmed
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import UserFactory

from .conftest import api_as

TODAY = timezone.localdate()
MONDAY = TODAY + dt.timedelta(days=7 - TODAY.weekday())


def new_session(t, course=None, days=2, cap=10, **kw):
    return sessions.create_session(actor=t.trn_officer, course=course or t.course, starts_on=MONDAY,
                                   ends_on=MONDAY + dt.timedelta(days=days - 1), capacity_max=cap,
                                   place="Salle 1", **kw)


def attend(t, s, enrollment, present: int):
    s.refresh_from_db()
    if s.status == "draft":
        sessions.session_action(actor=t.trn_officer, session=s, action="confirm")
    rows = [{"enrollment_id": enrollment.pk, "slot_id": sl.pk, "status": "present" if i < present else "absent"}
            for i, sl in enumerate(s.slots.all())]
    sessions.mark_attendance(actor=t.trn_officer, session=s, rows=rows)


# ── defaults, references ────────────────────────────────────────────────────────────────────
def test_t11_defaults_idempotent_and_checks(trn):
    assert defaults.install(trn.hq.pk) == {}
    assert has_scale(trn.hq.pk)
    QualificationType.objects.filter(entity=trn.hq, code="SST").update(is_active=True)
    assert not qualifications_confirmed(trn.hq.pk)          # C06: active example still marked VERIFY
    fam = SkillFamily.objects.get(entity=trn.hq, code="TECH")
    fam.name = "Technique (client)"
    fam.save()
    defaults.install(trn.hq.pk)
    fam.refresh_from_db()
    assert fam.name == "Technique (client)"                 # never overwritten


def test_t6_used_references_locked(trn):
    JobSkillRequirement.objects.create(entity=trn.hq, job=trn.job, skill=trn.excel, level=3)
    with pytest.raises((DeletionRefused, ProtectedError)):
        trn.excel.delete()
    with pytest.raises(DeletionRefused):
        SkillFamily.objects.get(entity=trn.hq, code="LANG").delete()       # delivered by default (is_system)


# ── F05 assessments, F04 gaps ───────────────────────────────────────────────────────────────
def test_f05_rg03_self_assessment_then_manager(trn):
    a = skills.assess(actor=trn.alice_user, employee=trn.alice, skill=trn.excel, level=2)
    assert a.status == SkillAssessment.Status.PROPOSED and not EmployeeSkill.objects.filter(employee=trn.alice).exists()
    with pytest.raises(PermissionDenied):                   # one cannot validate one's own assessment
        skills.decide(actor=trn.alice_user, assessment=a, approve=True)
    with pytest.raises(PermissionDenied):                   # manager of another unit
        skills.decide(actor=trn.line, assessment=a, approve=True)
    skills.decide(actor=trn.mgr, assessment=a, approve=True, level=3)
    assert EmployeeSkill.objects.get(employee=trn.alice, skill=trn.excel).level == 3
    with pytest.raises(ValidationError):                    # RG02: level outside the scale
        skills.assess(actor=trn.mgr, employee=trn.alice, skill=trn.excel, level=7)
    with pytest.raises(PermissionDenied):                   # bob is not in the Finance unit
        skills.assess(actor=trn.mgr, employee=trn.bob, skill=trn.excel, level=2)


def test_f04_gaps_matrix_and_rg06_needs(trn):
    JobSkillRequirement.objects.create(entity=trn.hq, job=trn.job, skill=trn.excel, level=3, critical=True)
    JobSkillRequirement.objects.create(entity=trn.hq, job=trn.job, skill=trn.sap, level=2)
    skills.assess(actor=trn.mgr, employee=trn.alice, skill=trn.excel, level=1)
    g = {r["code"]: r for r in skills.gaps(trn.alice)["skills"]}
    assert g["EXCEL"]["gap"] == 2 and g["SAP"]["gap"] == 2 and g["EXCEL"]["critical"]
    m = skills.matrix(trn.hq.pk, [trn.alice, trn.carol])
    assert m["rows"][0]["cells"][str(trn.excel.pk)]["level"] == 1
    employees = [trn.alice, trn.carol]
    assert skills.needs_from_gaps(actor=trn.trn_officer, entity_id=trn.hq.pk, employees=employees) == 2
    assert skills.needs_from_gaps(actor=trn.trn_officer, entity_id=trn.hq.pk, employees=employees) == 0  # RG06


# ── F11 needs, F12 plan ─────────────────────────────────────────────────────────────────────
def test_f11_request_circuit_p05(trn):
    n = needs.request_need(actor=trn.alice_user, employee=trn.alice, course=trn.course, reason="Reporting")
    assert n.status == "requested" and n.origin == "employee"
    with pytest.raises(ValidationError):                    # RG06 duplicate
        needs.request_need(actor=trn.alice_user, employee=trn.alice, course=trn.course)
    with pytest.raises(PermissionDenied):                   # another unit's manager
        needs.decide_need(actor=trn.line, need=n, approve=True)
    needs.decide_need(actor=trn.mgr, need=n, approve=True)
    assert n.status == "manager_ok"
    with pytest.raises(PermissionDenied):                   # second step belongs to the training officer
        needs.decide_need(actor=trn.mgr, need=n, approve=True)
    with pytest.raises(ValidationError):                    # rejection needs a reason
        needs.decide_need(actor=trn.trn_officer, need=n, approve=False)
    needs.decide_need(actor=trn.trn_officer, need=n, approve=True)
    assert n.status == "approved"
    set_setting("training", "requests.manager_approval", False, actor=UserFactory(is_superuser=True),
                target_id=trn.hq.pk)
    n2 = needs.request_need(actor=trn.alice_user, employee=trn.alice, skill=trn.sap)
    assert n2.status == "manager_ok"                        # P05 off: straight to the officer
    with pytest.raises(PermissionDenied):                   # alice cannot request for carol
        needs.request_need(actor=trn.alice_user, employee=trn.carol, course=trn.course)


def test_f12_plan_rg11(trn):
    plan = needs.create_plan(actor=trn.trn_officer, entity_id=trn.hq.pk, year=TODAY.year, budget=1_000_000)
    with pytest.raises(ValidationError):
        needs.create_plan(actor=trn.trn_officer, entity_id=trn.hq.pk, year=TODAY.year)
    n = needs.request_need(actor=trn.trn_officer, employee=trn.carol, course=trn.course)
    line = needs.add_line(actor=trn.trn_officer, plan=plan, course=trn.course, seats=3, budget=300_000, needs=[n])
    n.refresh_from_db()
    assert n.status == "planned" and n.plan_line == line
    needs.plan_action(actor=trn.trn_officer, plan=plan, action="approve")
    needs.plan_action(actor=trn.trn_officer, plan=plan, action="close")
    with pytest.raises(InvalidTransition):
        needs.add_line(actor=trn.trn_officer, plan=plan, course=trn.course)
    nxt = needs.copy_plan(actor=trn.trn_officer, plan=plan)
    assert nxt.year == TODAY.year + 1 and nxt.lines.get().seats == 3
    with pytest.raises(DeletionRefused):
        plan.delete()


# ── F13–F15 sessions ────────────────────────────────────────────────────────────────────────
def test_f14_rg09_waitlist_and_promotion(trn):
    s = new_session(trn, cap=1)
    a, _w = sessions.enroll(actor=trn.trn_officer, session=s, employee=trn.alice)
    c, _w = sessions.enroll(actor=trn.trn_officer, session=s, employee=trn.carol)
    assert a.status == "registered" and c.status == "waitlisted"
    with pytest.raises(ValidationError):
        sessions.enroll(actor=trn.trn_officer, session=s, employee=trn.alice)
    sessions.withdraw(actor=trn.alice_user, enrollment=a, reason="Mission")
    c.refresh_from_db()
    assert c.status == "registered"
    outsider = trn.person("EXT", "Eric")                     # draft employee: not working (RG10)
    with pytest.raises(ValidationError):
        sessions.enroll(actor=trn.trn_officer, session=s, employee=outsider)
    with pytest.raises(PermissionDenied):                   # P06 off: no self-service
        sessions.enroll(actor=trn.bob_user, session=s, employee=trn.bob)


def test_f15_rg13_closing_results_and_effects(trn, django_capture_on_commit_callbacks):
    sst = QualificationType.objects.get(entity=trn.hq, code="SST")
    sst.is_active = True
    sst.save()
    course = Course.objects.create(entity=trn.hq, code="SST1", name="Secourisme", hours=14, qualification_type=sst)
    course.skill_targets.create(skill=trn.excel, level=2)
    s = new_session(trn, course=course)
    assert s.slots.count() == 4 and s.number.startswith("SES-")
    a, _ = sessions.enroll(actor=trn.trn_officer, session=s, employee=trn.alice)
    c, _ = sessions.enroll(actor=trn.trn_officer, session=s, employee=trn.carol)
    b, _ = sessions.enroll(actor=trn.trn_officer, session=s, employee=trn.bob)
    sessions.session_action(actor=trn.trn_officer, session=s, action="confirm")
    attend(trn, s, a, 4)
    attend(trn, s, c, 3)                                    # 75 % < 80 % → failed
    with django_capture_on_commit_callbacks(execute=True):
        counts = sessions.close_session(actor=trn.trn_officer, session=s)
    assert counts == {"passed": 1, "failed": 1, "no_show": 1, "certificates": 1, "qualifications": 1}
    a.refresh_from_db()
    assert a.status == "passed" and a.hours == Decimal("14.0")
    q = Qualification.objects.get(employee=trn.alice, qtype=sst)
    assert q.expires_on == qualifications.add_months(s.ends_on, 24) - dt.timedelta(days=1)       # RG07
    assert not Qualification.objects.filter(employee=trn.carol).exists()
    prop = SkillAssessment.objects.get(employee=trn.alice, source="training")
    assert prop.status == "proposed"                        # D1: the manager validates
    cert = Certificate.objects.get(enrollment=a)
    assert cert.number.endswith("00001") and len(cert.content_hash) == 64
    assert Evaluation.objects.filter(enrollment__session=s, kind="reaction").count() == 2
    with pytest.raises(InvalidTransition):                  # RG14
        sessions.mark_attendance(actor=trn.trn_officer, session=s, rows=[])
    with pytest.raises((DeletionRefused, ProtectedError)):
        s.delete()


def test_p04_auto_update_and_cancel(trn):
    set_setting("training", "skills.auto_update", True, actor=UserFactory(is_superuser=True), target_id=trn.hq.pk)
    s = new_session(trn, days=1)
    a, _ = sessions.enroll(actor=trn.trn_officer, session=s, employee=trn.alice)
    attend(trn, s, a, 2)
    sessions.close_session(actor=trn.trn_officer, session=s)
    assert EmployeeSkill.objects.get(employee=trn.alice, skill=trn.excel).level == 3
    s2 = new_session(trn)
    n = needs.request_need(actor=trn.trn_officer, employee=trn.carol, course=trn.course)
    e2, _ = sessions.enroll(actor=trn.trn_officer, session=s2, employee=trn.carol)
    assert e2.need == n
    with pytest.raises(ValidationError):
        sessions.session_action(actor=trn.trn_officer, session=s2, action="cancel")
    sessions.session_action(actor=trn.trn_officer, session=s2, action="cancel", reason="Formateur absent")
    n.refresh_from_db()
    e2.refresh_from_db()
    assert n.status == "approved" and e2.status == "withdrawn"


# ── F17 evaluations ─────────────────────────────────────────────────────────────────────────
def test_f17_rg15_hot_evaluation(trn):
    s = new_session(trn, days=1)
    a, _ = sessions.enroll(actor=trn.trn_officer, session=s, employee=trn.alice)
    attend(trn, s, a, 2)
    sessions.close_session(actor=trn.trn_officer, session=s)
    ev = Evaluation.objects.get(enrollment=a, kind="reaction")
    with pytest.raises(PermissionDenied):
        evaluations.submit(actor=trn.mgr, evaluation=ev, answers={})
    with pytest.raises(ValidationError):
        evaluations.submit(actor=trn.alice_user, evaluation=ev, answers={"objectives": 6})
    answers = {"objectives": 5, "content": 4, "trainer": 5, "organisation": 3, "usefulness": 4, "comment": "Bien"}
    evaluations.submit(actor=trn.alice_user, evaluation=ev, answers=answers)
    assert ev.average == Decimal("4.20")
    with pytest.raises(ValidationError):
        evaluations.submit(actor=trn.alice_user, evaluation=ev, answers=answers)
    follow = Evaluation.objects.get(enrollment=a, kind="follow_up")
    evaluations.submit(actor=trn.mgr, evaluation=follow, answers={"practice": 4, "impact": 4})
    assert SkillAssessment.objects.get(employee=trn.alice, source="training").status == "validated"


# ── F09–F10 qualifications, interface, module 78 ────────────────────────────────────────────
def test_f09_notices_expiry_idempotent_and_interface(trn, django_capture_on_commit_callbacks, events):
    t = QualificationType.objects.get(entity=trn.hq, code="ELEC")
    t.is_active, t.blocking, t.validity_months, t.notice_days = True, True, 12, 30
    t.save()
    obtained = qualifications.add_months(TODAY, -12) + dt.timedelta(days=10)         # expires in ~9 days
    with pytest.raises(ValidationError):                    # external qualification needs a proof
        qualifications.grant(actor=trn.trn_officer, employee=trn.alice, qtype=t, obtained_on=obtained)
    q = qualifications.grant(actor=trn.trn_officer, employee=trn.alice, qtype=t, obtained_on=obtained, proof="Cert. 12")
    assert interface.has_qualification(trn.alice.pk, "ELEC", TODAY)
    assert interface.qualification_type("ELEC", trn.hq.pk)["blocking"]
    with django_capture_on_commit_callbacks(execute=True):
        assert qualifications.run(trn.hq.pk, TODAY) == 1
        assert qualifications.run(trn.hq.pk, TODAY) == 0                    # idempotent
    assert TrainingNeed.objects.filter(employee=trn.alice, qualification_type=t, origin="regulatory").count() == 1
    with django_capture_on_commit_callbacks(execute=True):
        assert qualifications.run(trn.hq.pk, q.expires_on + dt.timedelta(days=1)) == 1
    q.refresh_from_db()
    assert q.status == "expired"
    assert not interface.has_qualification(trn.alice.pk, "ELEC", q.expires_on + dt.timedelta(days=1))
    assert any(e == "training.qualification_expired" for e, _p in events)
    with pytest.raises(ValidationError):
        qualifications.revoke(actor=trn.trn_officer, qualification=q, reason=" ")


def test_d2_shifts_rg11_blocking_qualification(trn):
    from modules.shifts import defaults as shift_defaults
    from modules.shifts.models import ShiftType, WorkPost
    from modules.shifts.services import roster
    from modules.shifts.services.rules import check
    shift_defaults.install(trn.hq.pk)
    t = QualificationType.objects.get(entity=trn.hq, code="ELEC")
    t.is_active, t.blocking = True, True
    t.save()
    post = WorkPost.objects.create(entity=trn.hq, code="P1", name="Poste HT", unit=trn.finance, qualification="ELEC")
    r = roster.create_roster(actor=UserFactory(is_superuser=True), entity_id=trn.hq.pk, unit_id=trn.finance.pk,
                             starts_on=MONDAY, ends_on=MONDAY + dt.timedelta(days=6))
    shift = roster.build_shift(roster=r, employee=trn.alice, date=MONDAY,
                               shift_type=ShiftType.objects.get(entity=trn.hq, code="J"), post=post)
    blocking, _w = check(shift)
    assert any(i["code"] == "RG11" for i in blocking)
    t.blocking = False
    t.save()
    blocking, warnings = check(shift)
    assert not any(i["code"] == "RG11" for i in blocking) and any(i["code"] == "RG11" for i in warnings)


# ── RG17 exit, F24 history, F02 import, daily task ──────────────────────────────────────────
def test_rg17_exit_withdraws_and_rejects(trn):
    s = new_session(trn)
    en, _ = sessions.enroll(actor=trn.trn_officer, session=s, employee=trn.carol)
    n = needs.request_need(actor=trn.trn_officer, employee=trn.carol, skill=trn.sap)
    handlers.on_exit("hr.exit_confirmed", {"entity_id": trn.hq.pk, "employee_id": str(trn.carol.pk)})
    en.refresh_from_db()
    n.refresh_from_db()
    assert en.status == "withdrawn" and n.status == "rejected"


def test_f24_history_and_f02_skill_import(trn):
    sst = QualificationType.objects.get(entity=trn.hq, code="SST")
    Course.objects.filter(pk=trn.course.pk).update(qualification_type=sst)
    day = TODAY - dt.timedelta(days=100)
    csv = (f"matricule;code;debut;fin;heures;resultat\n{trn.alice.number};XL2;{day:%d/%m/%Y};{day:%d/%m/%Y};7;réussi\n"
           f"{trn.carol.number};XL2;{day:%Y-%m-%d};;7;échoué\n").encode()
    bad = csv + b"ZZZ;XL2;2020-01-01;;7;oui\n"
    r = history.import_history(actor=trn.trn_officer, entity_id=trn.hq.pk, content=bad, dry_run=False)
    assert r["created"] == 0 and r["errors"][0]["line"] == 4     # all or nothing
    assert history.import_history(actor=trn.trn_officer, entity_id=trn.hq.pk, content=csv, dry_run=True)["created"] == 0
    r = history.import_history(actor=trn.trn_officer, entity_id=trn.hq.pk, content=csv, dry_run=False)
    assert r["created"] == 2 and Session.objects.filter(historical=True).count() == 1
    assert Enrollment.objects.get(employee=trn.carol).status == "failed"
    assert Qualification.objects.filter(employee=trn.alice, qtype=sst).exists()
    content = b"code;libelle;famille;description;uri\nPYTHON;Python;TECH;;\nEXCEL;Excel;TECH;Tableur;\nX;Y;NOPE;;\n"
    r = skills.import_skills(actor=trn.trn_admin, entity_id=trn.hq.pk, content=content, dry_run=False)
    assert r["errors"] and r["created"] == 0
    content = content.rsplit(b"\nX;", 1)[0] + b"\n"
    r = skills.import_skills(actor=trn.trn_admin, entity_id=trn.hq.pk, content=content, dry_run=False)
    assert r["created"] == 1
    trn.excel.refresh_from_db()
    assert trn.excel.description == "Tableur"               # completed, not overwritten


def test_daily_reminders(trn):
    s = new_session(trn, days=1)
    a, _ = sessions.enroll(actor=trn.trn_officer, session=s, employee=trn.alice)
    attend(trn, s, a, 2)
    sessions.close_session(actor=trn.trn_officer, session=s)
    later = MONDAY + dt.timedelta(days=10)
    out = scheduled.run_daily(later)
    assert out["evaluations"] == 1 and scheduled.run_daily(later)["evaluations"] == 0


# ── API, rights, privacy ────────────────────────────────────────────────────────────────────
def test_api_flow_rights_and_files(trn):
    e = trn.hq.pk
    off = api_as(trn.trn_officer)
    r = off.post("/api/v1/training/sessions", {"entity_id": e, "course_id": str(trn.course.pk),
                                                "starts_on": MONDAY.isoformat(), "ends_on": MONDAY.isoformat(),
                                                "capacity_max": 5}, format="json")
    assert r.status_code == 201, r.content
    sid = r.json()["id"]
    r = off.post(f"/api/v1/training/sessions/{sid}/enroll",
                 {"employee_ids": [str(trn.alice.pk), str(trn.carol.pk)]}, format="json")
    assert r.status_code == 201
    assert off.post(f"/api/v1/training/sessions/{sid}/confirm").status_code == 200
    detail = off.get(f"/api/v1/training/sessions/{sid}").json()
    rows = [{"enrollment_id": en["id"], "slot_id": sl["id"], "status": "present"}
            for en in detail["enrollments"] for sl in detail["slots"]]
    assert off.post(f"/api/v1/training/sessions/{sid}/attendance", {"rows": rows}, format="json").status_code == 200
    assert off.post(f"/api/v1/training/sessions/{sid}/close").json()["passed"] == 2
    assert off.get(f"/api/v1/training/sessions/{sid}?as=pdf").status_code == 200
    assert off.get(f"/api/v1/training/sessions/{sid}?as=ics").content.startswith(b"BEGIN:VCALENDAR")
    alice = api_as(trn.alice_user)
    me = alice.get(f"/api/v1/training/me?entity={e}").json()
    cert = me["enrollments"][0]["certificate"]
    assert me["employee"]["number"] == trn.alice.number and cert
    assert alice.get(f"/api/v1/training/certificates/{cert['id']}").status_code == 200
    carol_cert = Certificate.objects.get(enrollment__employee=trn.carol)
    assert alice.get(f"/api/v1/training/certificates/{carol_cert.pk}").status_code == 403       # privacy
    assert alice.get(f"/api/v1/training/employees/{trn.carol.pk}").status_code == 403
    assert alice.post(f"/api/v1/training/sessions/{sid}/close").status_code in (403, 409)
    assert alice.get(f"/api/v1/training/courses?entity={e}").status_code == 200                 # P11 catalogue
    assert api_as(trn.mgr).get(f"/api/v1/training/employees/{trn.carol.pk}").status_code == 200
    assert api_as(trn.outsider).get(f"/api/v1/training/sessions/{sid}").status_code == 404      # other entity
    r = off.get(f"/api/v1/training/reports/hours?entity={e}&year={MONDAY.year}")
    assert r.status_code == 200 and r.json()["rows"][0]["trained"] == 2
    assert off.get(f"/api/v1/training/reports/costs?entity={e}&as=csv").status_code == 200
    assert alice.get(f"/api/v1/training/reports/hours?entity={e}").status_code == 403
    cfg = api_as(trn.trn_admin).get(f"/api/v1/training/config?entity={e}").json()
    assert cfg["next_certificate"].endswith("00003")
    assert {c["code"] for c in cfg["checks"]} >= {"C01", "C02", "C04"}
    up = SimpleUploadedFile("s.csv", b"code;libelle;famille\nPY;Python;TECH\n", content_type="text/csv")
    r = api_as(trn.trn_admin).post("/api/v1/training/skills/import", {"entity_id": e, "file": up, "dry_run": "1"})
    assert r.json()["valid"] == 1
    plan = TrainingPlan.objects.filter(entity=trn.hq)
    assert not plan.exists()
