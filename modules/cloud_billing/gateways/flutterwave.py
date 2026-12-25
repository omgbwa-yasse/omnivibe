"""Flutterwave Standard (cards, MTN MoMo, Orange Money, M-Pesa…). Webhook: `verif-hash` header equal to the
secret hash set in the Flutterwave dashboard; the transaction is then verified server-side."""
from __future__ import annotations

import hmac
import json

from . import Checkout, Gateway, GatewayError, Notice, SignatureError, register


@register
class FlutterwaveGateway(Gateway):
    code = "flutterwave"
    label = "Flutterwave"
    default_base_url = "https://api.flutterwave.com"
    credentials = ("secret_key", "webhook_hash")

    def _auth(self) -> dict:
        return {"Authorization": f"Bearer {self.secrets.get('secret_key', '')}"}

    def checkout(self, *, payment, customer_email, return_url, notify_url) -> Checkout:
        data = self._json("POST", "/v3/payments", {
            "tx_ref": str(payment.id), "amount": str(payment.amount), "currency": payment.currency,
            "redirect_url": return_url, "customer": {"email": customer_email},
            "customizations": {"title": "Omni", "description": payment.invoice.number}}, self._auth())
        link = (data.get("data") or {}).get("link")
        if data.get("status") != "success" or not link:
            raise GatewayError("Flutterwave did not return a payment link")
        return Checkout(external_id=str(payment.id), redirect_url=link)

    def parse_notification(self, *, headers, body) -> list[Notice]:
        expected = self.secrets.get("webhook_hash", "")
        if not expected or not hmac.compare_digest(expected, headers.get("verif-hash", "")):
            raise SignatureError("bad Flutterwave hash")
        event = json.loads(body)
        data = event.get("data") or {}
        status = self._verify(data.get("id"))                      # server-side truth
        return [Notice(f"{data.get('id')}:{status}", str(data.get("tx_ref", "")), status, event.get("event", ""))]

    def _verify(self, transaction_id) -> str:
        if not transaction_id:
            return "failed"
        data = self._request("GET", f"/v3/transactions/{transaction_id}/verify", headers=self._auth()).get("data") or {}
        return {"successful": "succeeded", "failed": "failed"}.get(str(data.get("status")), "pending")

    def confirm_return(self, *, payment, params) -> str | None:
        return self._verify(params.get("transaction_id")) if params.get("transaction_id") else None

    def test(self) -> None:
        self._request("GET", "/v3/banks/NG", headers=self._auth())
