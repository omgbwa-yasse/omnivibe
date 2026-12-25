"""omni.sector resources: rights per entity, locked fields, business actions."""
import pytest
from rest_framework.test import APIClient

from modules.sales import services as sales
from omni.sector_testing import shop_world
from omni.testing import PositionFactory, UnitFactory, holder

pytestmark = pytest.mark.django_db


def _client(user):
    from rest_framework.authtoken.models import Token
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")
    return c


def test_rights_and_locked_state():
    w = shop_world()
    unit = UnitFactory(entity=w.entity)
    manager = holder(PositionFactory(unit=unit, title="Comptable"), "sales.view", "sales.manage", "sales.operate")
    reader = holder(PositionFactory(unit=unit, title="Lecteur"), "sales.view")
    nobody = holder(PositionFactory(unit=unit, title="Stagiaire"))
    inv = sales.create_invoice(entity=w.entity, lines=[{"label": "A", "unit_price": 1000}])
    url = f"/api/v1/sales/sales-documents/{inv.pk}"
    assert _client(nobody).get(url).status_code == 404
    assert _client(reader).get(url).status_code == 200
    assert _client(reader).patch(url, {"notes": "x"}, format="json").status_code == 404
    r = _client(manager).patch(url, {"state": "paid", "notes": "ok"}, format="json")
    assert r.status_code == 200 and r.json()["state"] == "posted" and r.json()["notes"] == "ok"
    assert _client(reader).post(f"{url}/pay", {"amount": 1000}, format="json").status_code == 403
    r = _client(manager).post(f"{url}/pay", {"amount": 1000}, format="json")
    assert r.status_code == 200 and r.json()["state"] == "paid"
    assert _client(reader).post("/api/v1/sales/sales-documents", {"entity_id": w.entity.pk, "date": "2026-01-01",
                                                                   "currency": "XAF"}, format="json").status_code == 403


def test_schema_describes_objects_fields_and_actions():
    w = shop_world()
    unit = UnitFactory(entity=w.entity)
    user = holder(PositionFactory(unit=unit, title="Réception"), "hotel.view", "hotel.operate")
    nobody = holder(PositionFactory(unit=unit, title="Stagiaire"))
    assert _client(nobody).get("/api/v1/hotel/_schema").status_code == 403
    data = _client(user).get("/api/v1/hotel/_schema").json()
    assert data["rights"] == {"view": True, "manage": False, "operate": True}
    res = {r["model"]: r for r in data["resources"]}
    reservation = res["Reservation"]
    assert reservation["label"] == "réservation" and reservation["label_plural"] == "réservations"
    fields = {f["name"]: f for f in reservation["fields"]}
    assert fields["guest_id"]["related"] == {"endpoint": "contacts", "label_field": "name"}
    assert fields["state"]["writable"] is False and fields["state"]["choices"][0]["label"] == "Confirmé"
    assert {a["name"] for a in reservation["actions"]} >= {"check-in", "check-out", "charge"}
    charge = next(a for a in reservation["actions"] if a["name"] == "charge")
    assert [p["name"] for p in charge["params"]] == ["label", "amount"]
    assert res["RoomType"]["children"][0]["fk"] in ("room_type_id",)


def test_rows_carry_readable_labels():
    w = shop_world()
    unit = UnitFactory(entity=w.entity)
    user = holder(PositionFactory(unit=unit, title="Comptable"), "sales.view")
    inv = sales.create_invoice(entity=w.entity, customer=w.contact("Mme Ngo"), lines=[{"label": "A", "unit_price": 10}])
    row = _client(user).get(f"/api/v1/sales/sales-documents/{inv.pk}").json()
    assert row["_label"] == inv.number and row["customer_label"] == "Mme Ngo"


def test_universal_picker_search_and_alphabet():
    """`q` searches the text fields, `starts` filters on the label field (universal picker)."""
    w = shop_world()
    unit = UnitFactory(entity=w.entity)
    user = holder(PositionFactory(unit=unit, title="Comptable"), "sales.view", "sales.manage")
    for label in ("Alpha", "Beta"):
        sales.create_invoice(entity=w.entity, lines=[{"label": label, "unit_price": 1000}], notes=label)
    c = _client(user)
    base = f"/api/v1/sales/sales-documents?entity={w.entity.pk}"
    assert c.get(f"{base}&q=zzzz-none").json()["total"] == 0
    total = c.get(base).json()["total"]
    assert c.get(f"{base}&q=").json()["total"] == total
    assert c.get(f"{base}&starts=").json()["total"] == total
