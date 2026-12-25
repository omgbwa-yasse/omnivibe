"""Bank feeds. A transaction is {date, amount, label, reference, external_id}.

- demo: a few plausible transactions each day (customer transfers, bank fees, a mobile money top-up),
  plus, once, the amount of a recorded movement waiting for its bank line, so reconciliation shows.
- gocardless: GoCardless Bank Account Data (ex-Nordigen), PSD2 access to European banks. The bank
  consent (requisition) is given on GoCardless's pages; its account id is then pasted on the account.
  Written from its public documentation; to be tried with the operator's own keys before production.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import random
from decimal import Decimal

import requests
from django.core.cache import cache

from addons.connectors.services import Provider, ProviderError, env

TIMEOUT = 30
GC = "https://bankaccountdata.gocardless.com/api/v2"


class Demo(Provider):
    code, label, demo = "demo", "Démonstration (opérations inventées)", True

    def transactions(self, feed, since: dt.date, until: dt.date) -> list[dict]:
        from modules.treasury.models import CashMovement
        out = []
        d = since
        while d <= until:
            rnd = random.Random(f"{feed.account_id}-{d}")
            if d.weekday() < 5:
                for k in range(rnd.randint(0, 2)):
                    amount = Decimal(rnd.choice([25000, 50000, 75000, 120000, 300000]))
                    out.append({"date": d, "amount": amount, "label": rnd.choice(
                        ["VIR RECU CLIENT ETS NGONO", "VIR RECU SARL MBALLA", "VERSEMENT ESPECES AGENCE"]),
                        "reference": "", "external_id": f"DEMO-{feed.account_id}-{d:%Y%m%d}-{k}"})
            if d.day == 28:
                out.append({"date": d, "amount": Decimal("-6500"), "label": "FRAIS TENUE DE COMPTE",
                            "reference": "", "external_id": f"DEMO-{feed.account_id}-{d:%Y%m%d}-fees"})
            d += dt.timedelta(days=1)
        waiting = CashMovement.objects.filter(account_id=feed.account_id, state="recorded", reconciled_at__isnull=True,
                                              date__range=(since, until)).order_by("date").first()
        if waiting is not None:
            out.append({"date": waiting.date, "amount": waiting.amount, "label": f"OPERATION {waiting.label}"[:300],
                        "reference": waiting.reference or "", "external_id": f"DEMO-MV-{waiting.pk}"})
        return out


class GoCardless(Provider):
    code, label = "gocardless", "GoCardless Bank Account Data"
    env = ("OMNI_GOCARDLESS_SECRET_ID", "OMNI_GOCARDLESS_SECRET_KEY")

    def _token(self) -> str:
        key = "omni.gocardless.token." + hashlib.sha256(env("OMNI_GOCARDLESS_SECRET_ID").encode()).hexdigest()[:12]
        tok = cache.get(key)
        if tok:
            return tok
        r = requests.post(f"{GC}/token/new/", timeout=TIMEOUT, json={
            "secret_id": env("OMNI_GOCARDLESS_SECRET_ID"), "secret_key": env("OMNI_GOCARDLESS_SECRET_KEY")})
        if r.status_code != 200:
            raise ProviderError(f"GoCardless a refusé les clés ({r.status_code}).")
        d = r.json()
        cache.set(key, d["access"], max(60, int(d.get("access_expires", 3600)) - 120))
        return d["access"]

    def ping(self, entity_id: int) -> str:
        self._token()
        return "GoCardless accepte ces clés."

    def transactions(self, feed, since: dt.date, until: dt.date) -> list[dict]:
        if not feed.external_account:
            raise ProviderError("Renseignez l'identifiant du compte chez GoCardless.")
        r = requests.get(f"{GC}/accounts/{feed.external_account}/transactions/", timeout=TIMEOUT,
                         headers={"Authorization": f"Bearer {self._token()}"},
                         params={"date_from": since.isoformat(), "date_to": until.isoformat()})
        if r.status_code == 429:
            raise ProviderError("Limite d'appels de la banque atteinte : nouvel essai plus tard.")
        if r.status_code != 200:
            raise ProviderError(f"GoCardless a répondu {r.status_code}.")
        out = []
        for t in (r.json().get("transactions") or {}).get("booked", []):
            amt = t.get("transactionAmount") or {}
            label = t.get("remittanceInformationUnstructured") or " ".join(
                t.get("remittanceInformationUnstructuredArray") or []) or t.get("creditorName") or \
                t.get("debtorName") or "—"
            party = t.get("creditorName") or t.get("debtorName") or ""
            out.append({"date": dt.date.fromisoformat(t.get("bookingDate") or t.get("valueDate")),
                        "amount": Decimal(str(amt.get("amount", "0"))),
                        "label": (f"{party} — {label}" if party and party not in label else label)[:300],
                        "reference": (t.get("endToEndId") or "")[:100],
                        "external_id": (t.get("transactionId") or t.get("internalTransactionId") or "")[:100]})
        return out


PROVIDERS = {"demo": Demo(), "gocardless": GoCardless()}
