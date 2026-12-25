"""Stripe Checkout (cards with 3-D Secure, SEPA / PAD debits). Webhook: Stripe-Signature (HMAC-SHA256)."""
from __future__ import annotations

import hashlib
import hmac
import json
import time

from . import Checkout, Gateway, GatewayError, Notice, SignatureError, minor_units, register

TOLERANCE = 300


@register
class StripeGateway(Gateway):
    code = "stripe"
    label = "Stripe"
    default_base_url = "https://api.stripe.com"
    credentials = ("secret_key", "webhook_secret")

    def _auth(self) -> dict:
        return {"Authorization": f"Bearer {self.secrets.get('secret_key', '')}"}

    def checkout(self, *, payment, customer_email, return_url, notify_url) -> Checkout:
        data = self._form("/v1/checkout/sessions", {
            "mode": "payment", "customer_email": customer_email, "client_reference_id": str(payment.id),
            "success_url": return_url, "cancel_url": return_url,
            "line_items[0][quantity]": "1",
            "line_items[0][price_data][currency]": payment.currency.lower(),
            "line_items[0][price_data][unit_amount]": str(minor_units(payment.amount, payment.currency)),
            "line_items[0][price_data][product_data][name]": f"Omni {payment.invoice.number}",
            "metadata[payment_id]": str(payment.id)}, self._auth())
        if not data.get("id") or not data.get("url"):
            raise GatewayError("Stripe did not return a checkout session")
        return Checkout(external_id=data["id"], redirect_url=data["url"])

    def parse_notification(self, *, headers, body) -> list[Notice]:
        secret = self.secrets.get("webhook_secret", "")
        parts = dict(p.split("=", 1) for p in headers.get("stripe-signature", "").split(",") if "=" in p)
        ts, sig = parts.get("t", ""), parts.get("v1", "")
        expected = hmac.new(secret.encode(), f"{ts}.".encode() + body, hashlib.sha256).hexdigest()
        if not secret or not sig or not hmac.compare_digest(expected, sig):
            raise SignatureError("bad Stripe signature")
        if not ts.isdigit() or abs(time.time() - int(ts)) > TOLERANCE:
            raise SignatureError("Stripe signature too old")
        event = json.loads(body)
        obj = event.get("data", {}).get("object", {})
        status = {"checkout.session.completed": "succeeded" if obj.get("payment_status") == "paid" else "pending",
                  "checkout.session.async_payment_succeeded": "succeeded",
                  "checkout.session.async_payment_failed": "failed",
                  "checkout.session.expired": "failed"}.get(event.get("type", ""))
        return [Notice(event["id"], obj.get("id", ""), status, event["type"])] if status else []

    def refund(self, *, payment, amount) -> str:
        session = self._request("GET", f"/v1/checkout/sessions/{payment.external_id}", headers=self._auth())
        data = self._form("/v1/refunds", {"payment_intent": session.get("payment_intent", ""),
                                          "amount": str(minor_units(amount, payment.currency))}, self._auth())
        return str(data.get("id", ""))

    def test(self) -> None:
        self._request("GET", "/v1/balance", headers=self._auth())
