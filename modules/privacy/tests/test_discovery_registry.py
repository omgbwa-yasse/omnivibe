"""F07 finders of HR, recruitment and hospital; printable register of processing activities (R01)."""
from __future__ import annotations

import datetime as dt

from django.apps import apps

from modules.privacy import discovery, selectors
from modules.privacy.services import registry as reg

from .conftest import api_as


def test_finders_cover_employees_and_candidates(co):
    if apps.is_installed("modules.hr"):
        from modules.hr.models import Employee, EmployeeType
        et = EmployeeType.objects.create(entity=co.ent, code="sal", name="Salarié")
        Employee.objects.create(entity=co.ent, number="E-1", employee_type=et, last_name="Ngono", first_names="Paul",
                                sex="1", birth_date=dt.date(1990, 1, 1), nationality="CM",
                                personal_email="paul.ngono@mail.cm", phone="+237 690 11 22 33")
    if apps.is_installed("modules.recruitment"):
        from modules.recruitment.models import Candidate
        Candidate.objects.create(entity=co.ent, last_name="Ngono", first_names="Paul", email="paul.ngono@mail.cm",
                                 phone_key="690112233")
    found = discovery.find(co.ent.id, email="PAUL.NGONO@mail.cm")
    modules = {f["module"] for f in found}
    if apps.is_installed("modules.hr"):
        assert "hr" in modules
        assert any(f["module"] == "hr" for f in discovery.find(co.ent.id, name="Paul Ngono"))
        assert any(f["module"] == "hr" for f in discovery.find(co.ent.id, phone="690112233"))
    if apps.is_installed("modules.recruitment"):
        assert "recruitment" in modules
    assert discovery.find(co.other.id, email="paul.ngono@mail.cm") == []       # other entity: nothing


def test_registry_pdf(co):
    p = co.processing()
    reg.activate_processing(actor=co.dpo, processing=p)
    assert selectors.registry_pdf(co.ent.id)[:4] == b"%PDF"
    r = api_as(co.management).get(f"/api/v1/privacy/reports/registry.pdf?entity={co.ent.id}")
    assert r.status_code == 200 and r["Content-Type"] == "application/pdf"
    assert api_as(co.employee).get(f"/api/v1/privacy/reports/registry.pdf?entity={co.ent.id}").status_code == 403
