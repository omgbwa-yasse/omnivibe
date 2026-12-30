"""Marketplace (omni/marketplace.py): catalogue, record count, install / switch off without losing records."""
import pytest
from django.conf import settings
from rest_framework.test import APIClient

from modules.sales import services as sales
from omni.core.activation import is_enabled
from omni.sector_testing import shop_world
from omni.testing import PositionFactory, UnitFactory, holder

pytestmark = pytest.mark.django_db


def _client(user):
    from rest_framework.authtoken.models import Token
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")
    return c


def _leaf():
    """An optional module that no other loaded module needs."""
    from omni.core.activation import optional_modules
    graph = settings.OMNI_GRAPH
    opts = optional_modules()
    return next(m for m in opts if not any(m != o and m in graph.closure(o) for o in opts))


def test_catalogue_lists_every_app_sorted():
    w = shop_world()
    reader = holder(PositionFactory(unit=UnitFactory(entity=w.entity), title="Lecteur"))
    data = _client(reader).get("/api/v1/marketplace", {"entity": w.entity.pk}).json()
    labels = [r["label"].lower() for r in data["data"]]
    assert labels == sorted(labels) and data["can_manage"] is False
    assert all(r["installed"] for r in data["data"])          # an entity that never chose has everything on


def test_switch_off_keeps_records_and_install_brings_them_back(admin_user):
    w = shop_world()
    sales.create_invoice(entity=w.entity, lines=[{"label": "A", "unit_price": 1000}])
    c = _client(admin_user)
    detail = c.get("/api/v1/marketplace/sales", {"entity": w.entity.pk}).json()
    assert detail["records"] >= 1 and detail["required_by"]   # other apps need sales: it cannot go
    r = c.post("/api/v1/marketplace/sales/uninstall", {"entity": w.entity.pk}, format="json")
    assert r.status_code == 422 and is_enabled("sales", w.entity.pk)

    leaf = _leaf()
    r = c.post(f"/api/v1/marketplace/{leaf}/uninstall", {"entity": w.entity.pk}, format="json")
    assert r.status_code == 200 and r.json()["installed"] is False and not is_enabled(leaf, w.entity.pk)
    r = c.post(f"/api/v1/marketplace/{leaf}/install", {"entity": w.entity.pk}, format="json")
    assert r.status_code == 200 and r.json()["installed"] is True and is_enabled(leaf, w.entity.pk)


def test_only_administrators_change_apps():
    w = shop_world()
    user = holder(PositionFactory(unit=UnitFactory(entity=w.entity), title="Agent"))
    r = _client(user).post(f"/api/v1/marketplace/{_leaf()}/uninstall", {"entity": w.entity.pk}, format="json")
    assert r.status_code == 403


def test_detail_presents_every_app(admin_user):
    """The sheet: a presentation for each app, its features, guide and history (omni/app_sheet.py)."""
    from omni.app_sheet import changelog, description, sheet
    from omni.core.activation import optional_modules
    assert not [m for m in optional_modules() if not description(m)]

    w = shop_world()
    data = _client(admin_user).get("/api/v1/marketplace/sales", {"entity": w.entity.pk}).json()
    assert data["description"] and data["features"] and isinstance(data["changelog"], list)

    crm = sheet("crm") if "crm" in settings.OMNI_GRAPH.manifests else None
    if crm:
        assert crm["features"] and crm["guide"] and crm["settings"]
        assert not any("Téléphonie" in f for f in crm["features"])      # « Ne fera pas » is not announced
        assert changelog("crm")[0]["version"] and changelog("crm")[0]["changes"]


def test_plain_text_and_blocks():
    from omni.app_sheet import _blocks
    blocks = _blocks("Un **texte**\nsur [deux](x.md) lignes.\n\n- `a`\n- b\n  suite\n\n| t | u |\n")
    assert blocks == [{"kind": "p", "text": "Un texte sur deux lignes."}, {"kind": "list", "items": ["a", "b suite"]}]
    assert _blocks("1. *un*\n2. deux\n") == [{"kind": "steps", "items": ["un", "deux"]}]


def test_every_app_has_a_history():
    from omni.app_sheet import changelog
    from omni.core.activation import optional_modules
    missing = [n for n in optional_modules() if not changelog(n)]
    assert not missing, f"Add a CHANGELOG.md to: {missing}"
