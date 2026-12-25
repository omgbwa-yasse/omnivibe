"""Liaison events → portal: public ticket office, paid by mobile money, tickets issued after payment."""
import datetime as dt
from decimal import Decimal

import pytest
from django.core import mail
from django.test import Client
from django.utils import timezone

from addons.payments_mobile_money import services as mm
from addons.payments_mobile_money.models import MobileMoneyRequest
from addons.portal.models import OnlineOrder
from modules.events.models import Event, Ticket, TicketType
from modules.payments.tests.test_payments import w  # noqa: F401 — fixture

pytestmark = pytest.mark.django_db


@pytest.fixture
def show(w):  # noqa: F811
    start = timezone.now() + dt.timedelta(days=10)
    ev = Event.objects.create(entity=w.a, name="Concert de Noël", venue="Palais des sports", start=start,
                              end=start + dt.timedelta(hours=3), capacity=3, state="published")
    return TicketType.objects.create(entity=w.a, event=ev, name="Standard", price=Decimal("5000"), quota=3)


def api(w, path, body=None):  # noqa: F811
    url = f"/api/v1/client_portal/{w.a.pk}{path}"
    c = Client()
    return c.post(url, body, content_type="application/json") if body is not None else c.get(url)


def test_buy_two_tickets_online(w, show, django_capture_on_commit_callbacks):  # noqa: F811
    cat = api(w, "/shop/billetterie").json()
    assert cat["items"][0]["title"] == "Concert de Noël — Standard" and cat["items"][0]["left"] == 3
    r = api(w, "/shop/billetterie", {"item": str(show.pk), "quantity": 2, "name": "Awa Bello",
                                     "email": "awa@example.org"})
    assert r.status_code == 201, r.content
    order = r.json()
    assert order["amount"] == "10000.00" and order["status"] == "pending"
    assert Ticket.objects.count() == 0                                   # nothing issued before payment
    url = api(w, f"/order/{order['token']}", {}).json()["url"]
    req = MobileMoneyRequest.objects.get(token=url.rsplit("/", 1)[-1])
    with django_capture_on_commit_callbacks(execute=True):
        mm.demo_answer(mm.start(req, phone="650000000", operator="mtn"), True)
    done = api(w, f"/order/{order['token']}").json()
    assert done["status"] == "paid" and len(done["records"]) == 2 and done["records"][0]["label"].startswith("Billet ")
    tickets = list(Ticket.objects.all())
    assert len(tickets) == 2 and tickets[0].holder.email == "awa@example.org"
    assert tickets[0].invoice.state == "paid"
    assert any("est confirmée" in m.body and "awa@example.org" in m.to for m in mail.outbox)


def test_sold_out_and_paid_too_late_is_flagged(w, show, django_capture_on_commit_callbacks):  # noqa: F811
    assert api(w, "/shop/billetterie", {"item": str(show.pk), "quantity": 4, "name": "A B",
                                        "phone": "650000001"}).status_code == 422
    order = api(w, "/shop/billetterie", {"item": str(show.pk), "quantity": 3, "name": "A B",
                                         "phone": "650000001"}).json()
    Ticket.objects.bulk_create([Ticket(entity=w.a, ticket_type=show, code="SOLDOUT01")])   # sold at the desk
    url = api(w, f"/order/{order['token']}", {}).json()["url"]
    req = MobileMoneyRequest.objects.get(token=url.rsplit("/", 1)[-1])
    with django_capture_on_commit_callbacks(execute=True):
        mm.demo_answer(mm.start(req, phone="650000001", operator="mtn"), True)
    od = OnlineOrder.objects.get(token=order["token"])
    assert od.status == "failed" and "places" in od.message
