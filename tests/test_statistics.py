"""Statistics app (omni/statistics.py): filters, grouping, measures, rights and exports."""
import pytest
from rest_framework.test import APIClient

from modules.sales import services as sales
from omni.sector_testing import shop_world
from omni.testing import PositionFactory, UnitFactory, holder

pytestmark = pytest.mark.django_db
URL = "/api/v1/statistics/sales/sales-documents"


def _client(user):
    from rest_framework.authtoken.models import Token
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")
    return c


@pytest.fixture
def world():
    w = shop_world()
    unit = UnitFactory(entity=w.entity)
    reader = holder(PositionFactory(unit=unit, title="Lecteur"), "sales.view")
    nobody = holder(PositionFactory(unit=unit, title="Stagiaire"))
    paid = sales.create_invoice(entity=w.entity, lines=[{"label": "A", "unit_price": 1000}])
    sales.register_payment(paid, amount=paid.total)
    sales.create_invoice(entity=w.entity, customer=w.contact("Client B"), lines=[{"label": "B", "unit_price": 500}])
    return w, reader, nobody


def test_rights(world):
    w, reader, nobody = world
    assert _client(nobody).get(URL, {"entity": w.entity.pk}).status_code == 403
    assert _client(reader).get(URL).status_code == 400
    assert _client(reader).get("/api/v1/statistics/sales/nothing", {"entity": w.entity.pk}).status_code == 404


def test_group_filter_and_measure(world):
    w, reader, _ = world
    c = _client(reader)
    data = c.get(URL, {"entity": w.entity.pk, "group": "state"}).json()
    assert data["total"] == 2 and sum(g["count"] for g in data["groups"]) == 2
    assert all(g["label"] and g["label"] != g["key"] for g in data["groups"])
    data = c.get(URL, {"entity": w.entity.pk, "state": "paid", "measure": "sum:total"}).json()
    assert data["total"] == 1 and data["measure"] == "sum" and float(data["value"]) > 0
    data = c.get(URL, {"entity": w.entity.pk, "measure": "sum:unknown", "group": "date"}).json()
    assert data["measure"] == "count" and data["groups"][0]["key"][:4].isdigit()
    rows = c.get(URL, {"entity": w.entity.pk, "rows": 1, "limit": 1}).json()
    assert rows["total"] == 2 and len(rows["rows"]) == 1 and rows["truncated"] is True


def test_exports(world):
    w, reader, _ = world
    c = _client(reader)
    r = c.get(URL, {"entity": w.entity.pk, "group": "state", "format": "csv"})
    assert r["Content-Type"].startswith("text/csv") and "Groupe;Fiches;Valeur" in r.content.decode("utf-8-sig")
    r = c.get(URL, {"entity": w.entity.pk, "rows": 1, "format": "xlsx"})
    assert r.status_code == 200 and r.content[:2] == b"PK" and "attachment" in r["Content-Disposition"]


def test_base_module_hides_sensitive_fields():
    from omni.statistics import _base_resources
    hr = {name: hidden for _, name, _, hidden in _base_resources("hr")}
    assert "employee" in hr and "social_security_number" in hr["employee"]
    perms = {name: perm for _, name, perm, _ in _base_resources("maintenance")}
    assert perms and set(perms.values()) <= {"maintenance.view"} | {f"maintenance.view_{n}" for n in perms}


def test_link_filter_options(world):
    w, reader, _ = world
    c = _client(reader)
    from modules.sales.models import SalesDocument
    link = next(f for f in SalesDocument._meta.concrete_fields
                if f.many_to_one and f.name not in ("entity", "created_by")
                and SalesDocument.objects.exclude(**{f"{f.attname}__isnull": True}).exists())
    opts = c.get(URL, {"entity": w.entity.pk, "options": link.attname}).json()["options"]
    assert opts and all(o["label"] for o in opts)
    total = c.get(URL, {"entity": w.entity.pk, link.attname: opts[0]["value"]}).json()["total"]
    assert 1 <= total <= 2
    assert c.get(URL, {"entity": w.entity.pk, "options": "state"}).json() == {"options": []}
