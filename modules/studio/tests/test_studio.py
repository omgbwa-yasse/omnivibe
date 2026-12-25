"""Module 81 — expressions (no code execution), design, records, rules, extensions, rights, signed packages,
moderation, installation and upgrade, search, API."""
from __future__ import annotations

import copy
import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from rest_framework.test import APIClient

from modules.contacts.models import Contact
from modules.studio import services as svc
from modules.studio.expressions import ExpressionError, evaluate, names
from modules.studio.models import StudioModule, StudioPackage, StudioRecord
from omni import search
from omni.core.models import AuditLog
from omni.core.permissions import PermissionDenied
from omni.testing import EntityFactory, PositionFactory, UnitFactory, UserFactory, holder


@pytest.fixture(autouse=True)
def english():
    """Messages are asserted in English (French catalogues are compiled)."""
    from django.utils import translation
    with translation.override("en"):
        yield


# ---- expressions -----------------------------------------------------------------------------------

def test_expressions_compute():
    env = {"qty": 3, "price": Decimal("2.5"), "name": "awa", "born": dt.date(2000, 1, 1)}
    assert evaluate("qty * price", env) == Decimal("7.5")
    assert evaluate("upper(name) if qty > 2 else 'x'", env) == "AWA"
    assert evaluate("days_between(born, '2000-01-31')", env) == 30
    assert evaluate("coalesce(none, 'défaut')", env) == "défaut"
    assert names("qty * price + round(qty)") == {"qty", "price"}


@pytest.mark.parametrize("src", ["__import__('os')", "name.__class__", "open('x')", "[x for x in qty]",
                                 "qty[0]", "(lambda: 1)()", "_secret", "a" * 600, "1 +"])
def test_expressions_refuse_code(src):
    with pytest.raises(ExpressionError):
        evaluate(src, {"qty": 1, "name": "a", "_secret": 1})


def test_expression_errors():
    with pytest.raises(ExpressionError):
        evaluate("qty / 0", {"qty": 1})
    with pytest.raises(ExpressionError):
        evaluate("missing + 1", {})


# ---- design and records ----------------------------------------------------------------------------

@pytest.fixture
def org(db):
    entity = EntityFactory(name="Mairie")
    unit = UnitFactory(entity=entity)
    designer = holder(PositionFactory(unit=unit), svc.DESIGN, svc.PUBLISH, svc.INSTALL)
    clerk = holder(PositionFactory(unit=unit))
    moderator = UserFactory(is_superuser=True)
    module = svc.create_module(actor=designer, entity_id=entity.pk, code="cimetiere", name="Cimetière")
    obj = svc.save_object(actor=designer, module=module, code="defunt", name="Défunt", title_field="nom",
                          number_prefix="DEF-")
    svc.save_field(actor=designer, obj=obj, code="nom", label="Nom", type="text", required=True, searchable=True)
    svc.save_field(actor=designer, obj=obj, code="deces", label="Date du décès", type="date")
    svc.save_field(actor=designer, obj=obj, code="concession", label="Concession", type="choice",
                   choices=["Temporaire", "Perpétuelle"])
    svc.save_field(actor=designer, obj=obj, code="annees", label="Durée", type="integer")
    svc.save_field(actor=designer, obj=obj, code="prix_annuel", label="Prix annuel", type="money")
    svc.save_field(actor=designer, obj=obj, code="total", label="Total", type="formula",
                   formula="annees * prix_annuel")
    svc.save_field(actor=designer, obj=obj, code="telephone", label="Téléphone famille", type="phone",
                   is_personal=True)
    return type("Org", (), dict(entity=entity, designer=designer, clerk=clerk, moderator=moderator, module=module,
                                obj=obj))


def test_a01_module_code_and_rights(org):
    assert org.module.code == "x_cimetiere"
    with pytest.raises(ValidationError):
        svc.create_module(actor=org.designer, entity_id=org.entity.pk, code="cimetiere", name="bis")
    with pytest.raises(PermissionDenied):
        svc.create_module(actor=org.clerk, entity_id=org.entity.pk, code="autre", name="x")
    with pytest.raises(ValidationError):
        svc.create_module(actor=org.designer, entity_id=org.entity.pk, code="!!", name="x")


def test_a05_record_validation_formula_numbering_and_masking(org):
    r = svc.create_record(actor=org.designer, obj=org.obj, entity_id=org.entity.pk, data={
        "nom": "Ngo Bassa", "deces": "2026-11-02", "concession": "temporaire", "annees": "10",
        "prix_annuel": "15 000", "telephone": "+237 699 11 22 33"})
    assert r.number == "DEF-00001" and r.data["total"] == "150000" and r.data["annees"] == 10
    with pytest.raises(ValidationError) as e:
        svc.create_record(actor=org.designer, obj=org.obj, entity_id=org.entity.pk,
                          data={"deces": "pas une date", "concession": "inconnue"})
    assert {"nom", "deces", "concession"} <= set(e.value.message_dict)
    with pytest.raises(PermissionDenied):
        svc.create_record(actor=org.clerk, obj=org.obj, entity_id=org.entity.pk, data={"nom": "x"})
    from omni.core.models import Grant
    Grant.objects.create(user=org.clerk, entity=org.entity, permission=org.obj.perm("view"))
    shown = svc.serialize_record(org.clerk, svc.visible_records(org.clerk, org.obj).get())
    assert "telephone" not in shown["data"] and shown["title"] == "Ngo Bassa"
    assert "telephone" in svc.serialize_record(org.designer, r)["data"]
    svc.update_record(actor=org.designer, record=r, data={"annees": 20})
    r.refresh_from_db()
    assert r.data["total"] == "300000"
    log = AuditLog.objects.filter(action="studio.record_updated").latest("at")
    assert "telephone" not in log.data["values"] and log.data["values"]["annees"] == [10, 20]


def test_a03_field_rules(org):
    svc.create_record(actor=org.designer, obj=org.obj, entity_id=org.entity.pk, data={"nom": "x"})
    field = org.obj.fields.get(code="annees")
    with pytest.raises(ValidationError):
        svc.save_field(actor=org.designer, obj=org.obj, code="annees", label="Durée", type="date", field=field)
    svc.save_field(actor=org.designer, obj=org.obj, code="annees", label="Durée", type="decimal", field=field)
    with pytest.raises(ValidationError):
        svc.save_field(actor=org.designer, obj=org.obj, code="f2", label="F", type="formula", formula="inconnu * 2")
    with pytest.raises(ValidationError):
        svc.save_field(actor=org.designer, obj=org.obj, code="c2", label="C", type="choice", choices=[])
    svc.archive_field(actor=org.designer, field=field)
    assert StudioRecord.objects.get().data.get("nom") == "x"


def test_a04_rules_set_reject_create_and_notify(org):
    svc.save_object(actor=org.designer, module=org.module, code="echeance", name="Échéance")
    target = org.module.object_defs.get(code="echeance")
    svc.save_field(actor=org.designer, obj=target, code="libelle", label="Libellé", type="text")
    svc.save_rule(actor=org.designer, obj=org.obj, name="Durée par défaut", trigger="create",
                  condition="annees == none", actions=[{"type": "set_field", "field": "annees", "expression": "15"}])
    svc.save_rule(actor=org.designer, obj=org.obj, name="Pas de décès futur", trigger="save",
                  condition="deces != none and deces > today()",
                  actions=[{"type": "reject", "message": "La date de décès ne peut pas être future."}])
    svc.save_rule(actor=org.designer, obj=org.obj, name="Échéance", trigger="create", condition="",
                  actions=[{"type": "create_record", "object": "echeance",
                            "values": {"libelle": "concat('Fin ', nom)"}},
                           {"type": "notify", "message": "Nouveau défunt enregistré"}])
    with pytest.raises(ValidationError, match="future"):
        svc.create_record(actor=org.designer, obj=org.obj, entity_id=org.entity.pk,
                          data={"nom": "x", "deces": (dt.date.today() + dt.timedelta(days=5)).isoformat()})
    from django.test import TestCase
    with TestCase.captureOnCommitCallbacks(execute=True):
        r = svc.create_record(actor=org.designer, obj=org.obj, entity_id=org.entity.pk, data={"nom": "Etoundi"})
    assert r.data["annees"] == 15
    assert StudioRecord.objects.get(object=target).data["libelle"] == "Fin Etoundi"
    from modules.notifications.models import Notification
    assert Notification.objects.filter(recipient=org.designer, title="Nouveau défunt enregistré").exists()
    with pytest.raises(ValidationError):                    # RG05: no object outside the module
        svc.save_rule(actor=org.designer, obj=org.obj, name="x", trigger="save", condition="",
                      actions=[{"type": "create_record", "object": "contact", "values": {}}])
    with pytest.raises(ValidationError):
        svc.save_rule(actor=org.designer, obj=org.obj, name="x", trigger="save", condition="__import__('os')",
                      actions=[{"type": "notify", "message": "m"}])


def test_rg01_extension_reads_native_objects_never_writes(org):
    contact = Contact.objects.create(entity=org.entity, kind="person", name="Awa")
    ext = svc.save_object(actor=org.designer, module=org.module, code="fiche", name="Fiche complémentaire",
                          extends="omni_contacts.contact")
    svc.save_field(actor=org.designer, obj=ext, code="paroisse", label="Paroisse", type="text")
    svc.save_field(actor=org.designer, obj=org.obj, code="contact", label="Famille", type="relation",
                   target="omni_contacts.contact")
    with pytest.raises(ValidationError):
        svc.create_record(actor=org.designer, obj=ext, entity_id=org.entity.pk, data={"paroisse": "x"})
    svc.create_record(actor=org.designer, obj=ext, entity_id=org.entity.pk, data={"paroisse": "Akwa"},
                      parent_id=str(contact.pk))
    svc.create_record(actor=org.designer, obj=org.obj, entity_id=org.entity.pk,
                      data={"nom": "y", "contact": contact.pk})
    other = Contact.objects.create(entity=EntityFactory(), kind="person", name="Ailleurs")
    with pytest.raises(ValidationError):
        svc.create_record(actor=org.designer, obj=org.obj, entity_id=org.entity.pk,
                          data={"nom": "z", "contact": other.pk})
    contact.refresh_from_db()
    assert contact.name == "Awa"                                           # untouched
    with pytest.raises(ValidationError):
        svc.save_object(actor=org.designer, module=org.module, code="bad", name="x", extends="omni_studio.studiorecord")


def test_isolation_and_search(org):
    svc.create_record(actor=org.designer, obj=org.obj, entity_id=org.entity.pk, data={"nom": "Mbarga Jean"})
    assert search.search(user=org.designer, query="Mbarga")["studio"][0]["title"] == "Mbarga Jean"
    outsider = holder(PositionFactory(unit=UnitFactory(entity=EntityFactory())), svc.DESIGN)
    assert search.search(user=outsider, query="Mbarga") == {}
    with pytest.raises(PermissionDenied):
        svc.create_record(actor=outsider, obj=org.obj, entity_id=org.entity.pk, data={"nom": "x"})


# ---- packages --------------------------------------------------------------------------------------

def test_a06_to_a09_package_moderation_install_upgrade(org):
    pkg = svc.package(actor=org.designer, module=org.module, version="1.0.0", license="LGPL-3.0-or-later")
    with pytest.raises(ValidationError):
        svc.package(actor=org.designer, module=org.module, version="0.9.0", license="MIT")
    with pytest.raises(ValidationError):
        svc.package(actor=org.designer, module=org.module, version="2.0.0", license="WTFPL")
    with pytest.raises(PermissionDenied):
        svc.moderate(actor=org.designer, pkg=pkg, approve=True)
    svc.submit(actor=org.designer, pkg=pkg)
    with pytest.raises(ValidationError):
        svc.moderate(actor=org.moderator, pkg=pkg, approve=False)          # reason required
    svc.moderate(actor=org.moderator, pkg=pkg, approve=True)
    assert pkg.status == "published"

    other = EntityFactory(name="Commune B")
    installer = holder(PositionFactory(unit=UnitFactory(entity=other)), svc.INSTALL, svc.DESIGN)
    installed = svc.install(actor=installer, entity_id=other.pk, document=pkg.content)
    assert installed.origin == "package" and installed.object_defs.get(code="defunt").fields.count() == 7
    with pytest.raises(ValidationError):                                     # RG09
        svc.save_field(actor=installer, obj=installed.object_defs.get(code="defunt"), code="x", label="x", type="text")
    with pytest.raises(ValidationError):
        svc.install(actor=installer, entity_id=other.pk, document=pkg.content)   # same version

    svc.save_field(actor=org.designer, obj=org.obj, code="lieu", label="Allée", type="text")
    v2 = svc.package(actor=org.designer, module=org.module, version="1.1.0", license="LGPL-3.0-or-later")
    upgraded = svc.install(actor=installer, entity_id=other.pk, document=v2.content)
    assert upgraded.version == "1.1.0" and upgraded.object_defs.get(code="defunt").fields.filter(code="lieu").exists()
    copy_ = svc.duplicate(actor=installer, module=upgraded, code="cimetiere_local", name="Cimetière (local)")
    assert copy_.origin == "local" and copy_.object_defs.get(code="defunt").fields.count() == 8


def test_rg07_tampered_or_unsigned_packages_are_refused(org):
    pkg = svc.package(actor=org.designer, module=org.module, version="1.0.0", license="MIT")
    other = EntityFactory()
    installer = holder(PositionFactory(unit=UnitFactory(entity=other)), svc.INSTALL)
    tampered = copy.deepcopy(pkg.content)
    tampered["payload"]["module"]["objects"][0]["fields"][0]["formula"] = "__import__('os')"
    with pytest.raises(ValidationError, match="modifi|modified"):
        svc.install(actor=installer, entity_id=other.pk, document=tampered)
    resigned = copy.deepcopy(tampered)
    import hashlib
    import json
    resigned["checksum"] = hashlib.sha256(json.dumps(resigned["payload"], sort_keys=True, separators=(",", ":"),
                                                     ensure_ascii=False).encode()).hexdigest()
    with pytest.raises(ValidationError, match="invalide|Invalid"):
        svc.install(actor=installer, entity_id=other.pk, document=resigned)  # signature no longer matches
    with pytest.raises(ValidationError):
        svc.install(actor=installer, entity_id=other.pk, document={"payload": {}})
    with pytest.raises(ValidationError):
        svc.submit(actor=org.designer, pkg=svc.package(actor=org.designer, module=org.module, version="1.0.1",
                                                       license="LicenseRef-Proprietary"))
    assert not StudioModule.objects.filter(entity=other).exists()


def test_api(org):
    c = APIClient()
    c.force_authenticate(org.designer)
    e = org.entity.pk
    lst = c.get(f"/api/v1/studio/modules?entity={e}").json()
    assert lst["can_design"] and lst["modules"][0]["code"] == "x_cimetiere"
    r = c.post("/api/v1/studio/modules", {"entity": e, "code": "parcelles", "name": "Parcelles"}, format="json")
    assert r.status_code == 201
    c.post(f"/api/v1/studio/modules/x_parcelles/objects?entity={e}", {"code": "parcelle", "name": "Parcelle"},
           format="json")
    d = c.post(f"/api/v1/studio/modules/x_parcelles/objects/parcelle/fields?entity={e}",
               {"code": "surface", "label": "Surface", "type": "decimal", "required": True}, format="json").json()
    assert d["objects"][0]["fields"][0]["code"] == "surface"
    rec = c.post(f"/api/v1/studio/modules/x_parcelles/objects/parcelle/records?entity={e}",
                 {"data": {"surface": "120,5"}}, format="json")
    assert rec.status_code == 201 and rec.json()["data"]["surface"] == "120.5"
    bad = c.post(f"/api/v1/studio/modules/x_parcelles/objects/parcelle/records?entity={e}", {"data": {}},
                 format="json")
    assert bad.status_code == 422
    rid = rec.json()["id"]
    assert c.patch(f"/api/v1/studio/records/{rid}", {"data": {"surface": "130"}}, format="json").json()["data"][
        "surface"] == "130"
    assert len(c.get(f"/api/v1/studio/records/{rid}").json()["history"]) == 2
    pkg = c.post(f"/api/v1/studio/modules/x_parcelles/package?entity={e}", {"version": "1.0.0", "license": "MIT"},
                 format="json").json()
    assert c.post(f"/api/v1/studio/packages/{pkg['id']}/action", {"action": "submit"}, format="json").json()[
        "status"] == "submitted"
    mod = APIClient()
    mod.force_authenticate(org.moderator)
    assert len(mod.get("/api/v1/studio/marketplace").json()["review"]) == 1
    mod.post(f"/api/v1/studio/packages/{pkg['id']}/action", {"action": "approve"}, format="json")
    assert c.get("/api/v1/studio/marketplace").json()["published"][0]["code"] == "x_parcelles"
    assert c.get(f"/api/v1/studio/packages/{pkg['id']}").json()["signature"]
    other = EntityFactory()
    holder(PositionFactory(unit=UnitFactory(entity=other)), svc.INSTALL)
    inst = APIClient()
    inst.force_authenticate(UserFactory(is_superuser=True))
    assert inst.post("/api/v1/studio/install", {"entity": other.pk, "package": pkg["id"]},
                     format="json").status_code == 201
    assert c.delete(f"/api/v1/studio/records/{rid}").status_code == 204
    assert StudioPackage.objects.get().installs == 1


def test_rule_runtime_error_is_logged_archive_and_ai_tools(org):
    from modules.studio.models import RuleRun
    from omni import ai_tools
    svc.save_rule(actor=org.designer, obj=org.obj, name="Division", trigger="save", condition="",
                  actions=[{"type": "set_field", "field": "annees", "expression": "annees / 0"}])
    r = svc.create_record(actor=org.designer, obj=org.obj, entity_id=org.entity.pk, data={"nom": "x", "annees": 2})
    assert RuleRun.objects.filter(ok=False).exists() and r.data["annees"] == 2     # rule failed, record kept
    svc.archive_record(actor=org.designer, record=r)
    with pytest.raises(ValidationError):
        svc.update_record(actor=org.designer, record=r, data={"nom": "y"})
    assert not svc.visible_records(org.designer, org.obj).exists()
    listing = ai_tools.get("studio_list_records")
    created = ai_tools.get("studio_create_record").handler(user=org.designer, entity_id=org.entity.pk,
                                                           module="x_cimetiere", object="defunt",
                                                           data={"nom": "Par l'assistant"})
    assert created["number"].startswith("DEF-")
    assert listing.handler(user=org.designer, entity_id=org.entity.pk, module="x_cimetiere",
                           object="defunt")["records"][0]["title"] == "Par l'assistant"
    with pytest.raises(ValueError):
        listing.handler(user=org.designer, entity_id=org.entity.pk, module="x_nope", object="defunt")
