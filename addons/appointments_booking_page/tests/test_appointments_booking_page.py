"""Liaison appointments → portal: public booking, slot held while paying, confirmed once paid or freed."""
import datetime as dt
from decimal import Decimal

import pytest
from django.test import Client
from django.utils import timezone

from addons.payments_mobile_money import services as mm
from addons.payments_mobile_money.models import MobileMoneyRequest
from addons.portal import shop
from addons.portal.models import OnlineOrder
from modules.appointments.models import Appointment, Availability, BookableService, Provider
from modules.payments.tests.test_payments import w  # noqa: F401 — fixture

pytestmark = pytest.mark.django_db


@pytest.fixture
def salon(w):  # noqa: F811
    svc = BookableService.objects.create(entity=w.a, name="Coupe", duration_minutes=60, price=Decimal("3000"))
    free = BookableService.objects.create(entity=w.a, name="Conseil", duration_minutes=30)
    pr = Provider.objects.create(entity=w.a, name="Awa")
    pr.services.add(svc, free)
    day = timezone.localdate() + dt.timedelta(days=7)
    Availability.objects.create(entity=w.a, provider=pr, weekday=day.weekday(), start=dt.time(9), end=dt.time(12))
    return svc, free, pr, day


def api(w, path, body=None):  # noqa: F811
    url = f"/api/v1/client_portal/{w.a.pk}{path}"
    return Client().post(url, body, content_type="application/json") if body is not None else Client().get(url)


def test_book_pay_confirm(w, salon, django_capture_on_commit_callbacks):  # noqa: F811
    svc, _, pr, day = salon
    assert [i["title"] for i in api(w, "/shop/rendez-vous").json()["items"]] == ["Conseil", "Coupe"]
    provs = api(w, f"/shop/rendez-vous/{svc.pk}/options/provider").json()["options"]
    slots = api(w, f"/shop/rendez-vous/{svc.pk}/options/slot?provider={pr.pk}&day={day}").json()["options"]
    assert provs == [{"value": str(pr.pk), "label": "Awa"}] and slots[0]["label"] == "09:00"
    r = api(w, "/shop/rendez-vous", {"item": str(svc.pk), "name": "Joël Mba", "phone": "699887766",
                                     "provider": str(pr.pk), "day": str(day), "slot": slots[0]["value"]})
    assert r.status_code == 201, r.content
    a = Appointment.objects.get()
    assert a.state == "booked"                                      # held while paying
    again = api(w, f"/shop/rendez-vous/{svc.pk}/options/slot?provider={pr.pk}&day={day}").json()["options"]
    assert slots[0]["value"] not in [o["value"] for o in again]
    url = api(w, f"/order/{r.json()['token']}", {}).json()["url"]
    req = MobileMoneyRequest.objects.get(token=url.rsplit("/", 1)[-1])
    with django_capture_on_commit_callbacks(execute=True):
        mm.demo_answer(mm.start(req, phone="699887766", operator="orange"), True)
    a.refresh_from_db()
    assert a.state == "confirmed" and a.contact.phone == "699887766"


def test_free_service_is_confirmed_at_once_and_unpaid_slot_is_freed(w, salon):  # noqa: F811
    svc, free, pr, day = salon
    slot = api(w, f"/shop/rendez-vous/{free.pk}/options/slot?provider={pr.pk}&day={day}").json()["options"][0]
    r = api(w, "/shop/rendez-vous", {"item": str(free.pk), "name": "A B", "email": "ab@example.org",
                                     "provider": str(pr.pk), "day": str(day), "slot": slot["value"]}).json()
    assert r["status"] == "paid" and Appointment.objects.get().state == "confirmed"
    slot2 = api(w, f"/shop/rendez-vous/{svc.pk}/options/slot?provider={pr.pk}&day={day}").json()["options"][-1]
    r2 = api(w, "/shop/rendez-vous", {"item": str(svc.pk), "name": "C D", "email": "cd@example.org",
                                      "provider": str(pr.pk), "day": str(day), "slot": slot2["value"]}).json()
    OnlineOrder.objects.filter(token=r2["token"]).update(expires_at=timezone.now() - dt.timedelta(minutes=1))
    assert shop.expire_old() == 1
    assert Appointment.objects.get(start=dt.datetime.fromisoformat(slot2["value"])).state == "cancelled"


def test_taken_slot_is_refused(w, salon):  # noqa: F811
    svc, _, pr, day = salon
    slot = api(w, f"/shop/rendez-vous/{svc.pk}/options/slot?provider={pr.pk}&day={day}").json()["options"][0]
    body = {"item": str(svc.pk), "name": "A B", "email": "ab@example.org", "provider": str(pr.pk),
            "day": str(day), "slot": slot["value"]}
    assert api(w, "/shop/rendez-vous", body).status_code == 201
    r = api(w, "/shop/rendez-vous", {**body, "email": "zz@example.org"})
    assert r.status_code == 422 and "créneau" in r.content.decode()
