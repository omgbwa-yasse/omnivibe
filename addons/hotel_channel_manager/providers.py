"""Channel managers. `demo` plays Booking.com and Expedia (bookings are simulated from the screen); `channex`
uses the Channex API (availability, restrictions, booking revisions feed), which distributes to Booking.com,
Expedia and the other sites. Channex was written from its public documentation and must be tried on its
staging server with the hotel's own key before production."""
from __future__ import annotations

import requests

from addons.connectors.services import Provider, ProviderError, env
from omni.core.settings import get_setting

TIMEOUT = 30
OTA = {"BookingCom": "booking", "Booking.com": "booking", "Expedia": "expedia"}


class Demo(Provider):
    code, label, demo = "demo", "Démonstration (Booking.com et Expedia simulés)", True

    def push(self, entity_id: int, items: list[dict]) -> int:
        return len(items)

    def fetch(self, entity_id: int) -> list[dict]:
        return []          # simulated bookings are queued directly by the screen

    def ack(self, entity_id: int, revision: str) -> None:
        pass


class Channex(Provider):
    code, label, env = "channex", "Channex (Booking.com, Expedia…)", ("OMNI_CHANNEX_API_KEY",)

    def _base(self, entity_id: int) -> str:
        sandbox = get_setting("hotel_channel_manager", "sandbox", entity=entity_id)
        return "https://staging.channex.io/api/v1" if sandbox else "https://app.channex.io/api/v1"

    def _property(self, entity_id: int) -> str:
        pid = get_setting("hotel_channel_manager", "property_id", entity=entity_id)
        if not pid:
            raise ProviderError("Renseignez l'identifiant de l'hôtel chez Channex (paramètre P02).")
        return pid

    def _call(self, method: str, entity_id: int, path: str, **kw):
        r = requests.request(method, self._base(entity_id) + path, timeout=TIMEOUT,
                             headers={"user-api-key": env("OMNI_CHANNEX_API_KEY")}, **kw)
        if r.status_code >= 400:
            raise ProviderError(f"Channex a répondu {r.status_code}.")
        return r.json() if r.content else {}

    def ping(self, entity_id: int) -> str:
        self._call("GET", entity_id, f"/properties/{self._property(entity_id)}")
        return "Channex reconnaît l'hôtel avec cette clé."

    def push(self, entity_id: int, items: list[dict]) -> int:
        pid = self._property(entity_id)
        avail = [{"property_id": pid, "room_type_id": i["external_room"], "date_from": i["date"],
                  "date_to": i["date"], "availability": i["availability"]} for i in items]
        rates = [{"property_id": pid, "rate_plan_id": i["external_rate"], "date_from": i["date"],
                  "date_to": i["date"], "rate": i["rate"]} for i in items if i["external_rate"]]
        for k in range(0, len(avail), 500):
            self._call("POST", entity_id, "/availability", json={"values": avail[k:k + 500]})
        for k in range(0, len(rates), 500):
            self._call("POST", entity_id, "/restrictions", json={"values": rates[k:k + 500]})
        return len(items)

    def fetch(self, entity_id: int) -> list[dict]:
        data = self._call("GET", entity_id, "/booking_revisions/feed",
                          params={"filter[property_id]": self._property(entity_id)}).get("data") or []
        out = []
        for d in data:
            a = d.get("attributes") or {}
            c = a.get("customer") or {}
            room = (a.get("rooms") or [{}])[0]
            occ = room.get("occupancy") or {}
            out.append({"revision": d.get("id"), "external_id": a.get("ota_reservation_code") or a.get("booking_id"),
                        "channel": OTA.get(a.get("ota_name"), "other"), "status": a.get("status", "new"),
                        "room": room.get("room_type_id"), "arrival": a.get("arrival_date"),
                        "departure": a.get("departure_date"), "adults": occ.get("adults", 1),
                        "children": occ.get("children", 0), "total": a.get("amount"),
                        "guest": {"name": f"{c.get('name', '')} {c.get('surname', '')}".strip(),
                                  "email": c.get("mail", ""), "phone": c.get("phone", "")}})
        return out

    def ack(self, entity_id: int, revision: str) -> None:
        self._call("POST", entity_id, f"/booking_revisions/{revision}/ack")


PROVIDERS = {"demo": Demo(), "channex": Channex()}
