"""Add-on portal: sign-in by code, isolation between contacts, records, files, payment, closed portal."""
from __future__ import annotations

import re

import pytest
from django.core import mail
from django.test import Client

from addons.portal import services as portal
from addons.portal.models import PortalCode
from modules.contacts.models.contact import Contact
from modules.payments.tests.test_payments import pay, w  # noqa: F401 — fixture
from omni.core import settings as st
from omni.testing import UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def cust(w):  # noqa: F811
    c = w.client
    c.email, c.phone = "ngono@example.org", "+237 699 00 11 22"
    c.refresh_search_keys()
    c.save()
    return c


def sign_in(entity_id: int, ident: str) -> str:
    http = Client()
    assert http.post(f"/api/v1/client_portal/{entity_id}/code", {"ident": ident}, content_type="application/json"
                     ).status_code == 200
    code = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
    r = http.post(f"/api/v1/client_portal/{entity_id}/login", {"ident": ident, "code": code},
                  content_type="application/json")
    assert r.status_code == 200
    return r.json()["session"]


def get(entity_id, path, key, **kw):
    return Client().get(f"/api/v1/client_portal/{entity_id}{path}", HTTP_X_PORTAL_SESSION=key, **kw)


def test_sign_in_by_email_and_see_my_payments(w, cust):  # noqa: F811
    p = pay(w, "12000", "mobile_money", label="Frais de scolarité")
    key = sign_in(w.a.pk, "Ngono@Example.org")
    data = get(w.a.pk, "/me", key).json()
    assert data["contact"]["name"] == cust.name
    pays = [s for s in data["sections"] if s["module"] == "payments"]
    assert pays and pays[0]["rows"][0]["id"] == str(p.pk) and pays[0]["rows"][0]["pay"] is True
    assert pays[0]["rows"][0]["amount"] == "12000.00"
    assert PortalCode.objects.get().code_hash != re.search(r"\d{6}", mail.outbox[-1].body).group(0)


def test_unknown_address_gets_the_same_answer_and_no_mail(w, cust):  # noqa: F811
    r = Client().post(f"/api/v1/client_portal/{w.a.pk}/code", {"ident": "nobody@example.org"},
                      content_type="application/json")
    assert r.status_code == 200 and "Si ces coordonnées" in r.json()["message"] and mail.outbox == []


def test_wrong_code_is_limited(w, cust):  # noqa: F811
    Client().post(f"/api/v1/client_portal/{w.a.pk}/code", {"ident": cust.email}, content_type="application/json")
    for _ in range(portal.MAX_ATTEMPTS):
        r = Client().post(f"/api/v1/client_portal/{w.a.pk}/login", {"ident": cust.email, "code": "000000"},
                          content_type="application/json")
        assert r.status_code == 422
    good = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
    r = Client().post(f"/api/v1/client_portal/{w.a.pk}/login", {"ident": cust.email, "code": good},
                      content_type="application/json")
    assert r.status_code == 422                                   # code burnt after 5 wrong tries


def test_another_contact_cannot_reach_my_records(w, cust):  # noqa: F811
    p = pay(w, "5000", "mobile_money")
    other = Contact.objects.create(entity=w.a, name="Autre client", email="autre@example.org")
    key = sign_in(w.a.pk, other.email)
    assert all(s["module"] != "payments" for s in get(w.a.pk, "/me", key).json()["sections"])
    r = Client().post(f"/api/v1/client_portal/{w.a.pk}/pay/{p.pk}", HTTP_X_PORTAL_SESSION=key)
    assert r.status_code == 422
    assert get(w.a.pk, "/me", "not-a-session").status_code == 401


def test_pay_from_the_portal_creates_a_mobile_money_link(w, cust):  # noqa: F811
    p = pay(w, "8000", "mobile_money")
    key = sign_in(w.a.pk, cust.email)
    r = Client().post(f"/api/v1/client_portal/{w.a.pk}/pay/{p.pk}", HTTP_X_PORTAL_SESSION=key)
    assert r.status_code == 200 and "/payer/" in r.json()["url"]


def test_closed_portal(w, cust):  # noqa: F811
    key = sign_in(w.a.pk, cust.email)
    st.set_setting("portal", "enabled", False, actor=UserFactory(is_superuser=True), target_id=w.a.pk)
    assert Client().get(f"/api/v1/client_portal/{w.a.pk}").status_code == 404
    assert get(w.a.pk, "/me", key).status_code == 401


def test_logout(w, cust):  # noqa: F811
    key = sign_in(w.a.pk, cust.email)
    assert Client().delete(f"/api/v1/client_portal/{w.a.pk}/me", HTTP_X_PORTAL_SESSION=key).status_code == 200
    assert get(w.a.pk, "/me", key).status_code == 401


def test_invoice_paid_from_the_portal_is_settled_in_sales(w, cust, django_capture_on_commit_callbacks):  # noqa: F811
    from addons.payments_mobile_money import services as mm
    from addons.payments_mobile_money.models import MobileMoneyRequest
    from modules.sales import services as sales
    from modules.sales.models import SalesDocument
    inv = sales.create_invoice(entity=w.a, customer=cust, lines=[{"label": "Frais d'examen", "unit_price": 7500}])
    draft = sales.create_document(kind="invoice", entity=w.a, customer=cust, post=False,
                                  lines=[{"label": "Brouillon", "unit_price": 1}])
    key = sign_in(w.a.pk, cust.email)
    rows = [r for sec in get(w.a.pk, "/me", key).json()["sections"] if sec["kind"] == "omni_sales.salesdocument"
            for r in sec["rows"]]
    assert [r["id"] for r in rows] == [str(inv.pk)] and rows[0]["pay"] and rows[0]["due"] == "7500.00"
    assert str(draft.pk) not in [r["id"] for r in rows]                     # no draft on the portal
    r = Client().post(f"/api/v1/client_portal/{w.a.pk}/pay/omni_sales.salesdocument/{inv.pk}",
                      HTTP_X_PORTAL_SESSION=key)
    assert r.status_code == 200, r.content
    req = MobileMoneyRequest.objects.get(token=r.json()["url"].rsplit("/", 1)[-1])
    with django_capture_on_commit_callbacks(execute=True):
        mm.demo_answer(mm.start(req, phone="650000000", operator="mtn"), True)
    inv = SalesDocument.objects.get(pk=inv.pk)
    assert inv.state == "paid" and inv.balance == 0
