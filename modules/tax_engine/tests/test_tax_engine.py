"""Module 26 — pack defaults (T11), dated rates (RG01, RG02), computation (RG03–RG08), rights, API."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from modules.tax_engine import permissions as P
from modules.tax_engine import services as svc
from modules.tax_engine.models import Tax
from omni.core.configuration import status
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import EntityFactory, PositionFactory, UnitFactory, UserFactory, holder
from omni.testing_core import api_as

D = dt.date(2026, 6, 1)


@pytest.fixture
def cm(db):
    entity = EntityFactory(country="CM", currency="XAF")
    svc.install_defaults(entity_id=entity.id)
    unit = UnitFactory(entity=entity)
    return type("H", (), {"entity": entity, "boss": holder(PositionFactory(unit=unit), *P.ALL),
                          "clerk": holder(PositionFactory(unit=unit), P.VIEW),
                          "outsider": holder(PositionFactory(unit=UnitFactory(entity=EntityFactory())), *P.ALL)})


def _one(entity_id, amount, group="tva_19_25", currency="XAF", **kw):
    return svc.compute(entity_id=entity_id, on=D, currency=currency,
                       lines=[svc.Line(key="1", amount=Decimal(amount), group=group)], **kw)


def test_defaults_idempotent_and_never_overwrite(cm):
    tva = Tax.objects.get(entity=cm.entity, code="tva")
    tva.name = "TVA locale"
    tva.save()
    assert svc.install_defaults(entity_id=cm.entity.id) == {"regimes": 0, "taxes": 0, "rates": 0, "groups": 0,
                                                             "mappings": 0}
    assert Tax.objects.get(pk=tva.pk).name == "TVA locale"
    assert all(c.ok for c in status("tax_engine", cm.entity.id) if c.blocking)


def test_no_pack_installs_nothing(db):
    e = EntityFactory(country="ZZ", currency="USD")
    assert sum(svc.install_defaults(entity_id=e.id).values()) == 0
    assert not next(c for c in status("tax_engine", e.id) if c.code == "C01").ok


def test_rg03_cameroon_vat_with_municipal_surcharge(cm):
    r = _one(cm.entity.id, 100000)
    assert r["totals"] == {"base": "100000", "tax": "19250", "total": "119250"}
    assert [t["amount"] for t in r["lines"][0]["taxes"]] == ["17500", "1750"]
    assert r["by_tax"][0]["account"] == "4431"


def test_rg05_price_including_tax(cm):
    r = _one(cm.entity.id, 119250, prices_include=True)
    assert r["totals"] == {"base": "100000", "tax": "19250", "total": "119250"}
    odd = _one(cm.entity.id, 1000, prices_include=True)          # base + taxes always equals the amount
    assert odd["lines"][0]["total"] == "1000"


def test_rg06_regime_substitution(cm):
    r = _one(cm.entity.id, 100000, regime="export")
    assert r["totals"]["tax"] == "0" and [t["code"] for t in r["lines"][0]["taxes"]] == ["tva0"]


def test_rg01_rg02_dated_rates(cm):
    tva = Tax.objects.get(entity=cm.entity, code="tva")
    svc.add_rate(actor=cm.boss, tax=tva, value="18", valid_from=dt.date(2027, 1, 1))
    assert svc.rate_at(tva, dt.date(2026, 12, 31)) == Decimal("17.5")
    assert svc.rate_at(Tax.objects.get(pk=tva.pk), dt.date(2027, 1, 1)) == Decimal("18")
    with pytest.raises(ValidationError):
        svc.add_rate(actor=cm.boss, tax=tva, value="19", valid_from=dt.date(2026, 1, 1))     # before the last start
    with pytest.raises(ValidationError):
        svc.add_rate(actor=cm.boss, tax=tva, value="-1", valid_from=dt.date(2028, 1, 1))


def test_rg04_document_rounding_and_currency_decimals(db):
    e = EntityFactory(country="FR", currency="EUR")
    svc.install_defaults(entity_id=e.id)
    lines = [svc.Line(key=str(i), amount=Decimal("0.33"), group="tva55") for i in range(3)]
    per_line = svc.compute(entity_id=e.id, on=D, currency="EUR", lines=lines)
    assert per_line["totals"]["tax"] == "0.06"                  # 3 × round(0.01815) = 0.06
    set_setting("tax_engine", "rounding.method", "document", actor=UserFactory(is_superuser=True), target_id=e.id)
    per_doc = svc.compute(entity_id=e.id, on=D, currency="EUR", lines=lines)
    assert per_doc["totals"]["tax"] == "0.05"                   # round(0.05445)
    assert svc.compute(entity_id=e.id, on=D, currency="KWD", lines=lines)["totals"]["base"] == "0.990"


def test_fixed_withholding_and_scope(cm):
    svc.create_tax(actor=cm.boss, entity_id=cm.entity.id, code="eco", name="Écotaxe", kind="fixed", value="50",
                   valid_from=dt.date(2026, 1, 1))
    svc.create_tax(actor=cm.boss, entity_id=cm.entity.id, code="ret", name="Précompte", value="5",
                   withholding=True, scope="purchase", valid_from=dt.date(2026, 1, 1))
    r = svc.compute(entity_id=cm.entity.id, on=D, currency="XAF", direction="purchase",
                    lines=[svc.Line(key="1", amount=Decimal(1000), quantity=Decimal(3), taxes=["eco", "ret"])])
    assert [t["amount"] for t in r["lines"][0]["taxes"]] == ["150", "-50"]
    with pytest.raises(ValidationError):
        svc.compute(entity_id=cm.entity.id, on=D, currency="XAF",
                    lines=[svc.Line(key="1", amount=Decimal(1000), taxes=["ret"])])            # purchase only


def test_rg07_archived_tax_refused(cm):
    svc.archive_tax(actor=cm.boss, tax=Tax.objects.get(entity=cm.entity, code="cac"))
    with pytest.raises(ValidationError):
        _one(cm.entity.id, 1000)
    with pytest.raises(ValidationError):
        _one(cm.entity.id, 1000, group="nope")


def test_rights_and_isolation(cm):
    with pytest.raises(PermissionDenied):
        svc.create_tax(actor=cm.clerk, entity_id=cm.entity.id, code="x", name="X")
    with pytest.raises(PermissionDenied):
        svc.create_tax(actor=cm.outsider, entity_id=cm.entity.id, code="x", name="X")
    tva = Tax.objects.get(entity=cm.entity, code="tva")
    with pytest.raises(ValidationError):
        svc.update_tax(actor=cm.boss, tax=tva, kind="fixed")
    assert svc.update_tax(actor=cm.boss, tax=tva, account_sale="4432").account_sale == "4432"


def test_groups_and_mappings(cm):
    g = svc.save_group(actor=cm.boss, entity_id=cm.entity.id, code="tva_seule", name="TVA seule", tax_codes=["tva"])
    assert _one(cm.entity.id, 1000, group="tva_seule")["totals"]["tax"] == "175"
    with pytest.raises(ValidationError):
        svc.save_group(actor=cm.boss, entity_id=cm.entity.id, code="z", name="Z", tax_codes=["absent"])
    svc.save_group(actor=cm.boss, entity_id=cm.entity.id, code=g.code, name="TVA + CAC", tax_codes=["tva", "cac"],
                   group=g)
    assert _one(cm.entity.id, 1000, group="tva_seule")["totals"]["tax"] == "193"
    svc.set_mapping(actor=cm.boss, entity_id=cm.entity.id, regime_code="exempt", source_code="tva",
                    target_code="")
    assert _one(cm.entity.id, 1000, regime="exempt")["totals"]["tax"] == "0"


def test_api(cm):
    c = api_as(cm.clerk)
    r = c.post(f"/api/v1/tax/compute?entity={cm.entity.id}",
               {"date": "2026-06-01", "lines": [{"amount": "100000", "group": "tva_19_25"}]}, format="json")
    assert r.status_code == 200 and r.json()["totals"]["total"] == "119250"
    assert c.post(f"/api/v1/tax/compute?entity={cm.entity.id}", {"lines": []}, format="json").status_code == 422
    listing = c.get(f"/api/v1/tax/taxes?entity={cm.entity.id}").json()
    assert {t["code"] for t in listing["data"]} >= {"tva", "cac"} and listing["can"] == [P.VIEW]
    assert c.post(f"/api/v1/tax/taxes?entity={cm.entity.id}", {"code": "x", "name": "X"},
                  format="json").status_code == 403
    boss = api_as(cm.boss)
    r = boss.post(f"/api/v1/tax/taxes?entity={cm.entity.id}", {"code": "tsr", "name": "Taxe spéciale",
                                                                "value": "15"}, format="json")
    assert r.status_code == 201 and r.json()["rate"] == "15.000000"
    tid = r.json()["id"]
    assert boss.post(f"/api/v1/tax/taxes/{tid}/rates", {"value": "16", "valid_from": "2030-01-01"},
                     format="json").status_code == 201
    assert boss.post(f"/api/v1/tax/taxes/{tid}/archive").json()["is_active"] is False
    assert boss.get(f"/api/v1/tax/regimes?entity={cm.entity.id}").status_code == 200
    assert boss.post(f"/api/v1/tax/install?entity={cm.entity.id}").json()["taxes"] == 0
