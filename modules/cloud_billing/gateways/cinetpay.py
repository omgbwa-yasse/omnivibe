"""CinetPay (CEMAC / UEMOA mobile money: MTN, Orange, Moov, Wave; cards). The notification only says
"something happened": the status is always read from the /v2/payment/check API (server to server)."""
from __future__ import annotations

import json
import urllib.parse

from . import Checkout, Gateway, GatewayError, Notice, register


@register
class CinetPayGateway(Gateway):
    code = "cinetpay"
    label = "CinetPay"
    default_base_url = "https://api-checkout.cinetpay.com"
    credentials = ("api_key", "site_id")

    def _ids(self) -> dict:
        return {"apikey": self.secrets.get("api_key", ""), "site_id": self.secrets.get("site_id", "")}

    def checkout(self, *, payment, customer_email, return_url, notify_url) -> Checkout:
        transaction_id = str(payment.id).replace("-", "")[:25]
        data = self._json("POST", "/v2/payment", {
            **self._ids(), "transaction_id": transaction_id, "amount": int(payment.amount),
            "currency": payment.currency, "description": f"Omni {payment.invoice.number}",
            "notify_url": notify_url, "return_url": return_url, "channels": "ALL", "customer_email": customer_email})
        url = (data.get("data") or {}).get("payment_url")
        if str(data.get("code")) != "201" or not url:
            raise GatewayError(f"CinetPay refused the payment: {data.get('message', '')}")
        return Checkout(external_id=transaction_id, redirect_url=url)

    def check(self, transaction_id: str) -> str:
        data = self._json("POST", "/v2/payment/check", {**self._ids(), "transaction_id": transaction_id})
        status = str((data.get("data") or {}).get("status", ""))
        return {"ACCEPTED": "succeeded", "REFUSED": "failed"}.get(status, "pending")

    def parse_notification(self, *, headers, body) -> list[Notice]:
        try:
            fields = json.loads(body)
        except ValueError:
            fields = dict(urllib.parse.parse_qsl(body.decode("utf-8", "replace")))
        transaction_id = str(fields.get("cpm_trans_id", ""))
        if not transaction_id:
            return []
        status = self.check(transaction_id)
        return [Notice(f"{transaction_id}:{status}", transaction_id, status, "notification")]

    def confirm_return(self, *, payment, params) -> str | None:
        return self.check(payment.external_id)
