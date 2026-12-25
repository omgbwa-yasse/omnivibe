"""Liaison property_rental → portal: the tenant pays the rent online (receipt) and reports an incident."""
import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from addons.payments_mobile_money import services as mm
from addons.portal import forms
from addons.portal import services as portal
from addons.portal.billing import payment_for
from modules.property_rental import services as s
from modules.property_rental.models import Incident, Lease, Property, PropertyType, RentCall
from modules.property_rental.tests.test_rental import activate
from omni.testing import contact
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    from omni.core.models import Grant, Position
    w = world("property_rental", "payments")
    pos = Position.objects.get(title="Responsable", unit=w.unit)
    for p in ("sales.view", "sales.manage", "sales.operate"):
        Grant.objects.create(position=pos, permission=p)
    flat = Property.objects.create(entity=w.a, code="A1", name="Appartement A1",
                                   type=PropertyType.objects.get(entity=w.a, code="apartment"))
    w.tenant = contact(w.a, "Marie Essomba", kind="person")
    w.lease = Lease.objects.create(entity=w.a, property=flat, tenant=w.tenant, start_date=dt.date(2026, 3, 16),
                                   rent=Decimal("100000"), charges=Decimal("10000"), deposit=Decimal("200000"))
    activate(w)
    return w


def test_tenant_pays_rent_online_and_gets_a_receipt(w, django_capture_on_commit_callbacks):
    call = s.issue_rent_call(w.lease, on=dt.date(2026, 4, 2), actor=w.manager)
    data = portal.overview(w.tenant)
    rent = [x for x in data["sections"] if x["kind"] == "omni_property_rental.rentcall"]
    assert len(rent) == 1 and rent[0]["forms"][0]["id"] == "rental_incident"
    row = next(r for r in rent[0]["rows"] if r["id"] == str(call.pk))
    assert row["pay"] and row["due"] == "110000.00"
    invoices = [r for x in data["sections"] if x["kind"] == "omni_sales.salesdocument" for r in x["rows"]]
    assert str(call.invoice_id) not in [r["id"] for r in invoices]           # not offered twice
    assert all(x["kind"] != "omni_property_rental.lease" for x in data["sections"])
    req = mm.link_for_customer(payment_for(w.tenant, "omni_property_rental.rentcall", call))
    with django_capture_on_commit_callbacks(execute=True):
        mm.demo_answer(mm.start(req, phone="650000000", operator="orange"), True)
    call = RentCall.objects.get(pk=call.pk)
    assert call.status == "paid" and call.receipt_number.startswith("QUIT-")


def test_incident_reported_online(w):
    msg = forms.submit("rental_incident", w.tenant, {"lease": str(w.lease.pk), "title": "Fuite sous l'évier",
                                                     "urgency": "high"})
    assert "enregistré" in msg
    inc = Incident.objects.get(lease=w.lease)
    assert inc.title == "Fuite sous l'évier" and inc.urgency == "high" and inc.status == "open"
    with pytest.raises(ValidationError):
        forms.submit("rental_incident", contact(w.a, "Voisin"), {"lease": str(w.lease.pk), "title": "x"})
    with pytest.raises(ValidationError):
        forms.submit("rental_incident", w.tenant, {"lease": str(w.lease.pk), "title": "x", "urgency": "énorme"})
