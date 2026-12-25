"""API of module 36: rights, masking of recipient details, round flow, public tracking, French messages."""
from __future__ import annotations

from django.utils import timezone, translation
from rest_framework.test import APIClient

from .conftest import api_as

TODAY = timezone.localdate().isoformat()


def test_references_and_vehicle(co):
    r = api_as(co.manager).get(f"/api/v1/fleet/references?entity={co.ent.id}")
    assert r.status_code == 200 and len(r.json()["vehicle_types"]) == 7 and r.json()["rights"]["manage"]
    assert api_as(co.alice).get(f"/api/v1/fleet/references?entity={co.ent.id}").json()["drivers"] == []
    c = api_as(co.manager)
    v = c.post("/api/v1/fleet/vehicles", {"entity_id": co.ent.id, "plate": "lt 9 zz", "type_id": co.types["van"].id,
                                          "odometer": 500}, format="json")
    assert v.status_code == 201 and v.json()["plate"] == "LT 9 ZZ" and len(v.json()["document_problems"]) == 4
    assert api_as(co.dispatcher).post("/api/v1/fleet/vehicles", {"entity_id": co.ent.id, "plate": "X",
                                                                 "type_id": co.types["van"].id},
                                      format="json").status_code == 403
    vid = v.json()["id"]
    r = c.post(f"/api/v1/fleet/vehicles/{vid}/fuel", {"litres": 30, "amount": 25000, "odometer": 400}, format="json")
    assert r.status_code == 422
    assert api_as(co.outsider).get(f"/api/v1/fleet/vehicles/{vid}").status_code == 403


def test_round_flow_masking_and_tracking(co):
    van, alice = co.vehicle(), co.driver(co.alice)
    d = co.delivery()
    disp = api_as(co.dispatcher)
    r = disp.post("/api/v1/fleet/rounds", {"entity_id": co.ent.id, "date": TODAY, "vehicle_id": str(van.pk),
                                           "driver_id": str(alice.pk), "delivery_ids": [str(d.pk)]}, format="json")
    assert r.status_code == 201 and r.json()["deliveries"] == 1
    rid = r.json()["id"]
    me = api_as(co.alice)
    mine = me.get(f"/api/v1/fleet/my?entity={co.ent.id}").json()
    assert len(mine) == 1 and mine[0]["stops"][0]["address"] == "Rue Joss, Douala"
    assert api_as(co.management).get(f"/api/v1/fleet/deliveries/{d.pk}").json()["address"] == ""
    assert api_as(co.bruno).get(f"/api/v1/fleet/deliveries/{d.pk}").status_code == 404
    assert me.post(f"/api/v1/fleet/rounds/{rid}/start", {"start_km": 10010}, format="json").json()["status"] == \
        "in_progress"
    res = me.post(f"/api/v1/fleet/deliveries/{d.pk}/deliver", {"received_by": "M. Eko"}, format="json")
    assert res.json()["status"] == "delivered"
    assert me.post(f"/api/v1/fleet/rounds/{rid}/complete", {"end_km": 10050}, format="json").json()["status"] == \
        "completed"
    code = disp.get(f"/api/v1/fleet/deliveries/{d.pk}").json()["tracking_code"]
    t = APIClient().get(f"/api/v1/fleet/track/{code}")
    assert t.status_code == 200 and t.json()["status"] == "delivered" and "Joss" not in str(t.json())
    assert APIClient().get("/api/v1/fleet/track/NOPE").status_code == 404
    rep = api_as(co.management).get(f"/api/v1/fleet/reports/deliveries?entity={co.ent.id}")
    assert rep.status_code == 200 and rep.json()["delivered"] == 1
    assert me.get(f"/api/v1/fleet/reports/costs?entity={co.ent.id}").status_code == 403


def test_french_message(co):
    with translation.override("fr"):
        c = api_as(co.dispatcher)
        c.credentials(HTTP_ACCEPT_LANGUAGE="fr")
        res = c.post("/api/v1/fleet/rounds", {"entity_id": co.ent.id, "date": TODAY}, format="json")
    assert res.status_code == 422 and "véhicule" in str(res.json()).lower()
