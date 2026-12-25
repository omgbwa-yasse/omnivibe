"""F10–F22: hiring, movements, interim, exit, documents, alerts, register, privacy, scopes, reports."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from modules.hr.models import AlertSent, CareerMovement, ChecklistRun, Contract, Employee, Exit, RegisterSnapshot
from modules.hr.models import SuspensionReason
from modules.hr.selectors import conditions_on, visible_employees
from modules.hr.services import career, contract as contracts, documents, employee as emp, reports, scheduled
from omni.core.permissions import PermissionDenied

from .conftest import TODAY, pdf


# ── F10 ───────────────────────────────────────────────────────────────────────────────────────
def test_f10_hire_starts_onboarding_and_movement(company):
    e, c = company.hired()
    assert ChecklistRun.objects.filter(employee=e, kind="onboarding").exists()
    assert e.movements.filter(kind="hire", status="applied").exists()
    assert e.status == Employee.Status.ACTIVE and e.unit == company.finance and e.job == company.job


def test_f10_rg20_late_declaration_alert(company, monkeypatch):
    sent = []
    monkeypatch.setattr(scheduled, "notify", lambda code, *a, **k: sent.append(code))
    e, _c = company.hired()
    run = e.checklists.get(kind="onboarding")
    late = run.reference_date + dt.timedelta(days=8 + 3)      # pack: 8 days, then every 3 days
    scheduled.run_alerts(late)
    scheduled.run_alerts(late)
    assert sent.count("N06") == 1


# ── F11 ───────────────────────────────────────────────────────────────────────────────────────
def test_f11_promotion_needs_approval_and_creates_an_amendment(company):
    e, c = company.hired()
    mv = career.create_movement(actor=company.manager, employee=e,
                                data={"kind": "promotion", "effective_on": TODAY, "job": company.tech_job,
                                      "category": "6", "base_salary": Decimal("320000"), "reason": "Mérite"})
    assert mv.status == CareerMovement.Status.SUBMITTED
    with pytest.raises(ValidationError):
        career.approve_movement(actor=company.manager, movement=mv)          # SoD1
    career.approve_movement(actor=company.director, movement=mv)
    mv.refresh_from_db()
    e.refresh_from_db()
    assert mv.status == "applied" and e.job == company.tech_job
    cond = conditions_on(c, TODAY)
    assert (cond["category"], cond["base_salary"]) == ("6", Decimal("320000"))


def test_f11_transfer_without_approval_applies_at_once(company):
    e, _c = company.hired()
    career.create_movement(actor=company.manager, employee=e,
                           data={"kind": "transfer", "effective_on": TODAY, "unit": company.tech})
    e.refresh_from_db()
    assert e.unit == company.tech
    assert e.assignments.filter(kind="primary", ends_on__isnull=True).get().unit == company.tech


def test_f11_rg22_inter_entity_keeps_number(company):
    e, c = company.hired()
    from omni.testing import UnitFactory
    target_unit = UnitFactory(entity=company.other)
    mv = career.create_movement(actor=company.manager, employee=e,
                                data={"kind": "inter_entity", "effective_on": TODAY, "target_entity": company.other,
                                      "unit": None})
    mv.unit_id = target_unit.pk
    mv.save(update_fields=["unit"])
    career.approve_movement(actor=company.director, movement=mv)
    e.refresh_from_db()
    c.refresh_from_db()
    assert e.entity == company.other and e.number == "MAT-00001" and c.status == Contract.Status.TERMINATED


# ── F12 ───────────────────────────────────────────────────────────────────────────────────────
def test_f12_rg23_acting_within_the_contract(company):
    e, _c = company.hired()
    a = career.start_acting(actor=company.manager, employee=e, unit_id=company.tech.pk, position_id=None,
                            starts_on=TODAY, ends_on=TODAY + dt.timedelta(days=30))
    assert a.kind == "acting"


# ── F13 ───────────────────────────────────────────────────────────────────────────────────────
def test_f13_rg24_dismissal_needs_a_written_motive(company):
    e, _c = company.hired()
    with pytest.raises(ValidationError):
        career.start_exit(actor=company.manager, employee=e, reason=company.reason("DISM_PERS"), notified_on=TODAY)


def test_f13_rg17_protected_suspension_blocks_dismissal(company):
    e, c = company.hired()
    maternity = SuspensionReason.objects.get(entity=company.hq, code="MATERNITY")
    contracts.suspend_contract(actor=company.manager, contract=c, reason=maternity, starts_on=TODAY)
    with pytest.raises(ValidationError):
        career.start_exit(actor=company.manager, employee=e, reason=company.reason("DISM_PERS"), notified_on=TODAY,
                          motive="Insuffisance professionnelle constatée à plusieurs reprises")


def test_f13_dismissal_sod2_then_effective(company):
    e, c = company.hired()
    ex = career.start_exit(actor=company.manager, employee=e, reason=company.reason("DISM_PERS"),
                           notified_on=TODAY - dt.timedelta(days=40),
                           motive="Insuffisance professionnelle constatée à plusieurs reprises")
    assert ex.notice_days == ex.proposed_notice_days == 15        # pack: < 12 months of seniority
    career.notify_exit(actor=company.manager, exit=ex)
    with pytest.raises(ValidationError):
        career.approve_exit(actor=company.manager, exit=ex)       # SoD2
    career.approve_exit(actor=company.director, exit=ex)
    ex.refresh_from_db()
    e.refresh_from_db()
    c.refresh_from_db()
    assert ex.status == Exit.Status.EFFECTIVE and e.status == Employee.Status.LEFT
    assert c.status == Contract.Status.TERMINATED and c.terminated_on == ex.effective_on
    assert e.checklists.filter(kind="offboarding").exists()


def test_f13_other_notice_needs_a_reason(company):
    e, _c = company.hired()
    with pytest.raises(ValidationError):
        career.start_exit(actor=company.manager, employee=e, reason=company.reason("RESIGN"), notified_on=TODAY,
                          notice_days=0)


def test_f13_resignation_effective_at_the_date(company):
    e, _c = company.hired()
    ex = career.start_exit(actor=company.manager, employee=e, reason=company.reason("RESIGN"), notified_on=TODAY)
    career.notify_exit(actor=company.manager, exit=ex)
    scheduled.run_transitions(ex.effective_on)
    e.refresh_from_db()
    assert e.status == Employee.Status.LEFT and e.left_on == ex.effective_on


# ── F14 ───────────────────────────────────────────────────────────────────────────────────────
def test_f14_rg25_file_type_checked(company):
    from django.core.files.uploadedfile import SimpleUploadedFile
    from modules.hr.models import DocumentType
    e = company.person()
    cv = DocumentType.objects.get(entity=company.hq, code="CV")
    with pytest.raises(ValidationError):
        documents.add_document(actor=company.manager, employee=e, document_type=cv,
                               upload=SimpleUploadedFile("cv.exe", b"MZ"))
    with pytest.raises(ValidationError):           # extension says pdf, content does not
        documents.add_document(actor=company.manager, employee=e, document_type=cv,
                               upload=SimpleUploadedFile("cv.pdf", b"not a pdf"))


def test_f14_rg26_completeness_and_replacement(company):
    e = company.person()
    before = documents.completeness(e)
    company.give_id(e)
    company.give_id(e)
    assert documents.completeness(e) > before
    assert e.documents.filter(status="valid").count() == 1 and e.documents.filter(status="replaced").count() == 1


# ── F15 ───────────────────────────────────────────────────────────────────────────────────────
def test_f15_rg27_fixed_term_alert_once(company):
    e = company.person()
    company.give_id(e)
    c = company.contract(e, ctype=company.cdd, start=TODAY - dt.timedelta(days=100),
                         end=TODAY + dt.timedelta(days=20), probation_end=None)
    contracts.sign_contract(actor=company.director, contract=c)
    scheduled.run_alerts(TODAY)
    scheduled.run_alerts(TODAY)
    assert AlertSent.objects.filter(kind="N10", object_id=str(c.pk)).count() == 1


# ── F16 ───────────────────────────────────────────────────────────────────────────────────────
def test_f16_rg28_step_change_proposed_never_applied(company):
    from modules.hr.services import reference
    reference.add_pay_grade(actor=company.manager, agreement=company.agreement, category="5", step="A",
                            minimum_salary=Decimal("100000"), currency="XAF", effective_from=dt.date(2000, 1, 1),
                            next_step="B", next_step_after_months=6)
    e, c = company.hired(agreement=company.agreement, category="5", step="A")
    assert scheduled.propose_steps(TODAY) == 1
    assert scheduled.propose_steps(TODAY) == 0
    mv = e.movements.get(kind="step_change")
    assert mv.status == "submitted" and conditions_on(c, TODAY)["step"] == "A"


# ── F17 ───────────────────────────────────────────────────────────────────────────────────────
def test_f17_frozen_register_verifiable_and_immutable(company):
    company.hired()
    snap = reports.freeze_register(actor=company.manager, entity_id=company.hq.pk)
    assert reports.verify_register(snap) and snap.content[0]["number"] == "MAT-00001"
    snap.content[0]["name"] = "X"
    assert not reports.verify_register(snap)
    with pytest.raises(ValueError):
        RegisterSnapshot.objects.get(pk=snap.pk).delete()


def test_r02_headcount_and_fte(company):
    company.hired()
    company.hired("NGO", "Marie", salary="200000")
    data = reports.headcount(Employee.objects.all(), company.hq.pk, TODAY)
    assert data["headcount"] == 2 and data["fte"] == "2.00"


def test_r07_dsmo_counts(company):
    e, _c = company.hired()
    data = reports.dsmo(company.hq.pk, TODAY.year)
    assert sum(r["effectif_fin"] for r in data["rows"]) == 1


# ── F19 ───────────────────────────────────────────────────────────────────────────────────────
def test_f19_rg32_anonymisation_keeps_the_register(company):
    e, _c = company.hired()
    e.status, e.left_on = Employee.Status.LEFT, TODAY - dt.timedelta(days=365 * 6)
    e.phone = "+237690000000"
    e.save()
    assert scheduled.run_privacy(TODAY) == 1
    e.refresh_from_db()
    assert e.anonymized_at and e.phone == "" and e.last_name == "MBARGA" and e.number == "MAT-00001"
    assert not e.documents.exists()


def test_f19_export_is_journaled(company):
    from omni.core.models import AuditLog
    e, _c = company.hired()
    data = emp.personal_data_export(actor=company.manager, employee=e)
    assert data["employee"]["number"] == "MAT-00001"
    assert AuditLog.objects.filter(action="hr.personal_data_exported").exists()


# ── F20 / isolation ───────────────────────────────────────────────────────────────────────────
def test_f20_line_manager_sees_only_his_unit(company):
    company.hired()
    tech_emp, _c = company.hired("ATANGANA", "Luc", unit=company.tech)
    assert list(visible_employees(company.line)) == [tech_emp]


def test_f20_delegated_scope_widens_the_reach(company):
    from omni.testing import PositionFactory, holder
    from modules.hr import permissions as P
    from omni.core.models import Grant
    e, _c = company.hired()
    delegate = holder(PositionFactory(unit=company.tech, title="Gestionnaire RH Technique"), P.VIEW,
                      scope=Grant.Scope.UNIT)
    assert e not in visible_employees(delegate)
    emp.set_scope(actor=company.manager, entity_id=company.hq.pk, user_id=delegate.pk, unit_id=company.finance.pk)
    assert e in visible_employees(delegate)


def test_isolation_between_entities(company):
    company.hired()
    assert not visible_employees(company.outsider).exists()


def test_other_entity_cannot_act(company):
    e, _c = company.hired()
    with pytest.raises(PermissionDenied):
        emp.update_employee(actor=company.outsider, employee=e, changes={"phone": "1"})
