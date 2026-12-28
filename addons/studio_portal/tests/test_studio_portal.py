import pytest

from addons.studio_portal import services as s
from addons.studio_portal.models import Exposure
from modules.studio import services as svc
from modules.studio.models import StudioRecord
from omni.sector import RuleError
from omni.testing import EntityFactory, PositionFactory, UnitFactory, contact, holder

pytestmark = pytest.mark.django_db


def _world():
    entity = EntityFactory(enabled_modules=["studio", "portal", "studio_portal", "contacts"])
    designer = holder(PositionFactory(unit=UnitFactory(entity=entity)), svc.DESIGN)
    module = svc.create_module(actor=designer, entity_id=entity.pk, code="sav", name="SAV")
    obj = svc.save_object(actor=designer, module=module, code="demande", name="Demande", title_field="objet",
                          number_prefix="SAV-")
    svc.save_field(actor=designer, obj=obj, code="objet", label="Objet", type="text", required=True)
    svc.save_field(actor=designer, obj=obj, code="details", label="Détails", type="long_text")
    svc.save_field(actor=designer, obj=obj, code="client", label="Client", type="relation",
                   target="omni_contacts.contact")
    svc.save_field(actor=designer, obj=obj, code="note_interne", label="Note", type="text", is_personal=True)
    return entity, designer, obj


def test_contact_sees_own_records_and_files_requests():
    entity, designer, obj = _world()
    alpha, beta = contact(entity, "Alpha"), contact(entity, "Beta")
    Exposure.objects.create(entity=entity, object=obj, title="Mes demandes", contact_field="client",
                            allow_create=True, subject_field="objet", details_field="details")
    svc.create_record(actor=designer, obj=obj, entity_id=entity.pk,
                      data={"objet": "Panne", "client": str(beta.pk), "note_interne": "secret"})
    msg = s._submit(alpha, {"kind": str(Exposure.objects.get().pk), "subject": "Installation", "details": "Lundi"})
    assert "SAV-" in msg
    r = StudioRecord.objects.get(data__objet="Installation")
    assert r.data["client"] == str(alpha.pk) and r.data["details"] == "Lundi"
    rows = s.section(alpha)[0]["rows"]
    assert [x["title"] for x in rows] == ["Installation"] and "secret" not in str(s.section(beta))


def test_contact_field_must_point_to_contacts():
    entity, _designer, obj = _world()
    with pytest.raises(RuleError):
        Exposure.objects.create(entity=entity, object=obj, title="x", contact_field="objet")
