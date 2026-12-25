"""API: rights, masking of sensitive fields, transitions as actions, configuration, exports, migrations."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.management import call_command

from modules.hr.models import DocumentType, Employee
from omni.core.configuration import is_configured, status

from .conftest import TODAY, api_as, pdf


def test_list_and_sensitive_masking(company):
    e, _c = company.hired()
    e.social_security_number = "CNPS-123"
    e.save()
    line_emp, _ = company.hired("ATANGANA", "Luc", unit=company.tech)
    r = api_as(company.line).get("/api/v1/hr/employees", {"entity": company.hq.pk})
    assert r.status_code == 200 and [x["number"] for x in r.json()["data"]] == [line_emp.number]
    r = api_as(company.line).get(f"/api/v1/hr/employees/{line_emp.pk}", {"sensitive": "true"})
    assert "social_security_number" not in r.json()
    r = api_as(company.manager).get(f"/api/v1/hr/employees/{e.pk}", {"sensitive": "true"})
    assert r.json()["social_security_number"] == "CNPS-123"


def test_create_returns_422_with_field_errors(company):
    r = api_as(company.manager).post("/api/v1/hr/employees", {"entity_id": company.hq.pk, "last_name": "X"},
                                     format="json")
    assert r.status_code == 422 and "sex" in r.json()["errors"]


def test_create_employee_and_contract_flow(company):
    client = api_as(company.manager)
    r = client.post("/api/v1/hr/employees", {"entity_id": company.hq.pk, "employee_type_id": str(company.etype.pk),
                                             "last_name": "BIYA", "first_names": "Anne", "sex": "2",
                                             "birth_date": "1995-05-05", "nationality": "CM"}, format="json")
    assert r.status_code == 201, r.json()
    emp_id = r.json()["id"]
    r = client.post(f"/api/v1/hr/employees/{emp_id}/documents",
                    {"document_type_id": str(DocumentType.objects.get(entity=company.hq, code="CNI").pk),
                     "file": pdf(),
                     "expires_on": (TODAY + dt.timedelta(days=400)).isoformat()}, format="multipart")
    assert r.status_code == 201, r.json()
    r = client.post(f"/api/v1/hr/employees/{emp_id}/contracts",
                    {"contract_type_id": str(company.cdi.pk), "starts_on": TODAY.isoformat(),
                     "job_id": str(company.job.pk), "unit_id": company.finance.pk, "base_salary": "200000",
                     "weekly_hours": "40"}, format="json")
    assert r.status_code == 201, r.json()
    contract_id = r.json()["id"]
    assert client.post(f"/api/v1/hr/contracts/{contract_id}/hire", {}, format="json").status_code == 200
    r = api_as(company.officer).post(f"/api/v1/hr/contracts/{contract_id}/sign", {}, format="json")
    assert r.status_code == 403
    r = api_as(company.director).post(f"/api/v1/hr/contracts/{contract_id}/sign", {}, format="json")
    assert r.status_code == 200 and r.json()["status"] == "active"
    r = api_as(company.director).post(f"/api/v1/hr/contracts/{contract_id}/sign", {}, format="json")
    assert r.status_code == 409
    assert Employee.objects.get(pk=emp_id).status == "probation"


def test_overview_and_reports(company):
    e, _c = company.hired()
    r = api_as(company.manager).get(f"/api/v1/hr/employees/{e.pk}/overview")
    assert r.status_code == 200 and r.json()["completeness"] < 100
    for name in ("dashboard", "headcount", "turnover", "pyramid", "deadlines", "completeness", "vacancies",
                 "breakdown", "dsmo", "flows"):
        r = api_as(company.manager).get(f"/api/v1/hr/reports/{name}", {"entity": company.hq.pk})
        assert r.status_code == 200, name
    assert api_as(company.line).get("/api/v1/hr/reports/dashboard", {"entity": company.hq.pk}).status_code == 403


def test_export_csv_hides_sensitive_columns_without_the_right(company):
    company.hired()
    r = api_as(company.officer).get("/api/v1/hr/export", {"entity": company.hq.pk})
    assert r.status_code == 200 and b"social_security_number" not in r.content
    r = api_as(company.manager).get("/api/v1/hr/export", {"entity": company.hq.pk, "format": "json",
                                                          "sensitive": "true"})
    assert r.json()[0]["person"]["id"]["value"] == "MAT-00001"


def test_register_and_pdf(company):
    e, c = company.hired()
    r = api_as(company.manager).post(f"/api/v1/hr/register?entity={company.hq.pk}")
    assert r.status_code == 201 and len(r.json()["digest"]) == 64
    r = api_as(company.manager).get(f"/api/v1/hr/contracts/{c.pk}/pdf")
    assert r.status_code == 200 and r.content.startswith(b"%PDF")


def test_reference_api_and_guard(company):
    client = api_as(company.manager)
    r = client.get("/api/v1/hr/config/contract-types", {"entity": company.hq.pk})
    assert {x["code"] for x in r.json()} >= {"CDI", "CDD"}
    r = client.post(f"/api/v1/hr/config/jobs?entity={company.hq.pk}", {"code": "DRV", "name": "Chauffeur",
                                                                        "isco_code": "8322"}, format="json")
    assert r.status_code == 201
    r = api_as(company.officer).post(f"/api/v1/hr/config/jobs?entity={company.hq.pk}", {"code": "X", "name": "X"},
                                     format="json")
    assert r.status_code == 403


def test_configuration_checks(company):
    assert is_configured("hr", company.hq.pk)
    codes = {c.code: c.ok for c in status("hr", company.hq.pk)}
    assert codes["C01"] and codes["C06"]


@pytest.mark.django_db(transaction=True)
def test_migrations_roll_back_and_forward():
    call_command("migrate", "omni_hr", "zero", verbosity=0)
    call_command("migrate", "omni_hr", verbosity=0)


def test_f10_checklist_template_items_and_reference_delete(company):
    from modules.hr.models import ChecklistTemplate, NoticeRule
    api = api_as(company.manager)
    tpl = ChecklistTemplate.objects.filter(entity=company.hq).first()
    url = f"/api/v1/hr/config/checklist-templates/{tpl.pk}/items"
    before = len(api.get(url).json())
    r = api.post(url, {"label": "Remettre le badge", "due_days": 2}, format="json")
    assert r.status_code == 200 and len(r.json()) == before + 1
    item_id = r.json()[-1]["id"]
    assert len(api.post(url, {"remove": item_id}, format="json").json()) == before
    rule = NoticeRule.objects.filter(entity=company.hq).first()
    assert api.delete(f"/api/v1/hr/config/notice-rules/{rule.pk}").status_code == 204
    used = company.etype
    company.person()
    assert api.delete(f"/api/v1/hr/config/employee-types/{used.pk}").status_code == 422


def test_f04_remove_dependent_and_emergency_contact(company):
    api = api_as(company.manager)
    e = company.person()
    base = f"/api/v1/hr/employees/{e.pk}"
    dep = api.post(f"{base}/dependents", {"relation": "child", "last_name": "MBARGA",
                                          "birth_date": "2015-01-01"}, format="json").json()
    assert api.post(f"{base}/remove-dependent", {"dependent_id": dep["id"]}, format="json").status_code == 204
    c = api.post(f"{base}/emergency-contacts", {"name": "Awa", "phone": "690000000"}, format="json").json()
    assert api.post(f"{base}/remove-emergency-contact", {"contact_id": c["id"]}, format="json").status_code == 204
    assert not e.dependents.exists() and not e.emergency_contacts.exists()
