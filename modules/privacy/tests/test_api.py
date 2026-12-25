"""API of module 125: partitioning, masking of requests and breaches, transitions, reports, French messages."""
from __future__ import annotations

from django.utils import translation

from modules.privacy.services import requests as reqs

from .conftest import api_as


def test_references_and_rights(co):
    r = api_as(co.employee).get(f"/api/v1/privacy/references?entity={co.ent.id}")
    assert r.status_code == 200 and r.json()["rights"]["declare"] and not r.json()["rights"]["manage"]
    assert len(r.json()["categories"]) == 16
    assert api_as(co.outsider).get(f"/api/v1/privacy/references?entity={co.ent.id}").status_code == 422


def test_processing_flow(co):
    c = api_as(co.dpo)
    r = c.post("/api/v1/privacy/processings", {"entity_id": co.ent.id, "name": "Paie", "legal_basis": "contract",
                                               "purpose": "Payer", "retention": "5 ans",
                                               "category_ids": [co.cat["identity"].id]}, format="json")
    assert r.status_code == 201 and "activate" in r.json()["allowed_actions"]
    pid = r.json()["id"]
    assert c.post(f"/api/v1/privacy/processings/{pid}/activate").json()["status"] == "active"
    assert c.patch(f"/api/v1/privacy/processings/{pid}", {"retention": ""}, format="json").status_code == 422
    lst = c.get(f"/api/v1/privacy/processings?entity={co.ent.id}").json()
    assert lst["total"] == 1 and lst["data"][0]["number"] == "TRT-0001"
    assert api_as(co.employee).get(f"/api/v1/privacy/processings/{pid}").status_code == 404
    assert c.get(f"/api/v1/privacy/reports/registry?entity={co.ent.id}").json()["active"] == 1
    assert api_as(co.employee).get(f"/api/v1/privacy/reports/registry?entity={co.ent.id}").status_code == 403


def test_request_flow_and_masking(co):
    c = api_as(co.dpo)
    r = c.post("/api/v1/privacy/requests", {"entity_id": co.ent.id, "kind": "access", "requester_name": "Jean Ndzi",
                                            "requester_contact": "jean@example.cm"}, format="json")
    assert r.status_code == 201 and r.json()["identity_required"]
    rid = r.json()["id"]
    assert api_as(co.correspondent).get(f"/api/v1/privacy/requests/{rid}").status_code == 404
    assert api_as(co.correspondent).get(f"/api/v1/privacy/requests?entity={co.ent.id}").json()["total"] == 0
    c.post(f"/api/v1/privacy/requests/{rid}/assign", {"handler_id": co.correspondent.pk}, format="json")
    h = api_as(co.correspondent)
    bad = h.post(f"/api/v1/privacy/requests/{rid}/answer", {"response": "x"}, format="json")
    assert bad.status_code == 422
    h.post(f"/api/v1/privacy/requests/{rid}/verify", {"method": "Pièce"}, format="json")
    assert h.post(f"/api/v1/privacy/requests/{rid}/answer", {"response": "ok"}, format="json").json()["status"] == \
        "answered"
    assert h.get(f"/api/v1/privacy/requests/{rid}/find?email=jean@example.cm").status_code == 200


def test_breach_declared_by_employee(co):
    c = api_as(co.employee)
    r = c.post("/api/v1/privacy/breaches", {"entity_id": co.ent.id, "title": "Ordinateur volé",
                                            "description": "Portable du service RH"}, format="json")
    assert r.status_code == 201 and r.json()["allowed_actions"] == ["note"]
    bid = r.json()["id"]
    assert c.post(f"/api/v1/privacy/breaches/{bid}/assess", {"risk": "none"}, format="json").status_code == 403
    assert api_as(co.hr_head).get(f"/api/v1/privacy/breaches/{bid}").status_code == 404
    d = api_as(co.dpo)
    assert d.post(f"/api/v1/privacy/breaches/{bid}/assess", {"risk": "none", "nature": ["availability"]},
                  format="json").json()["risk"] == "none"
    assert d.post(f"/api/v1/privacy/breaches/{bid}/close").json()["status"] == "closed"


def test_french_message(co):
    r = reqs.create_request(actor=co.dpo, entity_id=co.ent.id, kind="erasure", requester_name="Paul")
    with translation.override("fr"):
        c = api_as(co.dpo)
        c.credentials(HTTP_ACCEPT_LANGUAGE="fr")
        res = c.post(f"/api/v1/privacy/requests/{r.id}/reject", {"reason": ""}, format="json")
    assert res.status_code == 422 and "motif" in str(res.json()).lower()
