"""Étape 9: the generic screens /apps/property_rental read the schema, lists, children and actions."""

import pytest

from modules.property_rental.models import Property, PropertyType
from omni.vertical_testing import world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    return world("property_rental")


def test_schema_list_search_children_and_action(w):
    s = w.api.get("/api/v1/property_rental/_schema").json()
    assert s["number"] == 48 and s["rights"] == {"view": True, "manage": True, "operate": True}
    assert w.api_nobody.get("/api/v1/property_rental/_schema").status_code == 403
    prop = Property.objects.create(
        entity=w.a, code="B1", name="Villa Bastos", type=PropertyType.objects.filter(entity=w.a).first()
    )
    rows = w.api.get(f"/api/v1/property_rental/properties?entity={w.a.pk}&ordering=-id&name__icontains=bastos").json()
    assert rows["total"] == 1 and rows["data"][0]["_label"] == "Villa Bastos"
    res = next(r for r in s["resources"] if r["slug"] == "properties")
    for c in res["children"]:  # what the record page requests
        r = w.api.get(f"/api/v1/{c['endpoint']}?entity={w.a.pk}&{c['fk']}={prop.pk}&limit=100&ordering=id")
        assert r.status_code == 200, (c, r.content)
    r = w.api.post(f"/api/v1/property_rental/properties/{prop.pk}/archive", {}, format="json")
    assert r.status_code == 200


def test_dashboard_indicators_states_and_rights(w):
    """R: occupancy = let / (available + let); archived rows are ignored; the state breakdown follows the data."""
    t = PropertyType.objects.filter(entity=w.a).first()
    for i, status in enumerate(["let", "let", "available", "unavailable"]):
        Property.objects.create(entity=w.a, code=f"P{i}", name=f"Bien {i}", type=t, status=status)
    gone = Property.objects.create(entity=w.a, code="P9", name="Archivé", type=t, status="available")
    w.api.post(f"/api/v1/property_rental/properties/{gone.pk}/archive", {}, format="json")
    d = w.api.get(f"/api/v1/property_rental/_dashboard?entity={w.a.pk}").json()
    kpi = {k["key"]: k for k in d["kpis"]}
    assert kpi["occupancy"]["value"] == "66.7" and kpi["occupancy"]["kind"] == "percent"
    assert kpi["unpaid"]["kind"] == "money"
    props = next(s for s in d["states"] if s["slug"] == "properties")
    assert {c["value"]: c["count"] for c in props["counts"]} == {"available": 1, "let": 2, "unavailable": 1}
    assert w.api_nobody.get(f"/api/v1/property_rental/_dashboard?entity={w.a.pk}").status_code == 403
    assert w.api_b.get(f"/api/v1/property_rental/_dashboard?entity={w.a.pk}").status_code == 403  # isolation
    assert w.api.get("/api/v1/property_rental/_dashboard").status_code == 400


def test_screens_labels_are_french(w):
    """Étape 9: field and state labels of the schema are shown in French."""
    s = w.api.get("/api/v1/property_rental/_schema").json()
    props = next(r for r in s["resources"] if r["slug"] == "properties")
    status = next(f for f in props["fields"] if f["name"] == "status")
    assert {c["value"]: c["label"] for c in status["choices"]}["let"] == "Loué"
    assert next(f for f in props["fields"] if f["name"] == "furnished")["label"] == "Meublé"
