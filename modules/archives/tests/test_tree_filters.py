"""Producer of documents and folders, tree browsing (in_node) and home filters (plan, producer, recent)."""
from __future__ import annotations

import datetime as dt

from django.utils import timezone

from modules.archives.models import Document
from modules.archives.services import metadata as md
from omni.testing import UnitFactory

from .conftest import api_as


def _ids(r):
    return {d["id"] for d in r.json()["data"]}


def test_producer_defaults_filters_and_tree(records):
    hall = records.hall
    sg = records.agent.assignments.first().position.unit
    doc = records.file(title="Lettre")  # filed by the agent of the general secretariat
    assert doc.producer_id == sg.id

    finance = UnitFactory(entity=hall, name="Finances")
    other_doc = records.file(title="Budget", node=records.council, producer_id=finance.id)
    assert other_doc.producer_id == finance.id

    api = api_as(records.archivist)
    base = f"/api/v1/archives/documents?entity={hall.id}"
    assert _ids(api.get(f"{base}&producer_id={finance.id}")) == {str(other_doc.pk)}
    # plan filter includes sub-headings: 1 → 1.2
    assert _ids(api.get(f"{base}&node_id={records.admin_node.id}")) == {str(doc.pk)}
    # tree view: documents directly in the heading only
    assert _ids(api.get(f"{base}&in_node={records.admin_node.id}")) == set()
    assert _ids(api.get(f"{base}&in_node={records.mail_node.id}")) == {str(doc.pk)}
    Document.objects.filter(pk=doc.pk).update(updated_at=timezone.now() - dt.timedelta(days=40))
    assert _ids(api.get(f"{base}&recent=30")) == {str(other_doc.pk)}

    r = api.get(f"/api/v1/archives/producers?entity={hall.id}").json()
    assert {u["name"] for u in r["data"]} >= {"Finances", sg.name}

    # folder: producer by default from the actor, a document attached takes it
    folder = md.save_folder(actor=records.archivist, entity_id=hall.id, title="Marché 2026",
                            node_id=records.mail_node.id, producer_id=finance.id)
    assert folder.producer_id == finance.id
    rows = api.get(f"/api/v1/archives/folders?entity={hall.id}&in_node={records.mail_node.id}").json()["data"]
    assert [f["producer_name"] for f in rows] == ["Finances"]
    # tree: a document in a folder leaves the heading level
    Document.objects.filter(pk=doc.pk).update(folder=folder)
    assert _ids(api.get(f"{base}&in_node={records.mail_node.id}")) == set()
    assert _ids(api.get(f"{base}&folder_id={folder.pk}")) == {str(doc.pk)}

    # edit the producer; a unit of another entity is refused
    assert api.patch(f"/api/v1/archives/documents/{doc.pk}", {"producer_id": None}, format="json").status_code == 200
    foreign = UnitFactory(entity=records.other)
    assert api.patch(f"/api/v1/archives/documents/{doc.pk}", {"producer_id": foreign.id},
                     format="json").status_code == 422
