"""EAD / EAC / OAI-PMH: harvesting what the portal shows, safe EAD import, EAC round trip."""
from xml.etree import ElementTree as ET

import pytest
from django.core.cache import cache
from django.core.exceptions import ValidationError
from rest_framework.test import APIClient

from addons.historical_archives_ead import services as s
from addons.historical_archives_ead.models import Harvest, ImportJob, OaiStamp
from addons.historical_archives_portal.tests.test_portal import TODAY, setp, unit
from modules.historical_archives.models import (
    AccessRule,
    Creator,
    CreatorRelation,
    DescriptionUnit,
    IndexTerm,
    UnitIndex,
)
from modules.historical_archives.workflows import unit_flow
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import UserFactory
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db
OAI = "{http://www.openarchives.org/OAI/2.0/}"


@pytest.fixture
def w(db):
    cache.clear()
    w = world("historical_archives", "historical_archives_ead")
    setp(w, "description.dates_within_parent", False)
    w.admin = UserFactory(is_superuser=True)
    set_setting("historical_archives_ead", "oai_enabled", True, actor=w.admin, target_id=w.a.pk)
    set_setting("historical_archives_ead", "page_size", 10, actor=w.admin, target_id=w.a.pk)
    w.creator = Creator.objects.create(entity=w.a, identifier="C1", name="Mairie de Kribi")
    w.fonds = unit(w, "1K", "Mairie de Kribi", "fonds", access_rule=AccessRule.objects.get(entity=w.a, code="open"))
    w.open = unit(w, "1K1", "Délibérations sur le port", "series", w.fonds, scope_content="Le port de pêche")
    w.closed = unit(w, "1K2", "Personnel", "series", w.fonds, date_end=TODAY,
                    access_rule=AccessRule.objects.get(entity=w.a, code="g50"))
    w.draft = unit(w, "1K3", "Brouillon", "series", w.fonds, publish=False)
    w.web = APIClient()
    w.url = f"/api/v1/historical_archives_ead/oai/{w.a.pk}"
    return w


def get(w, **params):
    r = w.web.get(w.url, params)
    assert r.status_code == 200, r.content
    return ET.fromstring(r.content)


def ids(root):
    return {h.find(f"{OAI}identifier").text: h.get("status") for h in root.iter(f"{OAI}header")}


def test_oai_shows_what_the_portal_shows(w):
    root = get(w, verb="ListIdentifiers", metadataPrefix="oai_dc")
    got = ids(root)
    assert f"oai:omni:{w.a.pk}:{w.open.pk}" in got and f"oai:omni:{w.a.pk}:{w.fonds.pk}" in got
    assert f"oai:omni:{w.a.pk}:{w.closed.pk}" not in got and f"oai:omni:{w.a.pk}:{w.draft.pk}" not in got
    rec = get(w, verb="GetRecord", metadataPrefix="oai_dc", identifier=f"oai:omni:{w.a.pk}:{w.open.pk}")
    assert "Délibérations sur le port" in ET.tostring(rec, encoding="unicode")
    ead = get(w, verb="GetRecord", metadataPrefix="oai_ead", identifier=f"oai:omni:{w.a.pk}:{w.open.pk}")
    assert ead.find(".//{urn:isbn:1-931666-22-9}unitid").text == "1K1"
    sets = get(w, verb="ListSets")
    assert [x.text for x in sets.iter(f"{OAI}setSpec")] == [f"fonds:{w.fonds.pk}"]
    assert Harvest.objects.filter(entity_id=w.a.pk).count() == 4


def test_withdrawn_becomes_deleted_record(w):
    get(w, verb="Identify")
    unit_flow.run(w.fonds, "withdraw", actor=w.manager, data={"reason": "Erreur"})
    got = ids(get(w, verb="ListIdentifiers", metadataPrefix="oai_dc"))
    assert got[f"oai:omni:{w.a.pk}:{w.open.pk}"] == "deleted"
    assert OaiStamp.objects.get(unit_id=w.open.pk).deleted


def test_protocol_errors_and_tokens(w):
    for i in range(12):
        unit(w, f"1K1-{i:02}", f"Dossier {i}", "file", w.open)
    errors = lambda root: [e.get("code") for e in root.iter(f"{OAI}error")]  # noqa: E731
    assert errors(get(w, verb="Nope")) == ["badVerb"]
    assert errors(get(w, verb="ListRecords")) == ["badArgument"]
    assert errors(get(w, verb="ListRecords", metadataPrefix="marc")) == ["cannotDisseminateFormat"]
    assert errors(get(w, verb="GetRecord", metadataPrefix="oai_dc", identifier="oai:x:1")) == ["idDoesNotExist"]
    assert errors(get(w, verb="ListRecords", metadataPrefix="oai_dc", resumptionToken="zz")) == ["badArgument"]
    assert errors(get(w, verb="ListRecords", resumptionToken="zz")) == ["badResumptionToken"]
    assert errors(get(w, verb="ListRecords", metadataPrefix="oai_dc", until="2000-01-01")) == ["noRecordsMatch"]
    first = get(w, verb="ListRecords", metadataPrefix="oai_dc")
    tok = first.find(f".//{OAI}resumptionToken")
    assert len(list(first.iter(f"{OAI}record"))) == 10 and tok.get("completeListSize") == "14"
    second = get(w, verb="ListRecords", resumptionToken=tok.text)
    assert len(list(second.iter(f"{OAI}record"))) == 4
    assert second.find(f".//{OAI}resumptionToken").text is None


def test_closed_repository(w):
    set_setting("historical_archives_ead", "oai_enabled", False, actor=w.admin, target_id=w.a.pk)
    assert w.web.get(w.url, {"verb": "Identify"}).status_code == 404


EAD = b"""<?xml version="1.0" encoding="UTF-8"?>
<ead xmlns="urn:isbn:1-931666-22-9"><eadheader><eadid>2E</eadid></eadheader>
<archdesc level="fonds"><did><unitid>2E</unitid><unittitle>Chefferie de Bimbia</unittitle>
<origination><corpname>Chefferie de Bimbia</corpname></origination></did>
<controlaccess><geogname>Limbe</geogname><subject>Coutumes</subject></controlaccess>
<dsc><c level="file"><did><unitid>2E1</unitid><unittitle>Palabres</unittitle></did>
<controlaccess><subject>Coutumes</subject></controlaccess></c></dsc></archdesc></ead>"""


def test_ead_simulation_then_import(w):
    sim = s.import_ead(w.admin, w.a.pk, EAD, parent_id=None, dry_run=True, filename="2e.xml")
    assert sim["ok"] and sim["created"] == 2 and sim["terms_new"] == 2
    assert sim["creators_new"] == ["Chefferie de Bimbia"]
    assert not DescriptionUnit.objects.filter(entity=w.a, reference_code="2E").exists()
    assert not Creator.objects.filter(entity=w.a, name="Chefferie de Bimbia").exists()
    res = s.import_ead(w.admin, w.a.pk, EAD, parent_id=None, dry_run=False)
    root = DescriptionUnit.objects.get(pk=res["root"])
    assert root.creator.name == "Chefferie de Bimbia"
    assert set(UnitIndex.objects.filter(unit=root).values_list("term__name", flat=True)) == {"Limbe", "Coutumes"}
    assert IndexTerm.objects.get(entity=w.a, name="Limbe").kind == "place"
    again = s.import_ead(w.admin, w.a.pk, EAD, parent_id=None, dry_run=True)
    assert not again["ok"] and "déjà utilisée" in again["errors"][0]
    assert ImportJob.objects.filter(entity_id=w.a.pk).count() == 3
    with pytest.raises(ValidationError):
        s.import_ead(w.admin, w.a.pk, b'<!DOCTYPE x [<!ENTITY a "b">]><ead/>', parent_id=None, dry_run=True)


def test_eac_round_trip(w):
    other = Creator.objects.create(entity=w.a, identifier="C2", name="Commune de Kribi")
    w.creator.other_names, w.creator.places = "Mairie de Kribi-Ville", "Kribi; Océan"
    w.creator.history = "Créée en 1955.\n\nÉrigée en commune urbaine en 1959."
    w.creator.save()
    CreatorRelation.objects.create(entity=w.a, creator=w.creator, related=other, kind="temporal", dates="1959")
    xml, name = s.export_eac(w.admin, w.creator.pk)
    assert name == "c1.xml" and b"Commune de Kribi" in xml
    data = xml.replace(b"<recordId>C1</recordId>", b"<recordId>C9</recordId>")
    sim = s.import_eac(w.admin, w.a.pk, data, dry_run=True)
    assert sim["ok"] and sim["created"] == ["C9"] and not Creator.objects.filter(identifier="C9").exists()
    s.import_eac(w.admin, w.a.pk, data, dry_run=False)
    c9 = Creator.objects.get(entity=w.a, identifier="C9")
    assert c9.places == "Kribi; Océan" and c9.history.startswith("Créée en 1955.") and "1959." in c9.history
    assert c9.other_names == "Mairie de Kribi-Ville"
    assert CreatorRelation.objects.filter(creator=c9, related=other, kind="temporal").exists()
    upd = s.import_eac(w.admin, w.a.pk, data, dry_run=False)
    assert upd["updated"] == ["C9"] and upd["relations"] == 0


def test_rights(w):
    nobody = UserFactory()
    with pytest.raises(PermissionDenied):
        s.import_ead(nobody, w.a.pk, EAD, parent_id=None, dry_run=True)
    w.web.force_authenticate(w.admin)
    r = w.web.get(f"/api/v1/historical_archives_ead/overview?entity={w.a.pk}")
    assert r.status_code == 200 and r.data["oai"]["enabled"] and r.data["oai"]["records"] == 2
    assert w.web.get(f"/api/v1/historical_archives_ead/units/{w.fonds.pk}/ead").status_code == 200
