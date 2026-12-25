"""Module 122 — generic search of vertical and sector apps: rights, one app only, uninstalled apps."""
import pytest

import omni.urls  # noqa: F401 — fills the vertical and sector registries
from modules.garage.models import Vehicle
from omni import search
from omni.core.models import Entity
from omni.sector_testing import shop_world
from omni.testing import contact
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


@pytest.fixture
def garage():
    w = world("garage")
    Vehicle.objects.create(entity=w.a, customer=contact(w.a, "Jean"), plate="ZX-999-QQ", make="Toyota")
    return w


def _plates(user, **kw):
    return [h["title"] for h in search.search(user=user, query="ZX-999", **kw).get("garage", [])]


def test_vertical_app_found_by_who_may_see_it(garage):
    assert _plates(garage.manager) == ["ZX-999-QQ"]
    assert _plates(garage.outsider) == []          # other entity
    assert _plates(garage.nobody) == []            # no right
    hit = search.search(user=garage.manager, query="ZX-999")["garage"][0]
    assert hit["link"] == f"/apps/garage/vehicles/{hit['id']}"


def test_only_one_app(garage):
    assert set(search.search(user=garage.manager, query="ZX-999", only="garage")) == {"garage"}
    assert search.search(user=garage.manager, query="ZX-999", only="tasks") == {}


def test_uninstalled_app_is_not_searched(garage):
    Entity.objects.filter(pk=garage.a.pk).update(enabled_modules=["contacts"])
    assert _plates(garage.manager) == []


def test_sector_app_and_secret_fields(garage):
    w = shop_world()
    w.contact("Quincaillerie Zéphyrin")
    assert "garage" in search.modules() and "sales" in search.modules()
    from omni.search_generic import _text_fields
    assert not [f for f in _text_fields(Vehicle) if "password" in f or "token" in f]
