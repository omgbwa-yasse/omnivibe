"""Card providers: they host the card form; Omni opens a checkout and reads its state back.

- demo: no money moves; the payment page shows « Carte acceptée » / « Carte refusée ».
- cinetpay: CinetPay checkout v2, channel CREDIT_CARD (Visa, Mastercard; XAF and XOF, amount multiple of 5).
- stripe: Stripe Checkout Sessions (XAF and XOF are zero-decimal currencies).
Written from their public documentation; to be tried in test mode with the merchant's keys before production.
"""
from __future__ import annotations

import uuid
from decimal import Decimal

import requests

from addons.connectors.services import Provider, ProviderError, env

TIMEOUT = 20
ZERO_DECIMAL = {"XAF", "XOF", "JPY", "KRW", "GNF", "RWF", "KMF", "MGA", "DJF", "VND", "XPF", "BIF", "CLP", "UGX"}


class Demo(Provider):
    code, label, demo = "demo", "Démonstration", True

    def open(self, req, *, return_url: str, notify_url: str) -> tuple[str, str]:
        return f"CARD-DEMO-{uuid.uuid4().hex[:8].upper()}", ""

    def state(self, co) -> tuple[str, str]:
        if co.demo_answer == "ok":
            return "paid", ""
        if co.demo_answer == "ko":
            return "failed", "Carte refusée par la banque (démonstration)."
        return "pending", ""


class CinetPay(Provider):
    code, label, env = "cinetpay", "CinetPay (carte bancaire)", ("OMNI_CINETPAY_API_KEY", "OMNI_CINETPAY_SITE_ID")
    base = "https://api-checkout.cinetpay.com/v2"

    def open(self, req, *, return_url: str, notify_url: str) -> tuple[str, str]:
        p = req.payment
        amount = int(Decimal(p.amount))
        if p.currency in ("XAF", "XOF") and amount % 5:
            amount += 5 - amount % 5          # CinetPay asks for a multiple of 5
        tx = f"OMNI{p.pk}{uuid.uuid4().hex[:8].upper()}"
        r = requests.post(f"{self.base}/payment", timeout=TIMEOUT, json={
            "apikey": env("OMNI_CINETPAY_API_KEY"), "site_id": env("OMNI_CINETPAY_SITE_ID"), "transaction_id": tx,
            "amount": amount, "currency": p.currency, "description": (p.label or "Paiement")[:100],
            "channels": "CREDIT_CARD", "return_url": return_url, "notify_url": notify_url, "lang": "fr"})
        d = r.json() if r.content else {}
        url = (d.get("data") or {}).get("payment_url")
        if r.status_code >= 400 or not url:
            raise ProviderError(f"CinetPay a refusé l'ouverture du paiement ({d.get('message') or r.status_code}).")
        return tx, url

    def state(self, co) -> tuple[str, str]:
        r = requests.post(f"{self.base}/payment/check", timeout=TIMEOUT, json={
            "apikey": env("OMNI_CINETPAY_API_KEY"), "site_id": env("OMNI_CINETPAY_SITE_ID"), "transaction_id": co.ref})
        d = (r.json() if r.content else {}).get("data") or {}
        st = d.get("status", "")
        if st == "ACCEPTED":
            return "paid", ""
        if st in ("REFUSED", "CANCELED"):
            return "failed", "Paiement refusé." if st == "REFUSED" else "Paiement abandonné."
        return "pending", ""

    def ping(self, entity_id: int) -> str:
        r = requests.post(f"{self.base}/payment/check", timeout=TIMEOUT, json={
            "apikey": env("OMNI_CINETPAY_API_KEY"), "site_id": env("OMNI_CINETPAY_SITE_ID"), "transaction_id": "ping"})
        return f"CinetPay répond (HTTP {r.status_code})."


class Stripe(Provider):
    code, label, env = "stripe", "Stripe (carte bancaire)", ("OMNI_STRIPE_SECRET_KEY",)
    base = "https://api.stripe.com/v1"

    def _auth(self):
        return (env("OMNI_STRIPE_SECRET_KEY"), "")

    def open(self, req, *, return_url: str, notify_url: str) -> tuple[str, str]:
        p = req.payment
        cur = p.currency.upper()
        unit = int(Decimal(p.amount) * (1 if cur in ZERO_DECIMAL else 100))
        r = requests.post(f"{self.base}/checkout/sessions", auth=self._auth(), timeout=TIMEOUT, data={
            "mode": "payment", "success_url": return_url, "cancel_url": return_url,
            "client_reference_id": str(req.token), "line_items[0][quantity]": 1,
            "line_items[0][price_data][currency]": cur.lower(), "line_items[0][price_data][unit_amount]": unit,
            "line_items[0][price_data][product_data][name]": (p.label or p.number or "Paiement")[:120]})
        if r.status_code >= 400:
            raise ProviderError(f"Stripe a refusé l'ouverture du paiement ({r.status_code}).")
        d = r.json()
        return d["id"], d["url"]

    def state(self, co) -> tuple[str, str]:
        r = requests.get(f"{self.base}/checkout/sessions/{co.ref}", auth=self._auth(), timeout=TIMEOUT)
        if r.status_code >= 400:
            raise ProviderError(f"Stripe a répondu {r.status_code}.")
        d = r.json()
        if d.get("payment_status") == "paid":
            return "paid", ""
        if d.get("status") == "expired":
            return "failed", "Paiement abandonné."
        return "pending", ""

    def ping(self, entity_id: int) -> str:
        r = requests.get(f"{self.base}/balance", auth=self._auth(), timeout=TIMEOUT)
        if r.status_code >= 400:
            raise ProviderError(f"Stripe refuse cette clé ({r.status_code}).")
        return "Stripe accepte cette clé."


PROVIDERS = {"demo": Demo(), "cinetpay": CinetPay(), "stripe": Stripe()}
