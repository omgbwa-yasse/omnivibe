"""Module 30: plan (RG02, RG03), postings (RG04), disposal (RG05, RG06), revaluation (RG07), inventory (RG08)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from modules.accounting.models import JournalEntry
from modules.fixed_assets import services as svc
from modules.fixed_assets.defaults import install
from modules.fixed_assets.models import Asset, Category, Count
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.events import bus

D = dt.date


def make(f, cost="3600000", years=3, start=None, method="linear", **kw):
    start = start or D(2026, 1, 1)
    a = svc.save_asset(actor=f.boss, entity_id=f.entity.id, name=kw.pop("name", "Photocopieur"), category=f.office,
                       acquisition_date=start, cost=cost, years=years, method=method, **kw)
    return svc.put_in_service(actor=f.boss, asset=a, date=start)


def amounts(a):
    return [(x.year, x.amount) for x in a.plan.order_by("date")]


def test_defaults_idempotent_and_only_with_accounts(f):
    assert set(Category.objects.filter(entity=f.entity).values_list("code", flat=True)) == {
        "software", "buildings", "office", "vehicles"}
    assert install(f.entity.id) == {"categories": 0}


def test_rg02_linear_pro_rata_360(f):
    a = make(f, start=D(2026, 4, 1))
    assert a.number.startswith("IMM-2026-")
    assert amounts(a) == [(2026, Decimal("900000.00")), (2027, Decimal("1200000.00")),
                          (2028, Decimal("1200000.00")), (2029, Decimal("300000.00"))]
    assert a.plan.order_by("date").last().book_value == 0


def test_rg02_declining_switches_to_linear(f):
    a = make(f, cost="1000000", years=5, method="declining")
    assert amounts(a) == [(2026, Decimal("400000.00")), (2027, Decimal("240000.00")), (2028, Decimal("144000.00")),
                          (2029, Decimal("108000.00")), (2030, Decimal("108000.00"))]


def test_rg01_frozen_after_service(f):
    a = make(f)
    with pytest.raises(InvalidTransition):
        svc.save_asset(actor=f.boss, entity_id=f.entity.id, asset=a, cost="1")
    a = svc.save_asset(actor=f.boss, entity_id=f.entity.id, asset=a, location="Bureau 12", holder="Mme Ngo")
    assert a.location == "Bureau 12"
    with pytest.raises(InvalidTransition):
        svc.delete_asset(actor=f.boss, asset=a)
    with pytest.raises(ValidationError):
        svc.save_asset(actor=f.boss, entity_id=f.entity.id, name="X", category=f.office, acquisition_date=D(2026, 1, 1),
                       cost="100", salvage_value="100")


def test_rg04_posting_is_idempotent_and_emits(f, django_capture_on_commit_callbacks):
    a = make(f)
    seen = []
    bus.subscribe("asset.depreciation_posted", lambda e, p: seen.append(p))
    with django_capture_on_commit_callbacks(execute=True):
        r = svc.post_depreciation(actor=f.boss, entity_id=f.entity.id, until=D(2026, 12, 31))
    assert r["lines"] == 1 and r["total"] == Decimal("1200000.00")
    assert svc.post_depreciation(actor=f.boss, entity_id=f.entity.id, until=D(2026, 12, 31))["lines"] == 0
    entry = JournalEntry.objects.get(source="fixed_assets", source_ref__startswith="dep:")
    codes = {(ln.account.code, ln.debit, ln.credit) for ln in entry.lines.all()}
    assert codes == {("68", Decimal("1200000"), Decimal("0")), ("28", Decimal("0"), Decimal("1200000"))}
    assert svc.book_value(a) == Decimal("2400000") and seen[0]["lines"] == 1


def test_rg05_sale_mid_year_with_gain(f):
    a = make(f)
    svc.post_depreciation(actor=f.boss, entity_id=f.entity.id, until=D(2026, 12, 31))
    a = svc.dispose(actor=f.boss, asset=a, date=D(2027, 6, 30), price="2000000", counterpart_account="521")
    assert a.state == Asset.State.DISPOSED and a.disposal_result == Decimal("200000.00")
    assert svc.accumulated(a) == Decimal("1800000.00") and not a.plan.filter(state="planned").exists()
    entry = JournalEntry.objects.get(source_ref=f"disposal:{a.pk}")
    assert sum(ln.debit for ln in entry.lines.all()) == sum(ln.credit for ln in entry.lines.all()) == Decimal("5600000")
    with pytest.raises(InvalidTransition):
        svc.dispose(actor=f.boss, asset=a, date=D(2027, 7, 1), scrap=True, reason="x")


def test_rg05_scrap_needs_reason_and_rg06_components_first(f):
    main = make(f, name="Groupe électrogène")
    part = make(f, cost="600000", name="Alternateur", parent=main.pk)
    with pytest.raises(ValidationError):
        svc.dispose(actor=f.boss, asset=main, date=D(2026, 6, 1), scrap=True, reason="Panne")
    with pytest.raises(ValidationError):
        svc.dispose(actor=f.boss, asset=part, date=D(2026, 6, 1), scrap=True)
    part = svc.dispose(actor=f.boss, asset=part, date=D(2026, 6, 1), scrap=True, reason="Grillé")
    assert part.state == Asset.State.SCRAPPED and part.disposal_result < 0
    assert svc.dispose(actor=f.boss, asset=main, date=D(2026, 6, 1), scrap=True, reason="Panne").state == "scrapped"


def test_rg07_revaluation_replans(f, django_capture_on_commit_callbacks):
    set_setting("fixed_assets", "revaluation.account", "111", actor=f.boss, target_id=f.entity.id)
    a = make(f, cost="1200000")
    svc.post_depreciation(actor=f.boss, entity_id=f.entity.id, until=D(2026, 12, 31))
    with pytest.raises(ValidationError):
        svc.revalue(actor=f.boss, asset=a, date=D(2027, 1, 1), new_value="1000000", reason="")
    r = svc.revalue(actor=f.boss, asset=a, date=D(2027, 1, 1), new_value="1000000", reason="Rapport d'expert")
    a.refresh_from_db()
    assert r.previous_value == Decimal("800000.00") and a.revaluation == Decimal("200000.00")
    assert amounts(a) == [(2026, Decimal("400000.00")), (2027, Decimal("500000.00")), (2028, Decimal("500000.00"))]


def test_rg08_inventory_marks_missing_and_moves(f, django_capture_on_commit_callbacks):
    a = make(f, location="Bureau 1")
    b = make(f, location="Bureau 2", name="Armoire")
    inv = svc.open_inventory(actor=f.boss, entity_id=f.entity.id, name="Inventaire 2026", date=D(2026, 12, 15))
    c = inv.counts.get(asset=a)
    with pytest.raises(ValidationError):
        svc.record_count(actor=f.boss, count=c, status="pending")
    svc.record_count(actor=f.boss, count=c, status="found", location_seen="Salle des mariages")
    seen = []
    bus.subscribe("asset_inventory.closed", lambda e, p: seen.append(p))
    with django_capture_on_commit_callbacks(execute=True):
        svc.close_inventory(actor=f.boss, inventory=inv)
    a.refresh_from_db()
    assert a.location == "Salle des mariages" and inv.counts.get(asset=b).status == Count.Status.MISSING
    assert seen[0]["missing"] == 1
    with pytest.raises(InvalidTransition):
        svc.record_count(actor=f.boss, count=c, status="found")


def test_register_report(f):
    make(f)
    make(f, cost="1000000", name="Bureau")
    svc.post_depreciation(actor=f.boss, entity_id=f.entity.id, until=D(2026, 12, 31))
    row = svc.register(f.entity.id, 2026)["rows"][0]
    assert row["assets"] == 2 and row["gross"] == Decimal("4600000") and row["posted"] > 0
    assert row["book_value"] == row["gross"] - row["accumulated"]


def test_rights_and_isolation(f):
    a = make(f)
    with pytest.raises(PermissionDenied):
        svc.dispose(actor=f.outsider, asset=a, date=D(2026, 6, 1), scrap=True, reason="x")
    with pytest.raises(PermissionDenied):
        svc.post_depreciation(actor=f.outsider, entity_id=f.entity.id, until=D(2026, 12, 31))


def test_api_create_service_and_detail(f):
    from rest_framework.test import APIClient

    client = APIClient()
    client.force_authenticate(f.boss)
    r = client.post("/api/v1/fixed-assets/assets", {"entity_id": f.entity.id, "name": "Moto Yamaha",
                                                    "category_id": f.office.pk, "acquisition_date": "2026-02-01",
                                                    "cost": "1500000", "years": "4"}, format="json")
    assert r.status_code == 201, r.content
    pk = r.json()["id"]
    assert client.post(f"/api/v1/fixed-assets/assets/{pk}/in-service", {}, format="json").status_code == 200
    data = client.get(f"/api/v1/fixed-assets/assets/{pk}").json()
    assert data["state"] == "in_service" and len(data["plan"]) == 5
    outsider = APIClient()
    outsider.force_authenticate(f.outsider)
    assert outsider.get(f"/api/v1/fixed-assets/assets/{pk}").status_code == 403
