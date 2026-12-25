from __future__ import annotations

from .conftest import api_as

SIG = "data:image/png;base64,iVBORw0KGgo="


def test_request_schedule_execute_validate(co):
    sales, disp, paul = api_as(co.sales), api_as(co.dispatcher), api_as(co.paul)
    r = sales.post("/api/v1/field/interventions", {
        "entity_id": co.ent.id, "customer_id": str(co.customer.id), "type_id": co.repair.id,
        "site_id": str(co.site.id), "title": "Clim en panne", "priority": "high"}, format="json")
    assert r.status_code == 201, r.content
    body = r.json()
    assert body["site"]["masked"] and "phone" not in body["site"]          # RG10 for the requester
    url = f"/api/v1/field/interventions/{body['id']}"
    assert disp.get(url).json()["site"]["phone"] == "+237 699 11 22"
    r = disp.post(f"{url}/schedule", {"technician_id": co.paul.pk, "start": co.at(9).isoformat()}, format="json")
    assert r.status_code == 200 and r.json()["status"] == "scheduled"
    day = paul.get(f"/api/v1/field/my-day?day={co.at(9).date().isoformat()}").json()
    assert len(day["data"]) == 1 and "arrive" in day["data"][0]["allowed_actions"]
    assert paul.post(f"{url}/start-travel").status_code == 200
    assert paul.post(f"{url}/arrive", {"latitude": "4.05", "longitude": "9.70"}, format="json").json()[
        "status"] == "on_site"
    r = paul.post(f"{url}/complete", {"report": "Réparé", "checklist": co.checklist, "signature": SIG,
                                      "signed_by": "Mme Ngo",
                                      "parts": [{"label": "Fusible", "quantity": "2", "unit_cost": "500"}]},
                  format="json")
    assert r.status_code == 200, r.content
    assert r.json()["status"] == "done" and r.json()["parts"][0]["label"] == "Fusible"
    assert sales.get(url).json()["signature_image"] is None                # masked for the requester
    r = disp.post(f"{url}/validate", {"billable": True}, format="json")
    assert r.json()["status"] == "closed"
    assert len(disp.get(f"{url}/history").json()) >= 4


def test_errors_and_isolation(co):
    i = co.request()
    url = f"/api/v1/field/interventions/{i.id}"
    assert api_as(co.outsider).get(url).status_code == 404
    assert api_as(co.paul).get(url).status_code == 404                   # not his, not the requester
    r = api_as(co.dispatcher).post(f"{url}/schedule", {"technician_id": co.sales.pk,
                                                       "start": co.at(9).isoformat()}, format="json")
    assert r.status_code == 422
    assert api_as(co.dispatcher).post(f"{url}/start-travel").status_code in (403, 409)
    assert api_as(co.dispatcher).post(f"{url}/cancel", {"reason": ""}, format="json").status_code == 422
    lst = api_as(co.dispatcher).get(f"/api/v1/field/interventions?entity={co.ent.id}&priority=normal").json()
    assert lst["total"] == 1


def test_planning_references_sites_reports(co):
    co.scheduled()
    co.request(priority="urgent")
    disp = api_as(co.dispatcher)
    p = disp.get(f"/api/v1/field/planning?entity={co.ent.id}&day={co.at(9).date().isoformat()}").json()
    paul_row = next(t for t in p["technicians"] if t["user_id"] == co.paul.pk)
    assert len(paul_row["slots"]) == 1 and p["queue"][0]["priority"] == "urgent"
    refs = disp.get(f"/api/v1/field/references?entity={co.ent.id}").json()
    assert {t["code"] for t in refs["types"]} >= {"repair", "installation"} and refs["rights"]["dispatch"]
    assert not api_as(co.paul).get(f"/api/v1/field/references?entity={co.ent.id}").json()["rights"]["dispatch"]
    r = disp.post("/api/v1/field/sites", {"entity_id": co.ent.id, "customer_id": str(co.customer.id),
                                          "name": "Annexe", "city": "Kribi"}, format="json")
    assert r.status_code == 201
    assert api_as(co.sales).post("/api/v1/field/sites", {"entity_id": co.ent.id, "customer_id": str(co.customer.id),
                                                         "name": "Non"}, format="json").status_code == 403
    sites = api_as(co.sales).get(f"/api/v1/field/customer-sites?entity={co.ent.id}&customer={co.customer.id}")
    assert {s["name"] for s in sites.json()} == {"Officine", "Annexe"} and "phone" not in sites.json()[0]
    for code in ("activity", "service", "times", "parts"):
        assert disp.get(f"/api/v1/field/reports/{code}?entity={co.ent.id}").status_code == 200
    assert api_as(co.paul).get(f"/api/v1/field/reports/activity?entity={co.ent.id}").status_code == 403
    r = disp.post("/api/v1/field/technicians", {"entity_id": co.ent.id, "user_id": co.sales.pk,
                                                "skills": "froid, Électricité"}, format="json")
    assert r.status_code == 201 and r.json()["skills"] == ["froid", "électricité"]
