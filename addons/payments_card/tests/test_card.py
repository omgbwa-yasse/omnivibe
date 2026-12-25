"""Card payments: demo card on the payment link, Stripe and CinetPay (mocked), notification read back, limits."""
from __future__ import annotations

from unittest import mock

import pytest
from django.core.exceptions import ValidationError
from django.test import Client

from addons.payments_card import services as card
from addons.payments_card.models import CardCheckout
from addons.payments_mobile_money import services as mm
from modules.payments.models import Payment
from modules.payments.tests.test_payments import pay, w  # noqa: F401
from omni.core.settings import set_setting
from omni.testing import UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def link(w):  # noqa: F811
    p = pay(w, amount="15002", method="mobile_money", label="Frais de scolarité")
    return p, mm.create_link(actor=w.manager, payment=p)


def test_demo_card_on_the_public_page(w, link):  # noqa: F811
    p, req = link
    web = Client()
    data = web.get(f"/api/v1/pay/{req.token}").json()
    assert data["card"]["enabled"] and data["card"]["demo"] and data["card"]["status"] is None
    r = web.post(f"/api/v1/pay/{req.token}/card", content_type="application/json")
    assert r.status_code == 200 and r.json()["card"]["status"] == "pending"
    r = web.post(f"/api/v1/pay/{req.token}/card/demo", {"approve": False}, content_type="application/json")
    assert r.json()["card"]["status"] == "failed" and "refusée" in r.json()["card"]["message"]
    web.post(f"/api/v1/pay/{req.token}/card", content_type="application/json")
    r = web.post(f"/api/v1/pay/{req.token}/card/demo", {"approve": True}, content_type="application/json")
    assert r.json()["status"] == "successful"
    p.refresh_from_db()
    assert p.status == "confirmed" and p.reference.startswith("carte:CARD-DEMO-")
    with pytest.raises(ValidationError):
        card.open_checkout(mm.by_token(req.token))            # already paid


def test_stripe_checkout_zero_decimal_and_read_back(w, link, monkeypatch):  # noqa: F811
    p, req = link
    monkeypatch.setenv("OMNI_STRIPE_SECRET_KEY", "sk_test_x")
    set_setting("payments_card", "provider", "stripe", actor=UserFactory(is_superuser=True), target_id=p.entity_id)
    opened = mock.Mock(status_code=200, json=lambda: {"id": "cs_1", "url": "https://checkout.stripe.com/c/cs_1"})
    with mock.patch("addons.payments_card.providers.requests.post", return_value=opened) as post:
        co = card.open_checkout(req)
    data = post.call_args.kwargs["data"]
    assert data["line_items[0][price_data][unit_amount]"] == 15002 and data["line_items[0][price_data][currency]"] == "xaf"  # noqa: E501
    assert co.redirect_url.startswith("https://checkout.stripe.com/")
    unpaid = mock.Mock(status_code=200, json=lambda: {"payment_status": "unpaid", "status": "open"})
    with mock.patch("addons.payments_card.providers.requests.get", return_value=unpaid):
        assert card.refresh(co).status == "pending"
    paid = mock.Mock(status_code=200, json=lambda: {"payment_status": "paid", "status": "complete"})
    with mock.patch("addons.payments_card.providers.requests.get", return_value=paid):
        Client().post("/api/v1/payments_card/callback/stripe", {"data": {"object": {"id": "cs_1"}}},
                      content_type="application/json")
    assert Payment.objects.get(pk=p.pk).status == "confirmed"


def test_cinetpay_multiple_of_five(w, link, monkeypatch):  # noqa: F811
    p, req = link
    monkeypatch.setenv("OMNI_CINETPAY_API_KEY", "k")
    monkeypatch.setenv("OMNI_CINETPAY_SITE_ID", "s")
    set_setting("payments_card", "provider", "cinetpay", actor=UserFactory(is_superuser=True), target_id=p.entity_id)
    ok = mock.Mock(status_code=201, content=b"1", json=lambda: {"data": {"payment_url": "https://checkout.cinetpay.com/x"}})
    with mock.patch("addons.payments_card.providers.requests.post", return_value=ok) as post:
        co = card.open_checkout(req)
    body = post.call_args.kwargs["json"]
    assert body["amount"] == 15005 and body["channels"] == "CREDIT_CARD" and co.ref.startswith("OMNI")
    refused = mock.Mock(status_code=200, content=b"1", json=lambda: {"data": {"status": "REFUSED"}})
    with mock.patch("addons.payments_card.providers.requests.post", return_value=refused):
        assert card.refresh(co).status == "failed"
    assert Payment.objects.get(pk=p.pk).status == "pending"


def test_disabled_or_unconfigured(w, link, monkeypatch):  # noqa: F811
    p, req = link
    boss = UserFactory(is_superuser=True)
    set_setting("payments_card", "enabled", False, actor=boss, target_id=p.entity_id)
    assert Client().get(f"/api/v1/pay/{req.token}").json()["card"] == {"enabled": False}
    assert Client().post(f"/api/v1/pay/{req.token}/card", content_type="application/json").status_code == 422
    set_setting("payments_card", "enabled", True, actor=boss, target_id=p.entity_id)
    set_setting("payments_card", "provider", "stripe", actor=boss, target_id=p.entity_id)
    monkeypatch.delenv("OMNI_STRIPE_SECRET_KEY", raising=False)
    assert Client().get(f"/api/v1/pay/{req.token}").json()["card"]["enabled"] is False
    assert not CardCheckout.objects.exists()
