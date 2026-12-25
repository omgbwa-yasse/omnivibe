"""Search, book and cancel flights for a travel file."""
from __future__ import annotations

import datetime as dt
import re
from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.db import transaction

from addons.connectors import services as conn
from addons.connectors.services import ProviderError
from modules.contacts.models import Contact
from modules.travel_agency.models import TravelBooking, TravelFile
from omni.core import audit
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

from .models import FlightOrder, FlightSearch
from .providers import PROVIDERS, summary

NAME = "travel_gds"
VIEW, OPERATE = "travel_agency.view", "travel_agency.operate"
CONNECTOR = conn.Connector(name=NAME, label="Réservation des vols (Amadeus)", perm=VIEW, providers=PROVIDERS,
                           href="/travel/flights")
IATA = re.compile(r"^[A-Z]{3}$")


def conf(key: str, entity_id: int):
    return get_setting(NAME, key, entity=entity_id)


def get_file(actor, entity_id: int, pk, perm: str = VIEW) -> TravelFile:
    ensure_perm(actor, perm, entity_id=entity_id)
    f = TravelFile.objects.filter(pk=pk, entity_id=entity_id).first()
    if f is None:
        raise ValidationError({"file": "Dossier introuvable."})
    return f


def _fail(e: ProviderError):
    raise ValidationError({"provider": str(e)}) from e


def search(actor, entity_id: int, data: dict) -> FlightSearch:
    f = get_file(actor, entity_id, data.get("file"), OPERATE)
    if f.state not in ("quote", "confirmed"):
        raise ValidationError({"file": "Dossier clos."})
    origin, dest = (str(data.get(k, "")).strip().upper() for k in ("origin", "destination"))
    if not (IATA.match(origin) and IATA.match(dest)) or origin == dest:
        raise ValidationError({"origin": "Indiquez les codes IATA de départ et d'arrivée (DLA, CDG…)."})
    try:
        dep = dt.date.fromisoformat(str(data.get("departure") or f.departure_date))
        ret = dt.date.fromisoformat(str(data["return"])) if data.get("return") else None
    except ValueError:
        raise ValidationError({"departure": "Date invalide."}) from None
    if ret and ret < dep:
        raise ValidationError({"return": "Le retour précède le départ."})
    adults = int(data.get("adults") or f.travellers.count() or 1)
    if not 1 <= adults <= 9:
        raise ValidationError({"adults": "De 1 à 9 voyageurs."})
    from omni.core.models import Entity
    p = {"origin": origin, "destination": dest, "departure": dep.isoformat(),
         "return": ret.isoformat() if ret else "", "adults": adults,
         "currency": (Entity.objects.filter(pk=entity_id).values_list("currency", flat=True).first() or "XAF")}
    prov = CONNECTOR.provider(entity_id)
    if prov.missing():
        raise ValidationError({"provider": "Clés manquantes : " + ", ".join(prov.missing()) + "."})
    try:
        with conn.call(NAME, entity_id, "rechercher des vols", provider=prov.code) as n:
            offers = prov.search(entity_id, p, int(conf("max_offers", entity_id)))
            n["detail"] = f"{origin}-{dest} {dep}: {len(offers)} offre(s)"
    except ProviderError as e:
        _fail(e)
    for o in offers:
        o["summary"] = summary(o) if o["segments"] else o["carrier"]
    return FlightSearch.objects.create(entity_id=entity_id, file=f, provider=prov.code, params=p, offers=offers,
                                       created_by=actor)


def _travellers(f: TravelFile, data: dict, need_identity: bool) -> list[dict]:
    out = []
    for c in f.travellers.all() or [f.customer]:
        parts = c.name.split()
        t = {"first_name": " ".join(parts[:-1]) or parts[0], "last_name": parts[-1], "email": c.email or "",
             "phone": re.sub(r"\D", "", c.phone or "")[-9:], "birth_date": str(data.get(f"birth_{c.pk}", "")),
             "gender": str(data.get(f"gender_{c.pk}", "")).upper()}
        if need_identity:
            try:
                dt.date.fromisoformat(t["birth_date"])
            except ValueError:
                raise ValidationError({f"birth_{c.pk}": f"Date de naissance de {c.name} manquante."}) from None
            if t["gender"] not in ("MALE", "FEMALE"):
                raise ValidationError({f"gender_{c.pk}": f"Sexe de {c.name} manquant."})
        out.append(t)
    return out


@transaction.atomic
def book(actor, entity_id: int, data: dict) -> FlightOrder:
    s = FlightSearch.objects.filter(pk=data.get("search"), entity_id=entity_id).select_related("file").first()
    if s is None:
        raise ValidationError({"search": "Recherche introuvable."})
    f = get_file(actor, entity_id, s.file_id, OPERATE)
    if f.state != "quote":
        raise ValidationError({"file": "On ajoute un vol à un dossier en devis seulement."})
    offer = next((o for o in s.offers if o["id"] == str(data.get("offer"))), None)
    if offer is None:
        raise ValidationError({"offer": "Offre introuvable."})
    prov = PROVIDERS[s.provider]
    travellers = _travellers(f, data, need_identity=not prov.demo)
    if len(travellers) != int(s.params["adults"]):
        raise ValidationError({"offer": "Le nombre de voyageurs du dossier a changé : relancez la recherche."})
    try:
        with conn.call(NAME, entity_id, "réserver un vol", provider=prov.code) as n:
            res = prov.book(entity_id, offer, travellers)
            n["detail"] = f"PNR {res['pnr']}"
    except ProviderError as e:
        _fail(e)
    cost = Decimal(str(res["total"]))
    price = (cost * (100 + int(conf("markup_percent", entity_id))) / 100).quantize(Decimal("1"), ROUND_HALF_UP)
    supplier = Contact.objects.filter(pk=conf("supplier_id", entity_id) or 0, entity_id=entity_id).first()
    b = TravelBooking.objects.create(entity_id=entity_id, file=f, kind="flight", label=offer["summary"][:200],
                                     supplier=supplier, reference=res["pnr"][:40], cost=cost, price=price,
                                     start_date=offer["segments"][0]["departure"][:10] if offer["segments"] else None,
                                     created_by=actor)
    o = FlightOrder.objects.create(entity_id=entity_id, file=f, booking=b, provider=prov.code,
                                   order_id=res["order_id"], pnr=res["pnr"], summary=offer["summary"][:200],
                                   total=cost, currency=res["currency"], created_by=actor)
    audit.log(actor=actor, action="travel_gds.booked", obj=f, data={"pnr": o.pnr, "total": str(cost)})
    return o


@transaction.atomic
def cancel(actor, entity_id: int, pk: int) -> FlightOrder:
    o = FlightOrder.objects.filter(pk=pk, entity_id=entity_id).select_related("file").first()
    if o is None:
        raise ValidationError({"order": "Réservation introuvable."})
    f = get_file(actor, entity_id, o.file_id, OPERATE)
    if o.status == "cancelled":
        return o
    if f.state != "quote":
        raise ValidationError({"order": "Dossier confirmé : annulez d'abord le dossier."})
    try:
        with conn.call(NAME, entity_id, "annuler un vol", provider=o.provider) as n:
            PROVIDERS[o.provider].cancel(entity_id, o.order_id)
            n["detail"] = f"PNR {o.pnr}"
    except ProviderError as e:
        _fail(e)
    if o.booking_id:
        TravelBooking.objects.filter(pk=o.booking_id).delete()
    o.status = "cancelled"
    o.save(update_fields=["status"])
    audit.log(actor=actor, action="travel_gds.cancelled", obj=f, data={"pnr": o.pnr})
    return o


def overview(actor, entity_id: int, file_id=None) -> dict:
    ensure_perm(actor, VIEW, entity_id=entity_id)
    files = TravelFile.objects.filter(entity_id=entity_id, state__in=["quote", "confirmed"]) \
        .select_related("customer").order_by("-pk")[:50]
    cur = None
    if file_id:
        cur = get_file(actor, entity_id, file_id)
    elif files:
        cur = files[0]
    last = FlightSearch.objects.filter(file=cur).first() if cur else None
    return {
        "provider": CONNECTOR.provider(entity_id).code,
        "markup": int(conf("markup_percent", entity_id)),
        "files": [{"id": f.pk, "number": f.number, "customer": str(f.customer), "destination": f.destination,
                   "departure": f.departure_date.isoformat(), "state": f.state} for f in files],
        "file": None if cur is None else {
            "id": cur.pk, "number": cur.number, "state": cur.state, "destination": cur.destination,
            "departure": cur.departure_date.isoformat(),
            "return": cur.return_date.isoformat() if cur.return_date else "",
            "travellers": [{"id": c.pk, "name": c.name} for c in (cur.travellers.all() or [cur.customer])]},
        "search": None if last is None else {
            "id": last.pk, "params": last.params, "at": last.created_at.isoformat(),
            "offers": [{k: v for k, v in o.items() if k != "raw"} for o in last.offers]},
        "orders": [{"id": o.pk, "pnr": o.pnr, "summary": o.summary, "total": str(o.total), "currency": o.currency,
                    "status": o.status, "status_label": o.get_status_display(), "file": o.file.number}
                   for o in FlightOrder.objects.filter(entity_id=entity_id, **({"file": cur} if cur else {}))
                   .select_related("file")[:30]],
    }


def register() -> None:
    conn.register(CONNECTOR)
