"""A Douala company with two units, an HR manager, an HR officer, a director, a line manager, an outsider."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal
from types import SimpleNamespace

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from modules.hr import defaults
from modules.hr import permissions as P
from django.core.files.uploadedfile import SimpleUploadedFile

from modules.hr.models import CollectiveAgreement, ContractType, DocumentType, EmployeeType, ExitReason, Job
from modules.hr.services import career, contract as contracts, documents, employee as emp
from omni.core.models import Grant
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

TODAY = timezone.localdate()  # Django time zone, not the machine one


def pdf(name: str = "piece.pdf") -> SimpleUploadedFile:
    return SimpleUploadedFile(name, b"%PDF-1.4 test", content_type="application/pdf")


@pytest.fixture
def company(db):
    hq = EntityFactory(name="Société Douala", code="DLA", country="CM", currency="XAF", country_pack="pack_cm")
    other = EntityFactory(name="Société Yaoundé", code="YDE", country="CM", currency="XAF", country_pack="pack_cm",
                          organisation=hq.organisation)
    finance = UnitFactory(entity=hq, name="Finance")
    tech = UnitFactory(entity=hq, name="Technique")
    defaults.install(hq.pk)
    defaults.install(other.pk)

    manager = holder(PositionFactory(unit=finance, title="Responsable RH"), *[p for p in P.ALL if p != P.ADMIN],
                     P.ADMIN)
    officer = holder(PositionFactory(unit=finance, title="Gestionnaire RH"), *P.DEFAULT_POSITIONS["hr_officer"])
    director = holder(PositionFactory(unit=finance, title="Directeur"), *P.DEFAULT_POSITIONS["director"])
    line_pos = PositionFactory(unit=tech, title="Chef du service technique")
    line = holder(line_pos, P.VIEW, scope=Grant.Scope.UNIT)
    outsider = holder(PositionFactory(unit=UnitFactory(entity=other), title="RH Yaoundé"), *P.ALL)

    etype = EmployeeType.objects.get(entity=hq, code="EMP")
    cdi = ContractType.objects.get(entity=hq, code="CDI")
    cdd = ContractType.objects.get(entity=hq, code="CDD")
    job = Job.objects.create(entity=hq, code="COMPTA", name="Comptable", isco_code="2411", default_category="5")
    tech_job = Job.objects.create(entity=hq, code="TECH", name="Technicien", isco_code="3113", default_category="4")
    agreement = CollectiveAgreement.objects.create(entity=hq, code="COMMERCE", name="Convention du commerce")

    def person(last="MBARGA", first="Jean", birth=dt.date(1990, 3, 2), confirm="", **kw):
        data = {"employee_type": etype, "last_name": last, "first_names": first, "sex": "1", "birth_date": birth,
                "nationality": "CM", **kw}
        return emp.create_employee(actor=manager, entity_id=hq.pk, data=data, confirm_not_duplicate=confirm)

    def give_id(e):
        """The blocking document of the pack (CNI), so that the contract can be signed (RG15)."""
        documents.add_document(actor=manager, employee=e, document_type=DocumentType.objects.get(entity=hq, code="CNI"),
                               upload=pdf("cni.pdf"), expires_on=TODAY + dt.timedelta(days=900))

    def contract(e, ctype=None, start=None, end=None, unit=None, salary="250000", **kw):
        data = {"contract_type": ctype or cdi, "starts_on": start or TODAY - dt.timedelta(days=200),
                "ends_on": end, "job": kw.pop("job", job), "unit": unit or finance,
                "base_salary": Decimal(salary), "weekly_hours": Decimal("40"), **kw}
        c, _w = contracts.create_contract(actor=manager, employee=e, data=data)
        return c

    def hired(last="MBARGA", first="Jean", unit=None, **kw):
        """Employee with a signed, active CDI (probation over)."""
        e = person(last, first)
        give_id(e)
        c = contract(e, unit=unit, probation_end=None, **kw)
        c.probation_end = None
        c.probation_status = "none"
        c.save(update_fields=["probation_end", "probation_status"])
        career.hire(actor=manager, contract=c)
        contracts.sign_contract(actor=director, contract=c)
        e.refresh_from_db()
        c.refresh_from_db()
        return e, c

    def reason(code):
        return ExitReason.objects.get(entity=hq, code=code)

    return SimpleNamespace(hq=hq, other=other, finance=finance, tech=tech, manager=manager, officer=officer,
                           director=director, line=line, outsider=outsider, etype=etype, cdi=cdi, cdd=cdd, job=job,
                           tech_job=tech_job, agreement=agreement, person=person, contract=contract, hired=hired, give_id=give_id,
                           reason=reason)


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client
