"""PayPal Orders v2: order created, customer approves on PayPal, Omni captures server-side on return.
Webhooks are verified by the PayPal API (verify-webhook-signature)."""
from __future__ import annotations

import json

from . import Checkout, Gateway, GatewayError, Notice, SignatureError, register


@register
class PayPalGateway(Gateway):
    code = "paypal"
    label = "PayPal"
    default_base_url = "https://api-m.sandbox.paypal.com"
    credentials = ("client_id", "client_secret", "webhook_id")

    def __init__(self, **kw):
        super().__init__(**kw)
        if not self.options.get("base_url") and not self.test_mode:
            self.base_url = "https://api-m.paypal.com"

    def _token(self) -> dict:
        data = self._form("/v1/oauth2/token", {"grant_type": "client_credentials"},
                          {"Authorization": self._basic(self.secrets.get("client_id", ""),
                                                        self.secrets.get("client_secret", ""))})
        if not data.get("access_token"):
            raise GatewayError("PayPal authentication failed")
        return {"Authorization": f"Bearer {data['access_token']}"}

    def checkout(self, *, payment, customer_email, return_url, notify_url) -> Checkout:
        data = self._json("POST", "/v2/checkout/orders", {
            "intent": "CAPTURE",
            "purchase_units": [{"reference_id": str(payment.id), "description": f"Omni {payment.invoice.number}",
                                "amount": {"currency_code": payment.currency, "value": f"{payment.amount:.2f}"}}],
            "application_context": {"return_url": return_url, "cancel_url": return_url}}, self._token())
        links = data.get("links", [])
        approve = next((link["href"] for link in links if link.get("rel") in {"approve", "payer-action"}), "")
        if not data.get("id") or not approve:
            raise GatewayError("PayPal did not return an approval link")
        return Checkout(external_id=data["id"], redirect_url=approve)

    def confirm_return(self, *, payment, params) -> str | None:
        data = self._json("POST", f"/v2/checkout/orders/{payment.external_id}/capture", {}, self._token())
        return {"COMPLETED": "succeeded", "DECLINED": "failed"}.get(str(data.get("status")), "pending")

    def parse_notification(self, *, headers, body) -> list[Notice]:
        event = json.loads(body)
        check = self._json("POST", "/v1/notifications/verify-webhook-signature", {
            "auth_algo": headers.get("paypal-auth-algo", ""), "cert_url": headers.get("paypal-cert-url", ""),
            "transmission_id": headers.get("paypal-transmission-id", ""),
            "transmission_sig": headers.get("paypal-transmission-sig", ""),
            "transmission_time": headers.get("paypal-transmission-time", ""),
            "webhook_id": self.secrets.get("webhook_id", ""), "webhook_event": event}, self._token())
        if check.get("verification_status") != "SUCCESS":
            raise SignatureError("bad PayPal signature")
        resource = event.get("resource") or {}
        related = (resource.get("supplementary_data") or {}).get("related_ids", {})
        order_id = related.get("order_id") or resource.get("id", "")
        status = {"PAYMENT.CAPTURE.COMPLETED": "succeeded", "PAYMENT.CAPTURE.DENIED": "failed",
                  "PAYMENT.CAPTURE.REFUNDED": "refunded"}.get(event.get("event_type", ""))
        return [Notice(event.get("id", ""), order_id, status, event.get("event_type", ""))] if status else []

    def test(self) -> None:
        self._token()
