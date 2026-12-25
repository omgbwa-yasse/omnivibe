"""Module 124 — catalogue, trial, invoices (seats, modules, usage, coupon, tax, numbering), pro rata,
5 gateways (signatures and server checks against a local HTTP server), idempotence, refunds, dunning,
suspension and read only, rights, API."""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
import threading
import time
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework.test import APIClient

from modules.cloud_billing import services as svc
from modules.cloud_billing.gateways import SignatureError, minor_units
from modules.cloud_billing.models import (
    BillableItem,
    BillingAccount,
    Coupon,
    Invoice,
    Payment,
    PaymentEvent,
    Price,
    Subscription,
    UsageEntry,
)
from omni.core.permissions import PermissionDenied
from omni.events import bus
from omni.testing import EntityFactory, PositionFactory, UnitFactory, UserFactory, holder

TODAY = dt.date(2026, 11, 1)


@pytest.fixture
def org(db, settings):
    svc.install_defaults()
    entity = EntityFactory(name="Mairie", country="CM", currency="XAF")
    admin = holder(PositionFactory(unit=UnitFactory(entity=entity)), svc.MANAGE)
    clerk = holder(PositionFactory(unit=UnitFactory(entity=entity)))
    operator = UserFactory(is_superuser=True)
    account = svc.open_account(actor=admin, organisation=entity.organisation, legal_name="Commune de Douala 1er",
                               country="cm", currency="xaf", email="finances@example.cm")
    return type("Org", (), dict(entity=entity, admin=admin, clerk=clerk, operator=operator, account=account))


def active(org, plan="business", seats=3, **kw):
    """A paid subscription (the trial is used up by a previous subscription)."""
    old = Subscription.objects.create(account=org.account, plan_id=1, status="cancelled", seats=1,
                                      current_period_start=TODAY, current_period_end=TODAY)
    sub = svc.subscribe(actor=org.admin, account=org.account, plan_code=plan, seats=seats, today=TODAY, **kw)
    old.delete()
    return sub


@pytest.mark.django_db
def test_defaults_are_idempotent():
    svc.install_defaults()
    again = svc.install_defaults()
    assert again == {"plans": 0, "items": 0, "prices": 0, "taxes": 0}


def test_a01_account_rules(org):
    assert org.account.country == "CM" and org.account.currency == "XAF"
    with pytest.raises(PermissionDenied):
        svc.open_account(actor=org.clerk, organisation=org.entity.organisation, legal_name="x", country="CM",
                         currency="XAF", email="a@b.c")
    with pytest.raises(ValidationError):
        svc.open_account(actor=org.admin, organisation=org.entity.organisation, legal_name="", country="C",
                         currency="XA", email="a@b.c")


def test_a02_trial_then_renewal_issues_the_first_invoice(org):
    sub = svc.subscribe(actor=org.admin, account=org.account, plan_code="essential", seats=4, today=TODAY)
    assert sub.status == "trialing" and sub.trial_ends_at == TODAY + dt.timedelta(days=30)
    assert not Invoice.objects.exists()
    with pytest.raises(ValidationError):
        svc.subscribe(actor=org.admin, account=org.account, plan_code="business", today=TODAY)
    assert svc.renew_due(today=sub.current_period_end) == 1
    sub.refresh_from_db()
    inv = Invoice.objects.get()
    assert sub.status == "active" and inv.subtotal == Decimal("20000") and inv.tax == Decimal("3850")
    assert inv.total == Decimal("23850") and inv.number.endswith("-000001")


def test_a06_invoice_with_modules_usage_coupon_and_tax(org):
    Coupon.objects.create(code="lancement", percent_off=Decimal("10"), duration_months=3)
    mod = BillableItem.objects.create(code="mod-archives", name="Archivage avancé", kind="module", module="archives")
    Price.objects.create(item=mod, country="CM", currency="XAF", period="month", amount=Decimal("15000"))
    UsageEntry.objects.create(account=org.account, metric="ai_tokens", quantity=Decimal("650"), occurred_on=TODAY)
    sub = active(org, seats=3, coupon_code="lancement")
    svc.set_item(actor=org.admin, subscription=sub, item_code="mod-archives", quantity=1)
    first = Invoice.objects.get()                                        # issued at subscription
    assert first.subtotal == Decimal("31500") and first.discount == Decimal("3150")   # 3 seats + 150 × 10 usage
    nxt = svc.renew_due(today=sub.current_period_end)
    assert nxt == 1
    inv = Invoice.objects.order_by("-number").first()
    descriptions = [line.description for line in inv.lines.all()]
    assert any("Archivage avancé" in d for d in descriptions)
    # usage was in the first period: not billed again in the second
    assert not any("Assistant IA" in d for d in descriptions)
    assert inv.subtotal == Decimal("45000") and inv.discount == Decimal("4500")
    assert inv.tax == svc.money((Decimal("45000") - Decimal("4500")) * Decimal("19.25") / 100, "XAF")


def test_usage_overage_and_ai_metering(org):
    sub = active(org, seats=1)
    for _ in range(3):
        bus.publish("ai.usage_recorded", {"entity_id": org.entity.pk, "input_tokens": 150_000, "output_tokens": 50_000})
    assert UsageEntry.objects.filter(metric="ai_tokens").count() == 3
    UsageEntry.objects.update(occurred_on=sub.current_period_start)
    Invoice.objects.all().delete()
    inv = svc.issue_invoice(subscription=sub, period_start=sub.current_period_start, period_end=sub.current_period_end)
    usage = [line for line in inv.lines.all() if "Assistant IA" in line.description][0]
    assert usage.quantity == Decimal("100.0000") and usage.amount == Decimal("1000")    # 600 used − 500 included
    with pytest.raises(ValidationError):
        svc.issue_invoice(subscription=sub, period_start=sub.current_period_start, period_end=sub.current_period_end)


def test_rg06_upgrade_pro_rata(org):
    sub = active(org, plan="essential", seats=2)
    half = sub.current_period_start + (sub.current_period_end - sub.current_period_start) / 2
    adj = svc.change_plan(actor=org.admin, subscription=sub, plan_code="business", today=half)
    assert adj is not None and adj.lines.get().amount == Decimal("5000")          # (20 000 − 10 000) × 15/30
    assert svc.change_plan(actor=org.admin, subscription=sub, plan_code="essential", today=half) is None   # downgrade


def test_rg03_gapless_numbers_and_credit_notes(org):
    active(org)
    inv = Invoice.objects.get()
    with pytest.raises(PermissionDenied):
        svc.credit_note(actor=org.admin, invoice=inv, amount=Decimal("1"), reason="x")
    note = svc.credit_note(actor=org.operator, invoice=inv, amount=inv.total, reason="Erreur de sièges")
    inv.refresh_from_db()
    assert note.number.startswith("AV-") and inv.status == "void"
    with pytest.raises(ValidationError):
        svc.credit_note(actor=org.operator, invoice=inv, amount=Decimal("1"), reason="trop")


# ---- gateways against a local HTTP server --------------------------------------------------------

class Provider(BaseHTTPRequestHandler):
    calls: list = []
    routes: dict = {}

    def _answer(self):
        length = int(self.headers.get("Content-Length") or 0)
        Provider.calls.append((self.command, self.path, self.rfile.read(length) if length else b""))
        key = next((k for k in Provider.routes if self.path.startswith(k)), None)
        body = json.dumps(Provider.routes.get(key, {})).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    do_GET = do_POST = _answer  # noqa: N815

    def log_message(self, *a):
        pass


@pytest.fixture
def provider():
    Provider.calls, Provider.routes = [], {}
    httpd = HTTPServer(("127.0.0.1", 0), Provider)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()


def gateway(org, code, url, **secrets):
    return svc.save_gateway(actor=org.operator, gateway=code, name=code, secrets=secrets,
                            options={"base_url": url}, is_active=True)


def test_stripe_checkout_and_signed_webhook(org, provider):
    gw = gateway(org, "stripe", provider, secret_key="sk_test", webhook_secret="whsec")
    active(org)
    inv = Invoice.objects.get()
    Provider.routes = {"/v1/checkout/sessions": {"id": "cs_1", "url": "https://checkout.stripe.com/cs_1"}}
    payment = svc.start_payment(actor=org.admin, invoice=inv, gateway_account_id=gw.pk)
    assert payment.checkout_url.endswith("cs_1") and payment.external_id == "cs_1"
    sent = Provider.calls[0][2].decode()
    assert f"unit_amount%5D={minor_units(inv.total, 'XAF')}" in sent                 # XAF: zero-decimal
    body = json.dumps({"id": "evt_1", "type": "checkout.session.completed",
                       "data": {"object": {"id": "cs_1", "payment_status": "paid"}}}).encode()
    ts = str(int(time.time()))
    sig = hmac.new(b"whsec", ts.encode() + b"." + body, hashlib.sha256).hexdigest()
    with pytest.raises(SignatureError):
        svc.handle_notification(gateway="stripe", headers={"stripe-signature": f"t={ts},v1=bad"}, body=body)
    assert svc.handle_notification(gateway="stripe", headers={"stripe-signature": f"t={ts},v1={sig}"}, body=body) == 1
    assert svc.handle_notification(gateway="stripe", headers={"stripe-signature": f"t={ts},v1={sig}"}, body=body) == 0
    inv.refresh_from_db()
    assert inv.status == "paid" and PaymentEvent.objects.count() == 1


def test_browser_return_alone_never_pays(org, provider):
    gw = gateway(org, "stripe", provider, secret_key="sk", webhook_secret="w")
    active(org)
    Provider.routes = {"/v1/checkout/sessions": {"id": "cs_2", "url": "https://x/cs_2"}}
    payment = svc.start_payment(actor=org.admin, invoice=Invoice.objects.get(), gateway_account_id=gw.pk)
    svc.confirm_return(actor=org.admin, payment=payment, params={"status": "paid"})
    payment.refresh_from_db()
    assert payment.status == "pending" and Invoice.objects.get().status == "open"


def test_flutterwave_hash_and_server_verification(org, provider):
    gw = gateway(org, "flutterwave", provider, secret_key="FLWSECK", webhook_hash="h4sh")
    active(org)
    Provider.routes = {"/v3/payments": {"status": "success", "data": {"link": "https://flw/pay"}},
                       "/v3/transactions/77/verify": {"data": {"status": "successful"}}}
    payment = svc.start_payment(actor=org.admin, invoice=Invoice.objects.get(), gateway_account_id=gw.pk)
    body = json.dumps({"event": "charge.completed", "data": {"id": 77, "tx_ref": str(payment.pk)}}).encode()
    with pytest.raises(SignatureError):
        svc.handle_notification(gateway="flutterwave", headers={"verif-hash": "wrong"}, body=body)
    assert svc.handle_notification(gateway="flutterwave", headers={"verif-hash": "h4sh"}, body=body) == 1
    assert Invoice.objects.get().status == "paid"
    assert any(path == "/v3/transactions/77/verify" for _m, path, _b in Provider.calls)


def test_cinetpay_status_always_checked_server_side(org, provider):
    gw = gateway(org, "cinetpay", provider, api_key="key", site_id="123")
    active(org)
    Provider.routes = {"/v2/payment/check": {"data": {"status": "REFUSED"}},
                       "/v2/payment": {"code": "201", "data": {"payment_url": "https://cinetpay/pay"}}}
    payment = svc.start_payment(actor=org.admin, invoice=Invoice.objects.get(), gateway_account_id=gw.pk)
    forged = f"cpm_trans_id={payment.external_id}&cpm_result=00".encode()           # claims success
    svc.handle_notification(gateway="cinetpay", headers={}, body=forged)
    payment.refresh_from_db()
    assert payment.status == "failed"                                                # the API said REFUSED
    Provider.routes["/v2/payment/check"] = {"data": {"status": "ACCEPTED"}}
    second = svc.start_payment(actor=org.admin, invoice=Invoice.objects.get(), gateway_account_id=gw.pk)
    assert svc.confirm_return(actor=org.admin, payment=second, params={}).status == "succeeded"
    assert Invoice.objects.get().status == "paid"


def test_paypal_capture_and_verified_webhook(org, provider):
    gw = gateway(org, "paypal", provider, client_id="id", client_secret="s", webhook_id="wh")
    active(org)
    Provider.routes = {"/v1/oauth2/token": {"access_token": "tok"},
                       "/v2/checkout/orders/ORD1/capture": {"status": "COMPLETED"},
                       "/v2/checkout/orders": {"id": "ORD1", "links": [{"rel": "approve", "href": "https://pp/ok"}]},
                       "/v1/notifications/verify-webhook-signature": {"verification_status": "FAILURE"}}
    payment = svc.start_payment(actor=org.admin, invoice=Invoice.objects.get(), gateway_account_id=gw.pk)
    assert payment.checkout_url == "https://pp/ok"
    event = json.dumps({"id": "WH-1", "event_type": "PAYMENT.CAPTURE.COMPLETED", "resource": {"id": "ORD1"}}).encode()
    with pytest.raises(SignatureError):
        svc.handle_notification(gateway="paypal", headers={}, body=event)
    assert svc.confirm_return(actor=org.admin, payment=payment, params={}).status == "succeeded"


def test_transfer_instructions_and_manual_recording(org):
    gw = svc.save_gateway(actor=org.operator, gateway="transfer", name="Virement", is_active=True,
                          options={"instructions": "RIB CM21 10005 00001 0123456789 12"})
    active(org)
    inv = Invoice.objects.get()
    p = svc.start_payment(actor=org.admin, invoice=inv, gateway_account_id=gw.pk)
    assert inv.number in p.instructions and "RIB" in p.instructions and p.status == "pending"
    with pytest.raises(PermissionDenied):
        svc.record_transfer(actor=org.admin, invoice=inv, reference="VIR-1")
    svc.record_transfer(actor=org.operator, invoice=inv, reference="VIR-1")
    assert Invoice.objects.get().status == "paid"
    paid = Payment.objects.get(external_id="VIR-1")
    note = svc.refund(actor=org.operator, payment=paid, amount=paid.amount, reason="Doublon")
    paid.refresh_from_db()
    assert paid.status == "refunded" and note.amount == paid.amount


def test_gateway_offer_rules(org):
    svc.save_gateway(actor=org.operator, gateway="stripe", name="Stripe CA", secrets={"secret_key": "k",
                     "webhook_secret": "w"}, countries=["CA"], is_active=True)
    svc.save_gateway(actor=org.operator, gateway="transfer", name="Virement", is_active=True)
    assert [g.gateway for g in svc.available_gateways(org.account)] == ["transfer"]
    with pytest.raises(ValidationError):
        svc.save_gateway(actor=org.operator, gateway="paypal", name="PP", secrets={}, is_active=True)
    with pytest.raises(PermissionDenied):
        svc.save_gateway(actor=org.admin, gateway="transfer", name="x")


# ---- dunning, suspension, read only --------------------------------------------------------------

def test_a13_dunning_suspension_read_only_and_reactivation(org, settings):
    sub = active(org)
    inv = Invoice.objects.get()
    due = inv.due_on
    assert svc.dunning_run(today=due + dt.timedelta(days=3))["reminded"] == 1
    sub.refresh_from_db()
    assert sub.status == "past_due"
    assert svc.dunning_run(today=due + dt.timedelta(days=4))["reminded"] == 0           # same level: no repeat
    assert svc.dunning_run(today=due + dt.timedelta(days=21))["suspended"] == 1
    sub.refresh_from_db()
    assert sub.status == "suspended" and svc.is_read_only(org.admin)

    settings.OMNI_EDITION = "cloud"
    c = APIClient()
    c.force_authenticate(org.admin)
    assert c.post("/api/v1/tasks", {"entity_id": org.entity.pk, "title": "x"}, format="json").status_code == 403
    assert c.get(f"/api/v1/billing/account?organisation={org.entity.organisation_id}").status_code == 200

    svc.record_transfer(actor=org.operator, invoice=inv, reference="VIR-9")
    sub.refresh_from_db()
    assert sub.status == "active" and not svc.is_read_only(org.admin)
    assert svc.dunning_run(today=due + dt.timedelta(days=95))["cancelled"] == 0          # paid: nothing


# ---- API -----------------------------------------------------------------------------------------

def test_api_portal_and_operator(org, provider):
    c = APIClient()
    c.force_authenticate(org.admin)
    oid = org.entity.organisation_id
    r = c.get(f"/api/v1/billing/account?organisation={oid}").json()
    assert r["account"]["currency"] == "XAF" and {p["code"] for p in r["plans"]} >= {"essential", "business"}
    assert next(p for p in r["plans"] if p["code"] == "business")["prices"]["month"] == "10000.00"
    r = c.post("/api/v1/billing/subscription", {"organisation": oid, "plan": "essential", "seats": 2},
               format="json").json()
    assert r["subscription"]["status"] == "trialing"
    assert APIClient().get(f"/api/v1/billing/account?organisation={oid}").status_code in (401, 403)
    clerk = APIClient()
    clerk.force_authenticate(org.clerk)
    assert clerk.get(f"/api/v1/billing/account?organisation={oid}").status_code == 403
    assert c.get("/api/v1/billing/operator/overview").status_code == 403
    op = APIClient()
    op.force_authenticate(org.operator)
    g = op.post("/api/v1/billing/operator/gateways", {"gateway": "transfer", "name": "Virement", "is_active": True},
                format="json").json()
    assert {a["code"] for a in g["available"]} == {"stripe", "flutterwave", "cinetpay", "paypal", "transfer"}
    assert len(op.get("/api/v1/billing/operator/overview").json()["accounts"]) == 1
    sub = Subscription.objects.get()
    Subscription.objects.filter(pk=sub.pk).update(current_period_end=timezone.localdate())
    assert op.post("/api/v1/billing/operator/actions", {"action": "run"}, format="json").json()["renewed"] == 1
    inv = Invoice.objects.get()
    pdf = c.get(f"/api/v1/billing/invoices/{inv.pk}/pdf")
    assert pdf.status_code == 200 and inv.number.encode() in pdf.content
    pay = c.post(f"/api/v1/billing/invoices/{inv.pk}/pay", {"gateway": g["accounts"][0]["id"]}, format="json")
    assert pay.status_code == 201 and inv.number in pay.json()["instructions"]
    hook = APIClient().post("/api/v1/billing/webhooks/stripe", b"{}", content_type="application/json")
    assert hook.status_code == 400
    assert BillingAccount.objects.count() == 1


def test_cancel_items_coupons_and_quote_rules(org):
    with pytest.raises(ValidationError):
        svc.subscribe(actor=org.admin, account=org.account, plan_code="institution", today=TODAY)   # on quote
    with pytest.raises(ValidationError):
        svc.subscribe(actor=org.admin, account=org.account, plan_code="business", coupon_code="nope", today=TODAY)
    with pytest.raises(ValidationError):
        svc.subscribe(actor=org.admin, account=org.account, plan_code="business", seats=0, today=TODAY)
    sub = active(org)
    with pytest.raises(ValidationError):
        svc.set_item(actor=org.admin, subscription=sub, item_code="nope", quantity=1)
    mod = BillableItem.objects.create(code="mod-x", name="X", kind="module")
    svc.set_item(actor=org.admin, subscription=sub, item_code="mod-x", quantity=2)
    svc.set_item(actor=org.admin, subscription=sub, item_code="mod-x", quantity=0)
    assert not sub.items.exists() and mod.pk
    with pytest.raises(ValidationError):
        svc.change_plan(actor=org.admin, subscription=sub, seats=0)
    with pytest.raises(ValidationError):
        svc.change_plan(actor=org.admin, subscription=sub, plan_code="institution")
    with pytest.raises(PermissionDenied):
        svc.cancel(actor=org.clerk, subscription=sub)
    svc.cancel(actor=org.admin, subscription=sub)
    svc.renew_due(today=sub.current_period_end)
    sub.refresh_from_db()
    assert sub.status == "cancelled" and Invoice.objects.count() == 1
    with pytest.raises(ValidationError):
        svc.open_account(actor=org.admin, organisation=org.entity.organisation, legal_name="x", country="CM",
                         currency="EUR", email="a@b.c")                                  # RG02


def test_stripe_refund_and_provider_refusal(org, provider):
    gw = gateway(org, "stripe", provider, secret_key="sk", webhook_secret="w")
    active(org)
    inv = Invoice.objects.get()
    Provider.routes = {}                                                                 # no session returned
    refused = svc.start_payment(actor=org.admin, invoice=inv, gateway_account_id=gw.pk)
    assert refused.status == "failed" and "checkout session" in refused.error
    Provider.routes = {"/v1/checkout/sessions/cs_9": {"payment_intent": "pi_9"},
                       "/v1/checkout/sessions": {"id": "cs_9", "url": "https://x/cs_9"},
                       "/v1/refunds": {"id": "re_1"}}
    payment = svc.start_payment(actor=org.admin, invoice=inv, gateway_account_id=gw.pk)
    payment = svc.apply_status(payment, "succeeded")
    with pytest.raises(ValidationError):
        svc.refund(actor=org.operator, payment=payment, amount=payment.amount + 1, reason="x")
    svc.refund(actor=org.operator, payment=payment, amount=Decimal("1000"), reason="Geste commercial")
    payment.refresh_from_db()
    assert payment.status == "succeeded"                                                 # partial refund
    assert any(path == "/v1/refunds" for _m, path, _b in Provider.calls)
    with pytest.raises(ValidationError):
        svc.start_payment(actor=org.admin, invoice=Invoice.objects.get(), gateway_account_id=gw.pk)   # paid
    assert svc.test_gateway(actor=org.operator, account=gw) == ""
