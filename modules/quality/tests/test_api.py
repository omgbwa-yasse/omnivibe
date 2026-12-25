from __future__ import annotations

from .conftest import api_as


def test_declare_analyse_plan_complete_verify(co):
    alice, buyer = api_as(co.alice), api_as(co.buyer)
    r = alice.post("/api/v1/quality/nonconformities", {
        "entity_id": co.ent.id, "title": "Capsules défectueuses", "process_id": str(co.purchasing.id),
        "category_id": co.product.id, "source": "supplier"}, format="json")
    assert r.status_code == 201, r.content
    nc = r.json()
    assert nc["owner_name"] and nc["allowed_actions"] == []                # Alice only declared it
    url = f"/api/v1/quality/nonconformities/{nc['id']}"
    assert "start_analysis" in buyer.get(url).json()["allowed_actions"]
    assert buyer.post(f"{url}/start-analysis").json()["status"] == "analysis"
    r = buyer.post(f"{url}/actions", {"title": "Auditer le fournisseur", "owner_id": co.bob.pk}, format="json")
    assert r.status_code == 422 and "root_cause" in str(r.content)        # RG02
    assert buyer.patch(url, {"root_cause": "Lot non contrôlé à réception"}, format="json").status_code == 200
    r = buyer.post(f"{url}/actions", {"title": "Auditer le fournisseur", "owner_id": co.bob.pk}, format="json")
    assert r.status_code == 201 and r.json()["status"] == "in_treatment"
    action_id = r.json()["actions"][0]["id"]
    bob = api_as(co.bob)
    mine = bob.get(f"/api/v1/quality/actions?entity={co.ent.id}&scope=mine").json()
    assert mine["total"] == 1 and "complete" in mine["data"][0]["allowed_actions"]
    assert bob.post(f"/api/v1/quality/actions/{action_id}/complete", {"result": ""}, format="json").status_code == 422
    assert bob.post(f"/api/v1/quality/actions/{action_id}/complete", {"result": "Audit fait"},
                    format="json").status_code == 200
    ver = api_as(co.verifier)
    todo = ver.get(f"/api/v1/quality/actions?entity={co.ent.id}&scope=to_verify").json()
    assert todo["total"] == 1 and "verify" in todo["data"][0]["allowed_actions"]
    assert ver.post(f"/api/v1/quality/actions/{action_id}/verify", {"comment": "ok"},
                    format="json").status_code == 422                      # verdict missing
    assert ver.post(f"/api/v1/quality/actions/{action_id}/verify", {"effective": True, "comment": "Conforme"},
                    format="json").status_code == 200
    got = buyer.get(url)
    assert got.status_code == 200, got.content
    assert got.json()["status"] == "closed"
    assert len(buyer.get(f"{url}/history").json()) >= 3


def test_lists_and_isolation(co):
    co.nc()
    co.nc(actor=co.buyer, process_id=co.purchasing.id)
    assert api_as(co.manager).get(f"/api/v1/quality/nonconformities?entity={co.ent.id}").json()["total"] == 2
    assert api_as(co.alice).get(f"/api/v1/quality/nonconformities?entity={co.ent.id}").json()["total"] == 1
    assert api_as(co.outsider).get(f"/api/v1/quality/nonconformities?entity={co.ent.id}").json()["total"] == 0
    nc = co.nc()
    assert api_as(co.outsider).get(f"/api/v1/quality/nonconformities/{nc.id}").status_code == 404


def test_processes_objectives_measurements(co):
    m = api_as(co.manager)
    r = m.post("/api/v1/quality/processes", {"entity_id": co.ent.id, "code": "R03", "name": "Livraison",
                                             "owner_id": co.alice.pk}, format="json")
    assert r.status_code == 201
    pid = r.json()["id"]
    r = m.post(f"/api/v1/quality/processes/{pid}/objectives", {"title": "Livraisons à l'heure", "target": "95",
                                                               "unit_label": "%"}, format="json")
    assert r.status_code == 201
    oid = r.json()["id"]
    r = api_as(co.alice).post(f"/api/v1/quality/objectives/{oid}/measurements",
                              {"period_end": "2026-11-30", "value": "97"}, format="json")
    assert r.status_code == 201 and r.json()["achieved"] is True
    listed = api_as(co.alice).get(f"/api/v1/quality/processes?entity={co.ent.id}").json()["data"]
    assert any(p["code"] == "R03" and p["objectives"][0]["last_value"] for p in listed)
    assert api_as(co.bob).post(f"/api/v1/quality/objectives/{oid}/measurements",
                               {"period_end": "2026-11-30", "value": "1"}, format="json").status_code == 403


def test_reviews_and_reports(co):
    m = api_as(co.manager)
    r = m.post("/api/v1/quality/reviews", {"entity_id": co.ent.id, "title": "Revue 2026", "held_on": "2026-12-15",
                                           "period_start": "2026-01-01", "period_end": "2026-12-15"}, format="json")
    assert r.status_code == 201
    rid = r.json()["id"]
    assert "nonconformities" in m.get(f"/api/v1/quality/reviews/{rid}").json()["inputs"]
    held = m.post(f"/api/v1/quality/reviews/{rid}/hold", {"conclusions": "OK"}, format="json")
    assert held.json()["status"] == "held"
    r = m.post(f"/api/v1/quality/reviews/{rid}/decisions", {"text": "Former les opérateurs", "owner_id": co.bob.pk},
               format="json")
    assert r.json()["decisions"][0]["action_number"]
    assert api_as(co.alice).get(f"/api/v1/quality/reviews?entity={co.ent.id}").json()["total"] == 0
    for code in ("nonconformities", "actions", "objectives", "complaints"):
        assert m.get(f"/api/v1/quality/reports/{code}?entity={co.ent.id}").status_code == 200
    assert api_as(co.alice).get(f"/api/v1/quality/reports/actions?entity={co.ent.id}").status_code == 403


def test_references(co):
    r = api_as(co.alice).get(f"/api/v1/quality/references?entity={co.ent.id}").json()
    assert len(r["categories"]) == 8 and len(r["processes"]) == 6
