"""Metadata of folders and documents (types, profiles, domains of values) and folders."""
from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError

from modules.archives.services import metadata as md
from omni.core.permissions import PermissionDenied

from .conftest import api_as, pdf


@pytest.fixture
def ref(records):
    r = records
    statut = md.save_domain(actor=r.archivist, entity_id=r.hall.id, name="Statut du marché",
                            values=[{"label": "En cours"}, {"label": "Attribué"}])
    montant = md.save_field(actor=r.archivist, entity_id=r.hall.id, name="Montant", data_type="decimal")
    etat = md.save_field(actor=r.archivist, entity_id=r.hall.id, name="Statut", data_type="list",
                         domain_id=statut.pk)
    signe = md.save_field(actor=r.archivist, entity_id=r.hall.id, name="Signé le", data_type="date")
    contrat = md.save_type(actor=r.archivist, entity_id=r.hall.id, kind="document", name="Contrat",
                           profile=[{"field_id": signe.pk, "mandatory": True}])
    marche = md.save_type(actor=r.archivist, entity_id=r.hall.id, kind="folder", name="Marché public",
                          code_prefix="MP", default_node_id=r.mail_node.pk, document_type_ids=[contrat.pk],
                          profile=[{"field_id": montant.pk, "mandatory": True},
                                   {"field_id": etat.pk, "default_value": "en_cours"}])
    r.__dict__.update(statut=statut, montant=montant, etat=etat, contrat=contrat, marche=marche)
    return r


def test_profile_validates_required_types_and_list_values(ref):
    with pytest.raises(ValidationError) as e:
        md.clean_metadata(ref.marche, {})
    assert "metadata.montant" in e.value.message_dict
    assert md.clean_metadata(ref.marche, {"montant": "1 500,5".replace(" ", "")}) == {"montant": "1500.5",
                                                                                       "statut": "en_cours"}
    with pytest.raises(ValidationError):
        md.clean_metadata(ref.marche, {"montant": "10", "statut": "inconnu"})
    with pytest.raises(ValidationError):
        md.save_field(actor=ref.archivist, entity_id=ref.hall.id, name="Sans liste", data_type="list")


def test_folder_gets_reference_heading_and_accepts_its_document_types(ref):
    f = md.save_folder(actor=ref.agent, entity_id=ref.hall.id, title="Marché éclairage", type_id=ref.marche.pk,
                       metadata={"montant": "25000000"})
    assert f.reference.startswith("MP-") and f.node_id == ref.mail_node.pk and f.metadata["statut"] == "en_cours"
    doc = ref.file(title="Contrat signé")
    with pytest.raises(ValidationError):  # the contract type requires « Signé le »
        md.describe_document(actor=ref.agent, document=doc, folder_id=f.pk, type_id=ref.contrat.pk, metadata={})
    doc = md.describe_document(actor=ref.agent, document=doc, folder_id=f.pk, type_id=ref.contrat.pk,
                               metadata={"signe_le": "2026-12-01"})
    assert doc.folder_id == f.pk and doc.metadata == {"signe_le": "2026-12-01"}
    other = md.save_type(actor=ref.archivist, entity_id=ref.hall.id, kind="document", name="Photo")
    with pytest.raises(ValidationError):  # not accepted by the folder type
        md.describe_document(actor=ref.agent, document=ref.file(title="Photo"), folder_id=f.pk, type_id=other.pk)
    with pytest.raises(PermissionDenied):
        md.save_type(actor=ref.agent, entity_id=ref.hall.id, kind="document", name="Interdit")


def test_api_files_a_document_into_a_folder_and_isolates_entities(ref):
    api = api_as(ref.agent)
    folder = api.post("/api/v1/archives/folders", {"entity": ref.hall.id, "title": "Marché route",
                                                   "type_id": ref.marche.pk, "metadata": {"montant": "10"}},
                      format="json")
    assert folder.status_code == 201, folder.content
    fid = folder.json()["id"]
    up = api.post("/api/v1/archives/documents", {"entity_id": ref.hall.id, "title": "Contrat", "folder_id": fid,
                                                 "type_id": ref.contrat.pk, "file": pdf(),
                                                 "metadata": '{"signe_le": "2026-12-02"}'}, format="multipart")
    assert up.status_code == 201, up.content
    body = up.json()
    assert body["folder_id"] == fid and body["type_name"] == "Contrat" and body["node_id"] == ref.mail_node.pk
    detail = api.get(f"/api/v1/archives/folders/{fid}").json()
    assert [d["title"] for d in detail["documents"]] == ["Contrat"] and detail["fields"][0]["code"] == "montant"
    listed = api.get(f"/api/v1/archives/documents?folder_id={fid}").json()
    assert listed["total"] == 1
    assert api_as(ref.outsider).get(f"/api/v1/archives/folders/{fid}").status_code == 404
    types = api.get(f"/api/v1/archives/metadata/types?entity={ref.hall.id}&kind=folder").json()["data"]
    assert [t["name"] for t in types] == ["Marché public"] and types[0]["profile"][0]["mandatory"] is True


def test_shelve_defaults_are_idempotent_and_types_are_domain_values(records):
    from modules.archives.metadata_defaults import ensure_defaults
    from modules.archives.models import RecordType, ValueDomain

    first = ensure_defaults(records.hall.id)
    assert first["fields"] == 44 and first["types"] == 6
    assert ensure_defaults(records.hall.id) == {"domains": 0, "values": 0, "fields": 0, "types": 0}
    folders = ValueDomain.objects.get(entity=records.hall, code="FOLDER_TYPES")
    assert set(folders.values.values_list("code", flat=True)) == {"FONDS", "PAPER_FOLDER", "PERSONNEL_FILE",
                                                                  "PUBLIC_CONTRACT"}
    birth = RecordType.objects.get(entity=records.hall, code="BIRTH_CERTIFICATE")
    required = set(birth.profile.filter(mandatory=True).values_list("field__code", flat=True))
    assert required == {"nom_enfant", "date_naissance", "lieu_naissance", "numero_acte"}
    assert birth.profile.filter(group="Description ISAD(G)").count() == 27
