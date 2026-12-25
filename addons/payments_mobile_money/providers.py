"""Mobile money operators. Each provider starts a payment and reads its status; a callback only tells us to look
again (its content is never trusted). Keys come from the environment of the server.

- demo: no money moves; the payment page shows « Valider » / « Refuser » to play the customer's phone.
- mtn_momo: MTN MoMo Collection API (request-to-pay).
- orange_money: Orange Money Web Payment (the customer is sent to Orange's page).
- wave: Wave Checkout sessions (the customer is sent to Wave's page).
The real operators were written from their public API documentation and must be tried in their sandbox with
the merchant's own keys before production.
"""
from __future__ import annotations

import os
import uuid
from dataclasses import dataclass

import requests

TIMEOUT = 20


@dataclass
class Started:
    ref: str
    redirect_url: str = ""         # operators with their own payment page


@dataclass
class State:
    status: str                    # "sent" (still waiting), "successful" or "failed"
    message: str = ""


class ProviderError(Exception):
    pass


def _env(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        raise ProviderError(f"Clé manquante dans l'environnement du serveur : {name}.")
    return value


class Demo:
    """No money moves. The page's « Valider » / « Refuser » buttons play the phone: the answer is written on the
    request itself (`message` = "demo:ok" or "demo:ko"), so it holds across server processes."""
    code, label, operators = "demo", "Démonstration", ("mtn", "orange", "wave")

    def start(self, req, *, sandbox: bool, return_url: str) -> Started:
        return Started(f"DEMO-{uuid.uuid4().hex[:10].upper()}")

    def status(self, req, *, sandbox: bool) -> State:
        if req.message == "demo:ok":
            return State("successful")
        if req.message == "demo:ko":
            return State("failed", "Refusé sur le téléphone (démonstration).")
        return State("sent")


class MtnMomo:
    code, label, operators = "mtn_momo", "MTN MoMo", ("mtn",)

    def _base(self, sandbox: bool) -> str:
        return "https://sandbox.momodeveloper.mtn.com" if sandbox else "https://proxy.momoapi.mtn.com"

    def _headers(self, sandbox: bool) -> dict:
        sub = _env("OMNI_MTN_MOMO_SUBSCRIPTION")
        r = requests.post(f"{self._base(sandbox)}/collection/token/", timeout=TIMEOUT,
                          auth=(_env("OMNI_MTN_MOMO_USER"), _env("OMNI_MTN_MOMO_KEY")),
                          headers={"Ocp-Apim-Subscription-Key": sub})
        r.raise_for_status()
        return {"Authorization": f"Bearer {r.json()['access_token']}", "Ocp-Apim-Subscription-Key": sub,
                "X-Target-Environment": "sandbox" if sandbox else "mtncameroon"}

    def start(self, req, *, sandbox: bool, return_url: str) -> Started:
        ref = str(uuid.uuid4())
        body = {"amount": str(req.payment.amount), "currency": "EUR" if sandbox else req.payment.currency,
                "externalId": req.payment.number or str(req.payment.pk), "payer": {"partyIdType": "MSISDN",
                "partyId": req.phone.lstrip("+")}, "payerMessage": req.payment.label[:160] or "Paiement",
                "payeeNote": req.payment.number or ""}
        r = requests.post(f"{self._base(sandbox)}/collection/v1_0/requesttopay", json=body, timeout=TIMEOUT,
                          headers={**self._headers(sandbox), "X-Reference-Id": ref})
        if r.status_code != 202:
            raise ProviderError(f"MTN MoMo a refusé la demande ({r.status_code}).")
        return Started(ref)

    def status(self, req, *, sandbox: bool) -> State:
        r = requests.get(f"{self._base(sandbox)}/collection/v1_0/requesttopay/{req.provider_ref}",
                         headers=self._headers(sandbox), timeout=TIMEOUT)
        r.raise_for_status()
        s = r.json().get("status", "PENDING")
        return State({"SUCCESSFUL": "successful", "FAILED": "failed"}.get(s, "sent"), r.json().get("reason", ""))


class OrangeMoney:
    code, label, operators = "orange_money", "Orange Money", ("orange",)

    def _token(self) -> str:
        r = requests.post("https://api.orange.com/oauth/v3/token", data={"grant_type": "client_credentials"},
                          auth=(_env("OMNI_ORANGE_MONEY_CLIENT_ID"), _env("OMNI_ORANGE_MONEY_CLIENT_SECRET")),
                          timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()["access_token"]

    def _base(self, sandbox: bool) -> str:
        return "https://api.orange.com/orange-money-webpay/" + ("dev/v1" if sandbox else "cm/v1")

    def start(self, req, *, sandbox: bool, return_url: str) -> Started:
        order = f"OMNI-{req.pk}-{uuid.uuid4().hex[:6]}"
        body = {"merchant_key": _env("OMNI_ORANGE_MONEY_MERCHANT_KEY"), "currency": "OUV" if sandbox else "XAF",
                "order_id": order, "amount": int(req.payment.amount), "return_url": return_url,
                "cancel_url": return_url, "notif_url": _callback("orange_money"), "lang": "fr",
                "reference": req.payment.number or order}
        r = requests.post(f"{self._base(sandbox)}/webpayment", json=body, timeout=TIMEOUT,
                          headers={"Authorization": f"Bearer {self._token()}"})
        if r.status_code not in (200, 201):
            raise ProviderError(f"Orange Money a refusé la demande ({r.status_code}).")
        data = r.json()
        return Started(f"{order}|{data['pay_token']}", data.get("payment_url", ""))

    def status(self, req, *, sandbox: bool) -> State:
        order, pay_token = req.provider_ref.split("|", 1)
        r = requests.post(f"{self._base(sandbox)}/transactionstatus", timeout=TIMEOUT,
                          json={"order_id": order, "amount": int(req.payment.amount), "pay_token": pay_token},
                          headers={"Authorization": f"Bearer {self._token()}"})
        r.raise_for_status()
        s = r.json().get("status", "PENDING")
        return State({"SUCCESS": "successful", "FAILED": "failed", "EXPIRED": "failed"}.get(s, "sent"))


class Wave:
    code, label, operators = "wave", "Wave", ("wave",)

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {_env('OMNI_WAVE_API_KEY')}"}

    def start(self, req, *, sandbox: bool, return_url: str) -> Started:
        body = {"amount": str(int(req.payment.amount)), "currency": req.payment.currency or "XOF",
                "success_url": return_url, "error_url": return_url, "client_reference": str(req.token)}
        r = requests.post("https://api.wave.com/v1/checkout/sessions", json=body, headers=self._headers(),
                          timeout=TIMEOUT)
        if r.status_code != 200:
            raise ProviderError(f"Wave a refusé la demande ({r.status_code}).")
        return Started(r.json()["id"], r.json().get("wave_launch_url", ""))

    def status(self, req, *, sandbox: bool) -> State:
        r = requests.get(f"https://api.wave.com/v1/checkout/sessions/{req.provider_ref}", headers=self._headers(),
                         timeout=TIMEOUT)
        r.raise_for_status()
        data = r.json()
        if data.get("payment_status") == "succeeded":
            return State("successful")
        return State("failed" if data.get("checkout_status") == "expired" else "sent")


PROVIDERS = {p.code: p() for p in (Demo, MtnMomo, OrangeMoney, Wave)}


def _callback(code: str) -> str:
    base = os.environ.get("OMNI_PUBLIC_API_URL", "http://127.0.0.1:8000/api/v1").rstrip("/")
    return f"{base}/payments_mobile_money/callback/{code}"
