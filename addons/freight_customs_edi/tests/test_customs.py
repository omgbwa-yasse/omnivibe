"""Customs EDI: XML message, demo customs steps, Sydonia answers (mocked), rejection, rights and entities."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from decimal import Decimal
from unittest import mock

import pytest
from django.core.exceptions import ValidationError

from addons.freight_customs_edi import services as s
from addons.freight_customs_edi.models import CustomsSubmission
from modules.freight_forwarding import defaults
from modules.freight_forwarding.models import Declaration, DeclarationLine, Shipment, TrackingEvent
from omni.core.settings import set_setting
from omni.testing import UserFactory, contact
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db
D = Decimal


@pytest.fixture
def w(db):
    w = world("freight_forwarding")
    defaults.install(w.a)
    w.ship = Shipment.objects.create(entity=w.a, customer=contact(w.a, "Import SARL"), origin="Shanghai",
                                     destination="Douala", number="TR-1", goods_value=D("10000000"),
                                     transport_document="MSKU-BL-1", consignee="Import SARL")
    w.decl = Declaration.objects.create(entity=w.a, shipment=w.ship, regime="IM4")
    DeclarationLine.objects.create(entity=w.a, declaration=w.decl, hs_code="85171300", description="Téléphones",
                                   origin_country="CN", customs_value=D("1000000"), duty_rate=D("10"),
                                   vat_rate=D("19.25"), other_taxes_rate=D("2"))
    return w


def test_message_has_the_sad_fields(w):
    root = ET.fromstring(s.message(w.decl).split("\n", 1)[1])
    assert root.findtext("Identification/Office_segment/Customs_clearance_office_code") == "CMDLA"
    assert root.findtext("Identification/Type/Type_of_declaration") == "IM"
    assert root.findtext("Identification/Type/General_procedure_code") == "4"
    assert root.findtext("Item/Tarification/HScode/Commodity_code") == "85171300"
    assert root.findtext("Valuation/Total_CIF") == "1000000.00"


def test_demo_customs_registers_assesses_and_releases(w):
    sub = s.send(w.manager, w.decl)
    w.decl.refresh_from_db()
    assert sub.status == "registered" and w.decl.status == "lodged" and w.decl.customs_reference == sub.ref
    s.refresh(sub)
    w.decl.refresh_from_db()
    assert sub.status == "assessed" and w.decl.status == "assessed" and sub.customs_total == w.decl.total
    s.refresh(sub)
    assert sub.status == "released" and sub.release_number.startswith("BAE-")
    codes = list(TrackingEvent.objects.filter(shipment=w.ship).values_list("code", flat=True))
    assert {"customs_registered", "customs_assessed", "customs_released"} <= set(codes)
    with pytest.raises(ValidationError):
        s.send(w.manager, w.decl)


def test_sydonia_answers_and_rejection(w, monkeypatch):
    for k, v in {"OMNI_SYDONIA_URL": "https://asycuda.example/ws", "OMNI_SYDONIA_USER": "u",
                 "OMNI_SYDONIA_PASSWORD": "p"}.items():
        monkeypatch.setenv(k, v)
    set_setting("freight_customs_edi", "provider", "sydonia", actor=UserFactory(is_superuser=True), target_id=w.a.pk)
    xml_ok = b"<answer><ref>L-2026-555</ref><status>enregistree</status></answer>"
    with mock.patch("addons.freight_customs_edi.providers.requests.post",
                    return_value=mock.Mock(status_code=200, headers={"Content-Type": "application/xml"},
                                           content=xml_ok)) as post:
        sub = s.send(w.manager, w.decl)
    assert sub.ref == "L-2026-555" and post.call_args.kwargs["auth"] == ("u", "p")
    assert b"<Commodity_code>85171300</Commodity_code>" in post.call_args.kwargs["data"]
    js = mock.Mock(status_code=200, headers={"Content-Type": "application/json"},
                   json=lambda: {"status": "rejetee", "reason": "Valeur sous-évaluée"})
    with mock.patch("addons.freight_customs_edi.providers.requests.get", return_value=js):
        s.refresh(sub)
    assert sub.status == "rejected" and sub.reason == "Valeur sous-évaluée"


def test_api_rights_and_other_entity(w):
    r = w.api.get(f"/api/v1/freight_customs_edi/declarations?entity={w.a.pk}")
    assert r.status_code == 200 and r.json()["items"][0]["submission"] is None
    assert w.api_nobody.post(f"/api/v1/freight_customs_edi/declarations/{w.decl.pk}/send").status_code == 403
    assert w.api_b.post(f"/api/v1/freight_customs_edi/declarations/{w.decl.pk}/send").status_code == 403
    assert w.api.post(f"/api/v1/freight_customs_edi/declarations/{w.decl.pk}/send").status_code == 200
    r = w.api.get(f"/api/v1/freight_customs_edi/declarations/{w.decl.pk}/message.xml")
    assert r.status_code == 200 and b"<ASYCUDA" in r.content
    assert CustomsSubmission.objects.count() == 1
