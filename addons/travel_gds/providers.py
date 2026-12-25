"""`demo` invents offers from the route; `amadeus` uses the Amadeus for Developers REST API (flight offers search,
pricing, flight orders). Written from the public documentation, to be tried in the test environment with the
agency's own keys. Ticket issuance stays with the agency's consolidator: the API books, it does not issue."""
from __future__ import annotations

import datetime as dt
import hashlib
import random
import string
import time
from decimal import Decimal

import requests

from addons.connectors.services import Provider, ProviderError, env
from omni.core.settings import get_setting

TIMEOUT = 40
CARRIERS = [("AF", "Air France", "CDG"), ("SN", "Brussels Airlines", "BRU"), ("ET", "Ethiopian Airlines", "ADD"),
            ("KQ", "Kenya Airways", "NBO"), ("TK", "Turkish Airlines", "IST")]


def _hm(t: str) -> str:
    return t[11:16] if len(t) >= 16 else t


def summary(o: dict) -> str:
    segs = [s for s in o["segments"] if not s.get("leg")] or o["segments"]
    first, last = segs[0], segs[-1]
    via = f" via {', '.join(s['to'] for s in segs[:-1])}" if len(segs) > 1 else ""
    back = " (aller-retour)" if len(segs) < len(o["segments"]) else ""
    return (f"{first['carrier']}{first['number']} {first['from']} → {last['to']} le "
            f"{first['departure'][8:10]}/{first['departure'][5:7]} à {_hm(first['departure'])}{via}{back}")[:200]


class Demo(Provider):
    code, label, demo = "demo", "Démonstration (offres inventées)", True

    def search(self, entity_id: int, p: dict, limit: int) -> list[dict]:
        seed = int(hashlib.sha1(f"{p['origin']}{p['destination']}{p['departure']}".encode()).hexdigest()[:8], 16)
        rnd = random.Random(seed)
        out = []
        for i, (code, name, hub) in enumerate(rnd.sample(CARRIERS, 4)[:limit]):
            dep = f"{p['departure']}T{rnd.randint(6, 23):02d}:{rnd.choice(['00', '15', '30', '45'])}:00"
            segs = [{"carrier": code, "number": str(rnd.randint(100, 999)), "from": p["origin"], "to": hub,
                     "departure": dep, "arrival": dep, "leg": 0},
                    {"carrier": code, "number": str(rnd.randint(100, 999)), "from": hub, "to": p["destination"],
                     "departure": dep, "arrival": dep, "leg": 0}]
            if hub in (p["origin"], p["destination"]):
                segs = [{**segs[0], "to": p["destination"]}]
            if p.get("return"):
                segs.append({"carrier": code, "number": str(rnd.randint(100, 999)), "from": p["destination"],
                             "to": p["origin"], "departure": f"{p['return']}T10:00:00",
                             "arrival": f"{p['return']}T20:00:00", "leg": 1})
            per = Decimal(rnd.randrange(350_000, 900_000, 5_000))
            out.append({"id": str(i + 1), "carrier": name, "segments": segs, "seats": rnd.randint(1, 9),
                        "total": str(per * int(p["adults"])), "currency": p["currency"], "raw": {}})
        return sorted(out, key=lambda o: Decimal(o["total"]))

    def book(self, entity_id: int, offer: dict, travellers: list[dict]) -> dict:
        pnr = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
        return {"order_id": f"DEMO-{pnr}", "pnr": pnr, "total": offer["total"], "currency": offer["currency"]}

    def cancel(self, entity_id: int, order_id: str) -> None:
        pass


class Amadeus(Provider):
    code, label = "amadeus", "Amadeus"
    env = ("OMNI_AMADEUS_CLIENT_ID", "OMNI_AMADEUS_CLIENT_SECRET")
    _tokens: dict[str, tuple[str, float]] = {}

    def _base(self, entity_id: int) -> str:
        return ("https://test.api.amadeus.com" if get_setting("travel_gds", "sandbox", entity=entity_id)
                else "https://api.amadeus.com")

    def _token(self, base: str) -> str:
        tok, until = self._tokens.get(base, ("", 0.0))
        if tok and until > time.time() + 30:
            return tok
        r = requests.post(f"{base}/v1/security/oauth2/token", timeout=TIMEOUT,
                          data={"grant_type": "client_credentials", "client_id": env("OMNI_AMADEUS_CLIENT_ID"),
                                "client_secret": env("OMNI_AMADEUS_CLIENT_SECRET")})
        if r.status_code >= 400:
            raise ProviderError("Amadeus refuse les identifiants.")
        data = r.json()
        self._tokens[base] = (data["access_token"], time.time() + int(data.get("expires_in", 1799)))
        return data["access_token"]

    def _call(self, entity_id: int, method: str, path: str, **kw) -> dict:
        base = self._base(entity_id)
        r = requests.request(method, base + path, timeout=TIMEOUT,
                             headers={"Authorization": f"Bearer {self._token(base)}"}, **kw)
        if r.status_code >= 400:
            try:
                err = (r.json().get("errors") or [{}])[0]
                detail = err.get("detail") or err.get("title") or ""
            except ValueError:
                detail = ""
            raise ProviderError(f"Amadeus a répondu {r.status_code}. {detail}".strip())
        return r.json() if r.content else {}

    def ping(self, entity_id: int) -> str:
        self._token(self._base(entity_id))
        return "Amadeus accepte les identifiants."

    def search(self, entity_id: int, p: dict, limit: int) -> list[dict]:
        params = {"originLocationCode": p["origin"], "destinationLocationCode": p["destination"],
                  "departureDate": p["departure"], "adults": p["adults"], "currencyCode": p["currency"],
                  "max": limit}
        if p.get("return"):
            params["returnDate"] = p["return"]
        data = self._call(entity_id, "GET", "/v2/shopping/flight-offers", params=params)
        names = (data.get("dictionaries") or {}).get("carriers") or {}
        out = []
        for o in data.get("data") or []:
            segs = []
            for leg, it in enumerate(o.get("itineraries") or []):
                for s in it.get("segments") or []:
                    segs.append({"carrier": s.get("carrierCode", ""), "number": s.get("number", ""),
                                 "from": s["departure"]["iataCode"], "to": s["arrival"]["iataCode"],
                                 "departure": s["departure"]["at"], "arrival": s["arrival"]["at"], "leg": leg})
            code = (o.get("validatingAirlineCodes") or [segs[0]["carrier"] if segs else ""])[0]
            out.append({"id": o["id"], "carrier": names.get(code, code).title(), "segments": segs,
                        "seats": o.get("numberOfBookableSeats"), "total": o["price"]["grandTotal"],
                        "currency": o["price"]["currency"], "raw": o})
        return out

    def book(self, entity_id: int, offer: dict, travellers: list[dict]) -> dict:
        priced = self._call(entity_id, "POST", "/v1/shopping/flight-offers/pricing",
                            json={"data": {"type": "flight-offers-pricing", "flightOffers": [offer["raw"]]}})
        offers = (priced.get("data") or {}).get("flightOffers") or [offer["raw"]]
        body = {"data": {"type": "flight-order", "flightOffers": offers, "travelers": [
            {"id": str(i + 1), "dateOfBirth": t["birth_date"], "gender": t["gender"],
             "name": {"firstName": t["first_name"].upper(), "lastName": t["last_name"].upper()},
             "contact": {"emailAddress": t["email"], "phones": [{"deviceType": "MOBILE", "countryCallingCode": "237",
                                                                 "number": t["phone"]}] if t["phone"] else []}}
            for i, t in enumerate(travellers)]}}
        data = self._call(entity_id, "POST", "/v1/booking/flight-orders", json=body).get("data") or {}
        rec = (data.get("associatedRecords") or [{}])[0]
        price = ((data.get("flightOffers") or offers)[0]).get("price") or {}
        return {"order_id": data.get("id", ""), "pnr": rec.get("reference", ""),
                "total": price.get("grandTotal", offer["total"]), "currency": price.get("currency", offer["currency"])}

    def cancel(self, entity_id: int, order_id: str) -> None:
        self._call(entity_id, "DELETE", f"/v1/booking/flight-orders/{requests.utils.quote(order_id, safe='')}")


def valid_date(v: str) -> str:
    try:
        return dt.date.fromisoformat(v).isoformat()
    except ValueError:
        raise ProviderError("Date invalide.") from None


PROVIDERS = {"demo": Demo(), "amadeus": Amadeus()}
