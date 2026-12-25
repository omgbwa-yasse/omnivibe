"""F01–F09: acceptance criteria of docs/02 (Étant donné / Quand / Alors) and business rules RG01–RG19."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from modules.hr import defaults
from modules.hr.models import Contract, ContractAmendment, Employee, PayGrade, SuspensionReason
from modules.hr.services import contract as contracts, employee as emp, reference, scheduled
from omni.core.errors import InvalidTransition
from omni.core.models import AuditLog
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting

from .conftest import TODAY


# ── F01 / RG01 ────────────────────────────────────────────────────────────────────────────────
def test_f01_rg01_isco_code_must_have_four_digits(company):
    from modules.hr.models import Job
    with pytest.raises(ValidationError) as e:
        reference.save_reference(actor=company.manager, model=Job, entity_id=company.hq.pk,
                                 data={"code": "X", "name": "X", "isco_code": "24"})
    assert "isco_code" in e.value.message_dict


def test_f01_rg31_used_job_cannot_be_archived(company):
    company.hired()
    with pytest.raises(ValidationError):
        reference.archive_reference(actor=company.manager, instance=company.job)


def test_t6_used_reference_cannot_be_deleted_by_queryset(company):
    from django.db.models.deletion import ProtectedError

    from modules.hr.guards import DeletionRefused
    from modules.hr.models import EmployeeType
    company.person()
    with pytest.raises((DeletionRefused, ProtectedError)):
        EmployeeType.objects.filter(pk=company.etype.pk).delete()
    with pytest.raises(DeletionRefused):          # used by a document requirement only (CASCADE): guard refuses
        from modules.hr.models import DocumentType
        DocumentType.objects.get(entity=company.hq, code="CNI").delete()


# ── F02 / RG02 / RG03 ─────────────────────────────────────────────────────────────────────────
def test_f02_rg03_minimum_read_at_the_contract_date(company):
    reference.add_pay_grade(actor=company.manager, agreement=company.agreement, category="5", step="A",
                            minimum_salary=Decimal("100000"), currency="XAF", effective_from=dt.date(2026, 1, 1))
    reference.add_pay_grade(actor=company.manager, agreement=company.agreement, category="5", step="A",
                            minimum_salary=Decimal("110000"), currency="XAF", effective_from=dt.date(2026, 7, 1))
    kw = {"entity_id": company.hq.pk, "agreement_id": company.agreement.pk, "category": "5", "step": "A",
          "salary": Decimal("105000")}
    assert contracts.check_minimum(on=dt.date(2026, 3, 15), **kw) is None
    with pytest.raises(ValidationError):                       # P22 = block by default
        contracts.check_minimum(on=dt.date(2026, 8, 15), **kw)


def test_f02_rg02_same_step_same_date_refused(company):
    args = {"actor": company.manager, "agreement": company.agreement, "category": "5", "step": "A",
            "minimum_salary": Decimal("1"), "currency": "XAF", "effective_from": dt.date(2026, 1, 1)}
    reference.add_pay_grade(**args)
    with pytest.raises(ValidationError):
        reference.add_pay_grade(**args)
    assert PayGrade.objects.count() == 1


def test_p22_warn_policy_returns_a_warning(company):
    set_setting("hr", "salary.minimum_policy", "warn", actor=company.manager, target_id=company.hq.pk)
    reference.add_pay_grade(actor=company.manager, agreement=company.agreement, category="5", step="A",
                            minimum_salary=Decimal("300000"), currency="XAF", effective_from=dt.date(2020, 1, 1))
    assert contracts.check_minimum(entity_id=company.hq.pk, agreement_id=company.agreement.pk, category="5",
                                   step="A", salary=Decimal("1"), on=TODAY)


# ── F03 ───────────────────────────────────────────────────────────────────────────────────────
def test_f03_number_given_and_event_emitted_once(company, django_capture_on_commit_callbacks):
    from omni.events import bus
    seen = []
    bus.subscribe("hr.employee_created", lambda ev, p: seen.append(p["number"]))
    with django_capture_on_commit_callbacks(execute=True):
        e = company.person()
    assert e.number == "MAT-00001" and seen == ["MAT-00001"]


def test_f03_rg05_duplicate_needs_a_reason(company):
    company.person()
    with pytest.raises(ValidationError) as e:
        company.person()
    assert "duplicate" in e.value.message_dict
    assert company.person(confirm="Homonyme, autre personne").number == "MAT-00002"


def test_f03_rg06_minimum_age(company):
    e = company.person(birth=TODAY.replace(year=TODAY.year - 12))
    with pytest.raises(ValidationError):
        emp.check_age(e, TODAY)
    older = company.person("NGO", "Marie", birth=TODAY.replace(year=TODAY.year - 16))
    assert emp.check_age(older, TODAY) is True          # parental authorisation (pack: majority 21)


def test_f03_identity_change_needs_a_reason(company):
    e, _c = company.hired()
    with pytest.raises(ValidationError):
        emp.update_employee(actor=company.manager, employee=e, changes={"last_name": "MBARGA EKANI"})
    emp.update_employee(actor=company.manager, employee=e, changes={"last_name": "MBARGA EKANI"}, reason="Mariage")
    assert AuditLog.objects.filter(action="hr.employee_updated", data__reason="Mariage").exists()


def test_f03_sensitive_fields_need_the_right(company):
    e = company.person()
    with pytest.raises(PermissionDenied):          # line manager: no change right at all
        emp.update_employee(actor=company.line, employee=e, changes={"bank_account": "X"})


def test_s05_employee_with_contract_never_deleted(company):
    e, _c = company.hired()
    with pytest.raises(ValidationError):
        emp.delete_draft_employee(actor=company.manager, employee=e)
    draft = company.person("ESSOMBA", "Paul")
    emp.delete_draft_employee(actor=company.manager, employee=draft)
    assert not Employee.objects.filter(pk=draft.pk).exists()


# ── F04 ───────────────────────────────────────────────────────────────────────────────────────
def test_f04_rg08_child_in_charge_and_school_extension(company):
    e = company.person()
    born = TODAY.replace(year=TODAY.year - 20)
    d = emp.save_dependent(actor=company.manager, employee=e, data={"relation": "child", "last_name": "MBARGA",
                                                                     "birth_date": born})
    assert emp.children_in_charge(e, TODAY) == 0            # pack: child until 18
    emp.save_dependent(actor=company.manager, employee=e, data={"in_school": True}, dependent=d)
    assert emp.children_in_charge(e, TODAY) == 1            # at school until 21


def test_f04_rg09_spouses_limit(company):
    set_setting("hr", "dependents.max_spouses", 1, actor=company.manager, target_id=company.hq.pk)
    e = company.person()
    emp.save_dependent(actor=company.manager, employee=e, data={"relation": "spouse", "last_name": "A"})
    with pytest.raises(ValidationError):
        emp.save_dependent(actor=company.manager, employee=e, data={"relation": "spouse", "last_name": "B"})


# ── F05 / F06 ─────────────────────────────────────────────────────────────────────────────────
def test_f05_rg11_fixed_term_too_long(company):
    e = company.person()
    with pytest.raises(ValidationError) as err:
        company.contract(e, ctype=company.cdd, start=TODAY, end=TODAY + dt.timedelta(days=30 * 30))
    assert "ends_on" in err.value.message_dict


def test_f05_rg13_end_date_rules(company):
    e = company.person()
    with pytest.raises(ValidationError):
        company.contract(e, ctype=company.cdd, start=TODAY, end=None)
    with pytest.raises(ValidationError):
        company.contract(e, ctype=company.cdi, start=TODAY, end=TODAY + dt.timedelta(days=10))


def test_f05_rg10_one_contract_in_force(company):
    e, _c = company.hired()
    with pytest.raises(ValidationError):
        company.contract(e, start=TODAY)


def test_f05_rg12_probation_too_long(company):
    e = company.person()
    with pytest.raises(ValidationError):
        company.contract(e, start=TODAY, probation_end=TODAY + dt.timedelta(days=400))


def test_f05_probation_proposed_by_the_rule(company):
    e = company.person()
    c = company.contract(e, start=dt.date(2026, 1, 15))
    assert c.probation_end == dt.date(2026, 7, 14) and c.probation_status == "running"


def test_f06_rg15_blocking_document_missing(company):
    e = company.person()
    c = company.contract(e)
    with pytest.raises(ValidationError) as err:
        contracts.sign_contract(actor=company.director, contract=c)
    assert "documents" in err.value.message_dict


def test_f06_signature_needs_the_right(company):
    e = company.person()
    company.give_id(e)
    c = company.contract(e)
    with pytest.raises(PermissionDenied):
        contracts.sign_contract(actor=company.officer, contract=c)


def test_f06_future_contract_activated_by_the_nightly_run(company):
    e = company.person()
    company.give_id(e)
    c = company.contract(e, start=TODAY + dt.timedelta(days=1))
    contracts.sign_contract(actor=company.director, contract=c)
    c.refresh_from_db()
    assert c.status == Contract.Status.SIGNED
    scheduled.run_transitions(TODAY + dt.timedelta(days=1))
    scheduled.run_transitions(TODAY + dt.timedelta(days=1))           # idempotent
    c.refresh_from_db()
    e.refresh_from_db()
    assert c.status == Contract.Status.ACTIVE and e.status == Employee.Status.PROBATION
    assert AuditLog.objects.filter(action="hr.contract_activated", object_id=str(c.pk)).count() == 1


def test_f06_rg14_visa_for_foreigners(company):
    e = company.person(nationality="NG")
    company.give_id(e)
    from modules.hr.models import DocumentType
    from modules.hr.services import documents
    from .conftest import pdf
    for code in ("PASSPORT", "WORK_PERMIT"):
        documents.add_document(actor=company.manager, employee=e,
                               document_type=DocumentType.objects.get(entity=company.hq, code=code),
                               upload=pdf(), expires_on=TODAY + dt.timedelta(days=500))
    c = company.contract(e)
    with pytest.raises(ValidationError) as err:
        contracts.sign_contract(actor=company.director, contract=c)
    assert "visa_date" in err.value.message_dict


def test_signed_contract_is_not_editable(company):
    _e, c = company.hired()
    with pytest.raises(InvalidTransition):
        contracts.update_contract(actor=company.manager, contract=c, changes={"clauses": "x"})


# ── F07 ───────────────────────────────────────────────────────────────────────────────────────
def test_f07_conditions_by_date_and_sod1(company):
    _e, c = company.hired()
    effective = TODAY + dt.timedelta(days=10)
    a, _w = contracts.create_amendment(actor=company.manager, contract=c,
                                       data={"kind": "salary", "effective_on": effective,
                                             "base_salary": Decimal("300000")})
    with pytest.raises(ValidationError):              # SoD1: the author does not approve
        contracts.approve_amendment(actor=company.manager, amendment=a)
    contracts.approve_amendment(actor=company.director, amendment=a)
    contracts.sign_amendment(actor=company.director, amendment=a)
    scheduled.run_transitions(effective)
    a.refresh_from_db()
    from modules.hr.selectors import conditions_on
    assert a.status == ContractAmendment.Status.APPLIED
    assert conditions_on(c, effective - dt.timedelta(days=1))["base_salary"] == Decimal("250000")
    assert conditions_on(c, effective)["base_salary"] == Decimal("300000")


def test_f07_rg11_extension_beyond_the_limit(company):
    e = company.person()
    company.give_id(e)
    c = company.contract(e, ctype=company.cdd, start=TODAY - dt.timedelta(days=30), end=TODAY + dt.timedelta(days=300),
                         probation_end=None)
    contracts.sign_contract(actor=company.director, contract=c)
    with pytest.raises(ValidationError):
        contracts.create_amendment(actor=company.manager, contract=c,
                                   data={"kind": "extension", "effective_on": TODAY,
                                         "ends_on": TODAY + dt.timedelta(days=900)})


# ── F08 / F09 ─────────────────────────────────────────────────────────────────────────────────
def test_f08_suspension_changes_status_and_resumes(company):
    e, c = company.hired()
    sick = SuspensionReason.objects.get(entity=company.hq, code="SICK")
    s = contracts.suspend_contract(actor=company.manager, contract=c, reason=sick, starts_on=TODAY,
                                   planned_end=TODAY + dt.timedelta(days=5))
    e.refresh_from_db()
    assert e.status == Employee.Status.SUSPENDED
    scheduled.run_transitions(TODAY + dt.timedelta(days=6))
    s.refresh_from_db()
    e.refresh_from_db()
    assert s.status == "ended" and e.status == Employee.Status.ACTIVE


def test_f09_rg19_probation_reputed_confirmed(company):
    e = company.person()
    company.give_id(e)
    c = company.contract(e, start=TODAY - dt.timedelta(days=60), probation_end=TODAY - dt.timedelta(days=1))
    contracts.sign_contract(actor=company.director, contract=c)
    scheduled.run_transitions(TODAY)
    c.refresh_from_db()
    e.refresh_from_db()
    assert c.probation_status == "confirmed" and e.status == Employee.Status.ACTIVE


def test_f09_p06_off_keeps_probation(company):
    set_setting("hr", "probation.auto_confirm", False, actor=company.manager, target_id=company.hq.pk)
    e = company.person()
    company.give_id(e)
    c = company.contract(e, start=TODAY - dt.timedelta(days=60), probation_end=TODAY - dt.timedelta(days=1))
    contracts.sign_contract(actor=company.director, contract=c)
    scheduled.run_transitions(TODAY)
    c.refresh_from_db()
    assert c.probation_status == "running"


def test_f09_renewal_limited_by_the_rule(company):
    e = company.person()
    company.give_id(e)
    c = company.contract(e, start=TODAY - dt.timedelta(days=10))
    contracts.sign_contract(actor=company.director, contract=c)
    c.refresh_from_db()
    contracts.renew_probation(actor=company.manager, contract=c, new_end=c.probation_end + dt.timedelta(days=60))
    with pytest.raises(ValidationError):
        contracts.renew_probation(actor=company.manager, contract=c, new_end=c.probation_end + dt.timedelta(days=60))


# ── T11 ───────────────────────────────────────────────────────────────────────────────────────
def test_t11_defaults_idempotent_and_never_overwrite(company):
    company.cdi.name = "CDI maison"
    company.cdi.save()
    assert defaults.install(company.hq.pk) == {}
    company.cdi.refresh_from_db()
    assert company.cdi.name == "CDI maison"
