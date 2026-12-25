"""A Douala company with two units, employees with user accounts, a line manager, HR users and an outsider."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal
from types import SimpleNamespace

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APIClient

from modules.attendance import defaults as att_defaults
from modules.attendance import permissions as A
from modules.hr import defaults as hr_defaults
from modules.hr import permissions as H
from modules.hr.models import ContractType, DocumentType, EmployeeType, Job
from modules.hr.services import career, documents
from modules.hr.services import contract as contracts
from modules.hr.services import employee as emp
from omni.core.models import Grant
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

TODAY = timezone.localdate()  # Django time zone, not the machine one


def pdf(name: str = "piece.pdf", content: bytes = b"%PDF-1.4 test") -> SimpleUploadedFile:
    return SimpleUploadedFile(name, content, content_type="application/pdf")


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.fixture
def company(db):
    hq = EntityFactory(name="Societe Douala", code="DLA", country="CM", currency="XAF", country_pack="pack_cm")
    other = EntityFactory(name="Societe Yaounde", code="YDE", country="CM", currency="XAF", country_pack="pack_cm",
                          organisation=hq.organisation)
    finance = UnitFactory(entity=hq, name="Finance")
    tech = UnitFactory(entity=hq, name="Technique")
    hr_defaults.install(hq.pk)
    hr_defaults.install(other.pk)
    att_defaults.install(hq.pk)
    att_defaults.install(other.pk)

    # HR manager: all HR + attendance rights on the entity.
    manager = holder(PositionFactory(unit=finance, title="Responsable RH"), *[p for p in H.ALL if p != H.ADMIN],
                     H.ADMIN, *A.ALL)
    # HR officer: entity-wide attendance officer rights.
    officer = holder(PositionFactory(unit=finance, title="Gestionnaire RH"),
                     *A.DEFAULT_POSITIONS["hr_officer"], *[H.VIEW, H.ADD_CONTRACT])
    # HR approver (second level) distinct from officer.
    hr2 = holder(PositionFactory(unit=finance, title="Directeur RH"), A.VIEW, A.APPROVE_HR,
                 A.APPROVE, A.ADJUST_BALANCE, H.VIEW)
    # Line manager of the Technique unit (must hold hr.VIEW there to be recognised as line manager).
    line_pos = PositionFactory(unit=tech, title="Chef du service technique")
    line = holder(line_pos, H.VIEW, *A.DEFAULT_POSITIONS["line_manager"], scope=Grant.Scope.UNIT)
    # A second line manager of the Finance unit.
    fin_line = holder(PositionFactory(unit=finance, title="Chef comptable"), H.VIEW,
                      *A.DEFAULT_POSITIONS["line_manager"], scope=Grant.Scope.UNIT)
    # Outsider: manager of the other entity.
    outsider = holder(PositionFactory(unit=UnitFactory(entity=other), title="RH Yaounde"), *A.ALL, *H.ALL)

    etype = EmployeeType.objects.get(entity=hq, code="EMP")
    cdi = ContractType.objects.get(entity=hq, code="CDI")
    cdd = ContractType.objects.get(entity=hq, code="CDD")
    job = Job.objects.create(entity=hq, code="COMPTA", name="Comptable", isco_code="2411", default_category="5")
    tech_job = Job.objects.create(entity=hq, code="TECH", name="Technicien", isco_code="3113", default_category="4")

    counter = {"n": 0}

    def person(last="MBARGA", first="Jean", sex="1", **kw):
        counter["n"] += 1
        data = {"employee_type": etype, "last_name": last, "first_names": first, "sex": sex,
                "birth_date": dt.date(1990, 3, 2), "nationality": "CM", **kw}
        return emp.create_employee(actor=manager, entity_id=hq.pk, data=data, confirm_not_duplicate=f"x{counter['n']}")

    def give_id(e):
        documents.add_document(actor=manager, employee=e, document_type=DocumentType.objects.get(entity=hq, code="CNI"),
                               upload=pdf("cni.pdf"), expires_on=TODAY + dt.timedelta(days=900))

    def contract(e, ctype=None, start=None, end=None, unit=None, salary="250000", weekly_hours="40", **kw):
        data = {"contract_type": ctype or cdi, "starts_on": start or TODAY - dt.timedelta(days=200),
                "ends_on": end, "job": kw.pop("job", job), "unit": unit or finance,
                "base_salary": Decimal(salary), "weekly_hours": Decimal(str(weekly_hours)), **kw}
        c, _w = contracts.create_contract(actor=manager, employee=e, data=data)
        return c

    def hired(last="MBARGA", first="Jean", unit=None, user=None, sex="1", start=None, ctype=None, job_=None,
              weekly_hours="40"):
        e = person(last, first, sex=sex)
        give_id(e)
        c = contract(e, ctype=ctype, unit=unit, start=start, probation_end=None, weekly_hours=weekly_hours,
                     **({"job": job_} if job_ else {}))
        c.probation_end = None
        c.probation_status = "none"
        c.save(update_fields=["probation_end", "probation_status"])
        career.hire(actor=manager, contract=c)
        contracts.sign_contract(actor=manager, contract=c)
        e.refresh_from_db()
        c.refresh_from_db()
        if user is not None:
            e.user = user
            e.save(update_fields=["user", "updated_at"])
        return e, c

    # Three employees with self-service user accounts:
    # - alice: Finance employee (finance unit is managed by fin_line);
    # - bob: Technique employee (managed by line);
    # - carol: Finance employee without user account (isolated records);
    emp_pos = PositionFactory(unit=finance, title="Comptable")
    emp_user = holder(emp_pos,
                      scope=Grant.Scope.UNIT)
    alice, alice_c = hired("ALICE", "Aline", unit=finance, user=emp_user)
    tech_pos = PositionFactory(unit=tech, title="Technicien")
    emp_user2 = holder(tech_pos, scope=Grant.Scope.UNIT)
    bob, bob_c = hired("BOB", "Bruno", unit=tech, user=emp_user2, job_=tech_job)
    carol, carol_c = hired("CAROL", "Chantal", unit=finance)

    cplx = SimpleNamespace(hq=hq, other=other, finance=finance, tech=tech, manager=manager, officer=officer,
                           hr2=hr2, line=line, fin_line=fin_line, outsider=outsider, etype=etype, cdi=cdi, cdd=cdd,
                           job=job, tech_job=tech_job, person=person, contract=contract, hired=hired, give_id=give_id,
                           alice=alice, alice_c=alice_c, bob=bob, bob_c=bob_c, carol=carol, carol_c=carol_c,
                           alice_user=emp_user, bob_user=emp_user2)
    return cplx


def held_events():
    """Collect the events published on the bus during the test."""
    return []


@pytest.fixture
def events(db):
    """Capture bus events; use inside `django_capture_on_commit_callbacks(execute=True)` when emitted on commit."""
    captured: list[tuple[str, dict]] = []
    from omni.events import bus

    def on_event(event: str, payload: dict) -> None:
        captured.append((event, payload))

    bus.subscribe_all(on_event)
    yield captured
    try:
        bus._all.remove(on_event)
    except ValueError:  # pragma: no cover - best effort cleanup
        pass
