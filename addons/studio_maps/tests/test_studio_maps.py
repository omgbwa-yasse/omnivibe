import pytest

from addons.studio_maps import services as s
from addons.studio_maps.models import MapView
from modules.studio import services as svc
from omni.core.models import Grant
from omni.sector import RuleError
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

pytestmark = pytest.mark.django_db


def _world():
    entity = EntityFactory(enabled_modules=["studio", "studio_maps"])
    designer = holder(PositionFactory(unit=UnitFactory(entity=entity)), svc.DESIGN)
    module = svc.create_module(actor=designer, entity_id=entity.pk, code="forages", name="Forages")
    obj = svc.save_object(actor=designer, module=module, code="forage", name="Forage", title_field="nom")
    svc.save_field(actor=designer, obj=obj, code="nom", label="Nom", type="text", required=True)
    svc.save_field(actor=designer, obj=obj, code="lat", label="Latitude", type="decimal")
    svc.save_field(actor=designer, obj=obj, code="lng", label="Longitude", type="decimal")
    svc.save_field(actor=designer, obj=obj, code="etat", label="État", type="choice", choices=["Actif", "En panne"])
    svc.save_field(actor=designer, obj=obj, code="gardien", label="Gardien", type="phone", is_personal=True)
    return entity, designer, obj


def test_points_colours_and_rights():
    entity, designer, obj = _world()
    for nom, lat, lng, etat in (("Bonabéri", "4.07", "9.67", "actif"), ("Deido", "4.06", "9.71", "en_panne"),
                                ("Sans GPS", "", "", "actif"), ("Faux", "95", "9", "actif")):
        svc.create_record(actor=designer, obj=obj, entity_id=entity.pk,
                          data={"nom": nom, "lat": lat, "lng": lng, "etat": etat, "gardien": "699"})
    view = MapView.objects.create(entity=entity, object=obj, name="Forages", lat_field="lat", lng_field="lng",
                                  color_field="etat", label_fields=["etat", "gardien"])
    reader = holder(PositionFactory(unit=UnitFactory(entity=entity)))
    Grant.objects.create(user=reader, entity=entity, permission=obj.perm("view"))
    out = s.points(view, reader)
    assert sorted(p["title"] for p in out["points"]) == ["Bonabéri", "Deido"] and out["missing"] == 2
    assert len({p["color"] for p in out["points"]}) == 2 and len(out["legend"]) == 2
    assert all("Gardien" not in [i["label"] for i in p["info"]] for p in out["points"])
    assert s.points(view, holder(PositionFactory(unit=UnitFactory(entity=entity))))["points"] == []


def test_position_fields_checked():
    entity, _d, obj = _world()
    with pytest.raises(RuleError):
        MapView.objects.create(entity=entity, object=obj, name="x", lat_field="etat", lng_field="lng")
