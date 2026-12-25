"""Offline till: snapshot, sales replayed once, refusals with their reason, rights, age limit."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from addons.offline.models import OfflineOperation
from modules.pos.models import PosOrder, PosRegister
from modules.stock import services as stock
from omni.sector_testing import shop_world, stock_in
from omni.testing import UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def till():
    w = shop_world()
    w.p = w.product(name="Savon", price="500")
    stock_in(w, w.p, 20)
    w.reg = PosRegister.objects.create(entity=w.entity, name="Caisse 1")
    w.boss = UserFactory(is_superuser=True)
    w.http = APIClient()
    w.http.force_authenticate(w.boss)
    return w


def sync(w, ops, user=None):
    http = w.http
    if user is not None:
        http = APIClient()
        http.force_authenticate(user)
    return http.post("/api/v1/offline/pos/sync", {"entity": w.entity.pk, "device": "test", "operations": ops},
                     format="json")


def at(minutes=0):
    return (timezone.now() - dt.timedelta(minutes=minutes)).isoformat()


def sale(n, qty=2, paid="1000", price="500"):
    return {"id": f"sale-{n}", "kind": "sale", "at": at(5),
            "data": {"register": None, "local_number": f"H-1-{n}",
                     "lines": [{"product": None, "quantity": qty, "unit_price": price}],
                     "payments": [{"method": "cash", "amount": paid}]}}


def fill(w, op):
    op["data"]["register"] = w.reg.pk
    for ln in op["data"].get("lines", []):
        ln["product"] = w.p.pk
    return op


def test_snapshot_lists_registers_and_catalogue(till):
    r = till.http.get(f"/api/v1/offline/pos/snapshot?entity={till.entity.pk}")
    assert r.status_code == 200
    body = r.json()
    assert body["registers"][0]["name"] == "Caisse 1" and body["registers"][0]["session"] is None
    assert body["products"][0]["name"] == "Savon" and Decimal(body["products"][0]["stock"]) == 20


def test_day_replayed_in_order_and_once(till):
    ops = [{"id": "open-1", "kind": "open", "at": at(30), "data": {"register": till.reg.pk, "opening_cash": "5000"}},
           fill(till, sale(1)), fill(till, sale(2, qty=1, paid="1000")),
           {"id": "close-1", "kind": "close", "at": at(1), "data": {"register": till.reg.pk, "counted_cash": "6500"}}]
    res = sync(till, ops).json()["results"]
    assert [x["status"] for x in res] == ["applied"] * 4, res
    assert res[2]["result"]["change"] == "500.00"
    assert PosOrder.objects.filter(origin__startswith="offline").count() == 2
    assert stock.available(till.p) == 17
    again = sync(till, ops).json()["results"]          # the phone sends the same day again
    assert all(x.get("duplicate") for x in again)
    assert PosOrder.objects.count() == 2 and OfflineOperation.objects.count() == 4


def test_refusal_is_kept_with_reason_and_does_not_stop_the_rest(till):
    ops = [{"id": "open-2", "kind": "open", "at": at(20), "data": {"register": till.reg.pk}},
           fill(till, sale(3, paid="100")),           # RG02 not enough paid
           fill(till, sale(4))]
    res = sync(till, ops).json()["results"]
    assert [x["status"] for x in res] == ["applied", "refused", "applied"]
    assert "insuffisant" in res[1]["error"]


def test_price_changed_is_reported(till):
    sync(till, [{"id": "open-3", "kind": "open", "at": at(9), "data": {"register": till.reg.pk}}])
    res = sync(till, [fill(till, sale(5, qty=1, paid="450", price="450"))]).json()["results"]
    assert res[0]["status"] == "applied" and res[0]["result"]["price_changed"] == ["Savon"]


def test_too_old_or_future_operations_are_refused(till):
    old = {"id": "open-old", "kind": "open", "at": (timezone.now() - dt.timedelta(days=5)).isoformat(),
           "data": {"register": till.reg.pk}}
    future = {"id": "open-fut", "kind": "open", "at": (timezone.now() + dt.timedelta(hours=2)).isoformat(),
              "data": {"register": till.reg.pk}}
    res = sync(till, [old, future]).json()["results"]
    assert [x["status"] for x in res] == ["refused", "refused"]
    assert "ancienne" in res[0]["error"] and "futur" in res[1]["error"]


def test_rights_are_checked(till):
    nobody = UserFactory()
    r = sync(till, [{"id": "x", "kind": "open", "at": at(), "data": {"register": till.reg.pk}}], user=nobody)
    assert r.status_code == 403 and not OfflineOperation.objects.exists()
