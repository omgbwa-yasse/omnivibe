"""Side menu (docs/menu-lateral.md): every module declares at most 5 pinned entries and one « New … » button."""
import pytest

from omni.vertical import REGISTRY, side_menu


def test_declarations_stay_within_limits():
    from django.urls import get_resolver
    get_resolver().url_patterns  # loads every module's resources
    for module, resources in REGISTRY.items():
        pins = [r.pin for r in resources if r.pin]
        assert len(pins) + sum(1 for r in resources if r.create) <= 5, module
        assert len(pins) == len(set(pins)), module
        assert sum(1 for r in resources if r.create) <= 1, module


def test_crm_declares_its_side_menu():
    from django.urls import get_resolver
    get_resolver().url_patterns
    by = {r.endpoint.split("/", 1)[1]: r for r in REGISTRY["crm"]}
    assert (by["leads"].pin, by["opportunities"].pin, by["activities"].pin) == (1, 2, 3)
    assert by["leads"].create


def test_side_menu_refuses_too_many_or_unknown():
    with pytest.raises(ValueError):
        side_menu("crm", "a", "b", "c", "d", "e", "f")
    with pytest.raises(ValueError):
        side_menu("crm", "nope")


@pytest.mark.django_db
def test_crm_counter_query_is_accepted_by_the_list():
    from omni.vertical_testing import client, world
    w = world("crm")
    by = {r.endpoint.split("/", 1)[1]: r for r in REGISTRY["crm"]}
    r = client(w.manager).get(f"/api/v1/crm/leads?{by['leads'].count}", {"entity": w.a.id, "limit": 1})
    assert r.status_code == 200, r.content
    assert "total" in r.json()


def test_counter_only_on_pinned_entries():
    with pytest.raises(ValueError):
        side_menu("crm", "leads", counts={"activities": "status=planned"})


def test_every_business_module_declares_its_pinned_lists():
    from django.urls import get_resolver
    from omni.vertical import VReference
    get_resolver().url_patterns
    for module, resources in REGISTRY.items():
        assert any(r.pin for r in resources), f"{module}: call side_menu() at the end of urls.py"
        assert not any(r.pin and issubclass(r.model, VReference) for r in resources), f"{module}: reference list pinned"
