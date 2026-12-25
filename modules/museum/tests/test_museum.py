"""Module 72: entry, accession with provenance, movements, loans out, deaccession, exhibitions, LIDO."""
import datetime as dt
from decimal import Decimal as D

import pytest
from django.utils import timezone

from modules.museum import services as s
from modules.museum.models import ConditionCheck, Entry, Exhibition, Loan, Location, MuseumObject, ObjectName
from modules.museum.workflows import loan_flow, object_flow
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world

TODAY = timezone.localdate()


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("museum")
    w.store = Location.objects.create(entity=w.a, code="R1", name="Réserve 1")
    w.hall = Location.objects.create(entity=w.a, code="S1", name="Salle 1", kind="display")
    w.donor = contact(w.a, "Famille Bell")
    e = Entry(entity=w.a, depositor=w.donor, date=TODAY, reason="acquisition", description="Masque")
    s.validate_entry(e)
    e.save()
    w.obj = MuseumObject.objects.create(entity=w.a, entry=e, object_name=ObjectName.objects.get(entity=w.a, code="mask"),
                                        title="Masque bamiléké", maker="Bamiléké", acquisition_method="gift",
                                        acquired_on=TODAY, insured_value=D("5000000"), published=True)
    return w


def accessioned(w):
    MuseumObject.objects.filter(pk=w.obj.pk).update(provenance="Don de la famille Bell, collecté en 1950.",
                                                    legal_title_checked=True)
    return object_flow.run(MuseumObject.objects.get(pk=w.obj.pk), "accession", actor=w.manager)


def test_contract_defaults(w):
    assert_contract("museum")
    assert_defaults_idempotent("museum", w.a)


def test_rg03_accession_needs_provenance(w):
    with pytest.raises(Exception, match="RG03"):
        object_flow.run(w.obj, "accession", actor=w.manager)
    o = accessioned(w)
    assert o.inventory_number == f"{TODAY.year}.0001"


def test_rg04_movements_and_sensitive(w):
    o = accessioned(w)
    s.move(o, w.manager, {"location_id": w.store.pk, "reason": "Rangement"})
    s.move(MuseumObject.objects.get(pk=o.pk), w.manager, {"location_id": w.hall.pk, "reason": "Exposition"})
    assert o.movements.count() == 2 and MuseumObject.objects.get(pk=o.pk).location_id == w.hall.pk
    MuseumObject.objects.filter(pk=o.pk).update(sensitive=True)
    with pytest.raises(Exception, match="RG04"):
        s.move(MuseumObject.objects.get(pk=o.pk), w.manager, {"location_id": w.hall.pk})


def test_rg05_rg06_loan_out(w):
    o = accessioned(w)
    l = Loan(entity=w.a, direction="out", partner=contact(w.a, "Musée national"), purpose="Expo",
             start=TODAY, end=TODAY + dt.timedelta(days=90))
    s.validate_loan(l)
    l.save()
    l.objects_list.add(o)
    with pytest.raises(Exception, match="RG05"):                  # no condition report
        loan_flow.run(l, "approve", actor=w.manager)
    ConditionCheck.objects.create(entity=w.a, obj=o, date=TODAY, condition="good")
    l = loan_flow.run(Loan.objects.get(pk=l.pk), "approve", actor=w.manager)
    with pytest.raises(Exception, match="RG06"):
        loan_flow.run(l, "start", actor=w.manager)
    Loan.objects.filter(pk=l.pk).update(agreement_signed=True, insurance_reference="AXA-1")
    loan_flow.run(Loan.objects.get(pk=l.pk), "start", actor=w.manager)
    assert MuseumObject.objects.get(pk=o.pk).status == "loaned_out"
    loan_flow.run(Loan.objects.get(pk=l.pk), "return", actor=w.manager)
    assert MuseumObject.objects.get(pk=o.pk).status == "accessioned"


def test_rg07_deaccession_and_rg08_exhibitions(w):
    o = accessioned(w)
    with pytest.raises(Exception, match="RG07"):
        object_flow.run(o, "deaccession", actor=w.manager, data={"reason": "Décision du conseil scientifique du 3 mai"})
    x1 = Exhibition.objects.create(entity=w.a, title="A", start=TODAY, end=TODAY + dt.timedelta(days=30),
                                   location=w.hall)
    x2 = Exhibition.objects.create(entity=w.a, title="B", start=TODAY + dt.timedelta(days=10),
                                   end=TODAY + dt.timedelta(days=60), location=w.hall)
    s.add_objects(x1, w.manager, {"object_ids": [o.pk]})
    with pytest.raises(Exception, match="RG08"):
        s.add_objects(x2, w.manager, {"object_ids": [o.pk]})
    assert s.needing_attention(entity_id=w.a.pk)["not_checked"] == [o.inventory_number]


def test_f08_lido(w):
    o = accessioned(w)
    xml = s.export_lido(entity_id=w.a.pk)
    assert o.inventory_number in xml and "Masque bamiléké" in xml and "lidoWrap" in xml


def test_api_isolation(w):
    assert w.api.get("/api/v1/museum/objects").json()["total"] == 1
    assert w.api_b.get(f"/api/v1/museum/objects/{w.obj.pk}").status_code == 404
