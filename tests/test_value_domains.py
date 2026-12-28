"""Central registry of the value domains: discovery, generic API, rights, deletion of a value in use."""
import pytest
from rest_framework.test import APIClient

from omni import value_domains
from omni.sector_testing import shop_world
from omni.testing import PositionFactory, UnitFactory, holder

pytestmark = pytest.mark.django_db


def _client(user):
    from rest_framework.authtoken.models import Token
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")
    return c


def test_discovery_finds_lists_of_every_base():
    found = value_domains.lists()
    assert len(found) > 100
    bases = {b.__name__ for m in found.values() for b in m.__mro__}
    assert {"OmniReferenceModel", "VReference", "ReferenceModel"} <= bases


def test_generic_api_and_rights():
    w = shop_world()
    unit = UnitFactory(entity=w.entity)
    admin = holder(PositionFactory(unit=unit, title="DSI"), "organizations.manage_structure", "sales.view")
    clerk = holder(PositionFactory(unit=unit, title="Agent"), "sales.view")
    c, e = _client(admin), w.entity.pk

    index = c.get(f"/api/v1/value-domains?entity={e}").json()
    assert index["can_edit"] is True
    keys = {ls["key"] for g in index["data"] for ls in g["lists"]}
    key = next(k for k, m in value_domains.lists().items() if m.__name__ == "UnitOfMeasure")
    assert key in keys

    url = f"/api/v1/value-domains/{key}/values"
    denied = _client(clerk).post(url, {"entity_id": e, "code": "zz-test", "label": "Kilo"}, format="json")
    assert denied.status_code == 403
    r = c.post(url, {"entity_id": e, "code": "zz-test", "label": "Kilogramme"}, format="json")
    assert r.status_code == 201, r.json()
    assert c.post(url, {"entity_id": e, "code": "zz-test", "label": "x"}, format="json").status_code == 400
    vid = r.json()["id"]
    assert c.patch(f"{url}/{vid}?entity={e}", {"is_active": False}, format="json").json()["is_active"] is False
    assert any(v["code"] == "zz-test" for v in c.get(f"{url}?entity={e}").json()["data"])

    # the unit "u" is used by a product: deletion refused, deactivation is the way
    w.product()
    used = next(v for v in c.get(f"{url}?entity={e}").json()["data"] if v["code"] == "u")
    assert c.delete(f"{url}/{used['id']}?entity={e}").status_code == 400
    assert c.delete(f"{url}/{vid}?entity={e}").status_code == 204

    # another entity does not see these values
    assert c.get(f"/api/v1/value-domains/{key}/values?entity={w.other.pk}").status_code == 404


def test_archives_metadata_domains_are_listed():
    from omni.core.models import ValueDomain
    w = shop_world()
    admin = holder(PositionFactory(unit=UnitFactory(entity=w.entity), title="DSI"), "organizations.manage_structure")
    d = ValueDomain.objects.create(entity=w.entity, code="langue", name="Langue")
    c = _client(admin)
    index = c.get(f"/api/v1/value-domains?entity={w.entity.pk}").json()
    archives = next(g for g in index["data"] if g["module"] == "archives")
    key = f"{value_domains.DOMAIN_PREFIX}{d.pk}"
    assert key in {ls["key"] for ls in archives["lists"]}
    r = c.post(f"/api/v1/value-domains/{key}/values", {"entity_id": w.entity.pk, "code": "fr", "label": "Français"},
               format="json")
    assert r.status_code == 201, r.json()
    assert d.values.get().label == "Français"


def test_free_domain_for_any_module():
    w = shop_world()
    admin = holder(PositionFactory(unit=UnitFactory(entity=w.entity), title="DSI"), "organizations.manage_structure")
    c = _client(admin)
    assert c.post("/api/v1/value-domains", {"entity_id": w.entity.pk, "module": "nope", "name": "X"},
                  format="json").status_code == 400
    r = c.post("/api/v1/value-domains", {"entity_id": w.entity.pk, "module": "fleet", "name": "Couleur"}, format="json")
    assert r.status_code == 201, r.json()
    index = c.get(f"/api/v1/value-domains?entity={w.entity.pk}").json()
    fleet = next(g for g in index["data"] if g["module"] == "fleet")
    assert r.json()["key"] in {ls["key"] for ls in fleet["lists"]}
