"""API of module 118: a full engagement, masking of working papers, partitioning, reports, French messages."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.internal_audit.services import references as refs

from .conftest import api_as

SOON = (timezone.localdate() + dt.timedelta(days=30)).isoformat()


def test_engagement_through_the_api(co):
    cae, auditor, auditee, buyer = (api_as(u) for u in (co.cae, co.auditor, co.auditee, co.buyer))
    r = cae.post("/api/v1/internal-audit/audits", {
        "entity_id": co.ent.id, "type_id": co.ops.id, "title": "Achats", "lead_id": co.auditor.pk,
        "area_id": co.area.id, "objectives": "Maîtrise des engagements"}, format="json")
    assert r.status_code == 201, r.content
    aid = r.json()["id"]
    url = f"/api/v1/internal-audit/audits/{aid}"
    assert auditor.post(f"{url}/start").json()["status"] == "fieldwork"
    d = auditor.get(url).json()
    for c in d["checks"]:
        auditor.post(f"{url}/checks/{c['id']}/record", {"result": "conform"}, format="json")
    r = auditor.post(f"{url}/findings", {"title": "BC non signés", "severity": "major", "condition": "3/10",
                                         "recommendation": "Signer"}, format="json")
    fid = r.json()["findings"][0]["id"]
    # working papers and draft findings stay with the team
    seen = auditee.get(url).json()
    assert seen["checks"] == [] and seen["findings"] == [] and seen["working_papers"] is False
    auditor.post(f"{url}/opinion", {"opinion": "needs_improvement"}, format="json")
    r = auditor.post(f"{url}/draft")
    assert r.json()["status"] == "reporting", r.content
    seen = auditee.get(url).json()
    assert seen["findings"][0]["ref"] == "F1" and seen["checks"] == [] and "respond" in seen["allowed_actions"]
    auditee.post(f"{url}/findings/{fid}/respond", {"agreed": True, "response": "OK"}, format="json")
    r = auditee.post(f"{url}/findings/{fid}/actions", {"description": "Circuit", "owner_id": co.buyer.pk,
                                                       "due_on": SOON}, format="json")
    assert r.status_code == 201, r.content
    assert auditor.post(f"{url}/issue").status_code == 403
    assert cae.post(f"{url}/issue").json()["status"] == "issued"
    mine = buyer.get(f"/api/v1/internal-audit/actions?entity={co.ent.id}&scope=mine").json()
    assert len(mine) == 1 and mine[0]["can_implement"]
    xid = mine[0]["id"]
    assert buyer.post(f"/api/v1/internal-audit/actions/{xid}/implement", {"evidence": "Fait"},
                      format="json").json()["status"] == "implemented"
    assert auditor.post(f"/api/v1/internal-audit/actions/{xid}/verify", {"accepted": True},
                        format="json").json()["status"] == "verified"
    assert cae.post(f"{url}/close").json()["status"] == "closed"
    assert len(auditor.get(f"{url}/history").json()) > 0 and auditee.get(f"{url}/history").json() == []


def test_partitioning_and_rights(co):
    a = co.audit()
    out = api_as(co.outsider)
    assert out.get(f"/api/v1/internal-audit/audits/{a.id}").status_code == 404
    assert out.get(f"/api/v1/internal-audit/references?entity={co.ent.id}").status_code == 422
    assert api_as(co.committee).get(f"/api/v1/internal-audit/audits/{a.id}").status_code == 404   # not issued
    lst = api_as(co.auditee).get(f"/api/v1/internal-audit/audits?entity={co.ent.id}").json()
    assert [x["id"] for x in lst["data"]] == [str(a.id)]
    refs_ = api_as(co.auditee).get(f"/api/v1/internal-audit/references?entity={co.ent.id}").json()
    assert refs_["areas"] == [] and refs_["rights"]["manage"] is False
    assert api_as(co.auditor).post("/api/v1/internal-audit/plans", {"entity_id": co.ent.id, "year": 2027},
                                   format="json").status_code == 403


def test_references_plans_and_reports(co):
    cae = api_as(co.cae)
    r = cae.post("/api/v1/internal-audit/references/areas", {
        "entity_id": co.ent.id, "code": "treasury", "labels": {"fr": "Trésorerie"}, "risk": "critical",
        "cycle_months": 12}, format="json")
    assert r.status_code == 201, r.content
    r = cae.post("/api/v1/internal-audit/references/types", {
        "entity_id": co.ent.id, "code": "hse", "labels": {"fr": "HSE"}, "prefix": "HSE",
        "checklist": ["EPI portés", "Registre à jour"]}, format="json")
    assert r.status_code == 201
    year = timezone.localdate().year
    pid = cae.post("/api/v1/internal-audit/plans", {"entity_id": co.ent.id, "year": year}, format="json").json()["id"]
    co.audit(plan_id=pid)
    assert cae.post(f"/api/v1/internal-audit/plans/{pid}/approve").json()["status"] == "approved"
    refs_ = cae.get(f"/api/v1/internal-audit/references?entity={co.ent.id}").json()
    assert refs_["plans"][0]["audits"] == 1 and any(t["code"] == "hse" for t in refs_["types"])
    for code in ("plan", "findings", "actions", "coverage"):
        assert api_as(co.committee).get(f"/api/v1/internal-audit/reports/{code}?entity={co.ent.id}").status_code == 200
    assert api_as(co.auditor).get(f"/api/v1/internal-audit/reports/plan?entity={co.ent.id}").status_code == 403
    assert api_as(co.committee).get(f"/api/v1/internal-audit/reports/plan?entity={co.ent.id}").json()["planned"] == 1


def test_errors_are_translated(co):
    from django.utils import translation
    with translation.override("fr"), pytest.raises(ValidationError, match="Indiquez un libellé"):
        refs.save_area(actor=co.cae, entity_id=co.ent.id, code="x", labels={})
