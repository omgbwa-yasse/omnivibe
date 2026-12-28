import pytest
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from addons.dashboards_studio import services as s
from addons.dashboards_studio.models import CustomIndicator, Placement
from modules.dashboards import permissions as DP
from modules.dashboards.services import boards
from modules.dashboards.services.render import render_widget
from omni import indicators
from omni.sector import RuleError
from omni.testing import PositionFactory, UnitFactory, contact, holder

pytestmark = pytest.mark.django_db


def _world():
    unit = UnitFactory()
    e = unit.entity
    e.enabled_modules = ["contacts", "dashboards", "dashboards_studio"]
    e.save()
    boss = holder(PositionFactory(unit=unit), *DP.ALL, "contacts.view")
    blind = holder(PositionFactory(unit=unit), DP.USE)
    return e, boss, blind


def test_indicator_published_computed_and_restricted():
    e, boss, blind = _world()
    contact(e, "Alpha")
    contact(e, "Beta")
    contact(e, "Jean", kind="person")
    ci = CustomIndicator.objects.create(entity=e, name="Organisations", source="omni_contacts.Contact",
                                        filters={"kind": "company"}, date_field="created_at")
    ind = indicators.get(ci.code)
    assert ind.permission == "contacts.view" and not ind.stock
    d = boards.create_dashboard(actor=boss, entity_id=e.pk, name="Studio")
    w = boards.add_widget(actor=boss, dashboard=d, indicator=ci.code, shape="bar")
    out = render_widget(w, boss)
    assert out["status"] == "ok" and out["value"] == 2 and out["series"]
    assert render_widget(w, blind)["status"] == "restricted"
    ci.delete()
    with pytest.raises(indicators.UnknownIndicator):
        indicators.get(ci.code)


def test_secret_and_non_numeric_fields_refused():
    e, *_ = _world()
    with pytest.raises(RuleError):
        CustomIndicator.objects.create(entity=e, name="x", source="omni_contacts.Contact", aggregate="sum", field="name")
    with pytest.raises(RuleError):
        CustomIndicator.objects.create(entity=e, name="x", source="omni_contacts.Contact", filters={"notes": "a"})
    with pytest.raises(RuleError):
        CustomIndicator.objects.create(entity=e, name="x", source="auth.User")


def test_grid_layout_saved_and_order_follows():
    e, boss, _ = _world()
    d = boards.create_dashboard(actor=boss, entity_id=e.pk, name="Grille")
    ci = CustomIndicator.objects.create(entity=e, name="Contacts", source="omni_contacts.Contact")
    a = boards.add_widget(actor=boss, dashboard=d, indicator=ci.code)
    b = boards.add_widget(actor=boss, dashboard=d, indicator=ci.code)
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.create(user=boss).key}")
    url = f"/api/v1/dashboards_studio/boards/{d.pk}/layout"
    r = c.post(url, {"layout": [{"widget": str(a.pk), "x": 6, "y": 2, "w": 6, "h": 3},
                                {"widget": str(b.pk), "x": 0, "y": 0, "w": 12, "h": 2}]}, format="json")
    assert r.status_code == 200
    a.refresh_from_db()
    b.refresh_from_db()
    assert b.order < a.order and a.width == 2 and Placement.objects.get(widget=a).h == 3
    bad = c.post(url, {"layout": [{"widget": str(a.pk), "x": 8, "y": 0, "w": 6, "h": 2}]}, format="json")
    assert bad.status_code == 422
    with pytest.raises(RuleError):
        s.save_layout(actor=boss, dashboard=d, items=[{"widget": str(a.pk), "x": 0, "y": 0, "w": 13, "h": 1}])
