"""Listing feeds for the portals, and their contact requests as leads."""
from __future__ import annotations

import hmac
import re
import xml.etree.ElementTree as ET

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from addons.connectors import services as conn
from addons.connectors.services import Provider
from modules.contacts.models import Contact
from modules.real_estate_agency.models import Lead, Listing
from omni.core.permissions import ensure_perm, has_perm
from omni.core.settings import get_setting

from .models import Portal, PortalLead

NAME = "real_estate_portals"
VIEW, MANAGE = "real_estate_agency.view_listing", "real_estate_agency.change_listing"
TYPES = {"apartment": "Apartment", "house": "House", "land": "Land", "shop": "Commercial", "office": "Office"}


class Demo(Provider):
    code, label, demo = "demo", "Démonstration (demandes de contact simulées)", True


class Live(Provider):
    code, label = "live", "Flux des portails"

    def ping(self, entity_id: int) -> str:
        p = Portal.objects.filter(entity_id=entity_id, active=True).exclude(last_pull=None).order_by("-last_pull")
        return f"Dernière lecture du flux par {p[0].name}." if p else "Aucun portail n'a encore lu le flux."


CONNECTOR = conn.Connector(name=NAME, label="Portails immobiliers", perm=VIEW,
                           providers={"demo": Demo(), "live": Live()}, href="/real-estate/portals")


def listings(portal: Portal):
    kinds = [k for k in portal.kinds.split(",") if k]
    return (Listing.objects.filter(entity_id=portal.entity_id, published=True, mandate__status="active",
                                   mandate__kind__in=kinds, archived_at=None)
            .select_related("mandate").order_by("-pk"))


def _ad(x: Listing) -> dict:
    ref = x.mandate.number or str(x.pk)
    pattern = get_setting(NAME, "listing_url", entity=x.entity_id) or ""
    return {"id": ref, "title": x.title, "type": "For Rent" if x.mandate.kind == "rental" else "For Sale",
            "kind": x.mandate.kind, "property_type": TYPES.get(x.property_type, "Other"),
            "content": x.description, "price": str(x.price), "currency": x.mandate.currency,
            "city": x.city, "district": x.district, "address": x.address,
            "floor_area": str(x.surface) if x.surface else "", "plot_area": str(x.land_surface or "") or "",
            "rooms": x.rooms or "", "url": pattern.replace("{ref}", ref) if pattern else "",
            "phone": get_setting(NAME, "agency_phone", entity=x.entity_id) or "",
            "date": (x.mandate.start_date.isoformat() if x.mandate.start_date else "")}


def feed(token: str) -> tuple[Portal, str, str]:
    portal = Portal.objects.filter(active=True).filter(token=token).first()
    if portal is None or not hmac.compare_digest(portal.token, token):
        raise ValidationError({"portal": "Flux inconnu."})
    ads = [_ad(x) for x in listings(portal)]
    Portal.objects.filter(pk=portal.pk).update(pulls=F("pulls") + 1, last_pull=timezone.now())
    if portal.format == "json":
        import json
        return portal, json.dumps({"ads": ads}, ensure_ascii=False), "application/json"
    root = ET.Element("trovit")
    for a in ads:
        ad = ET.SubElement(root, "ad")
        for k in ("id", "url", "title", "type", "content", "price", "property_type", "floor_area", "plot_area",
                  "rooms", "city", "city_area", "address", "agency", "contact_telephone", "date"):
            v = {"city_area": a["district"], "agency": "", "contact_telephone": a["phone"]}.get(k, a.get(k, ""))
            if v in ("", None):
                continue
            el = ET.SubElement(ad, k)
            el.text = str(v)
            if k == "floor_area":
                el.set("unit", "meters")
            if k == "price":
                el.set("currency", a["currency"])
    return portal, '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="unicode"), \
        "application/xml"


def _contact(entity_id: int, name: str, email: str, phone: str) -> Contact:
    digits = re.sub(r"\D", "", phone)[-9:]
    qs = Contact.objects.filter(entity_id=entity_id, archived_at=None)
    found = (qs.filter(email__iexact=email).first() if email else None) or \
        (qs.filter(phone_digits__endswith=digits).first() if len(digits) >= 8 else None)
    if found:
        return found
    c = Contact(entity_id=entity_id, kind="person", name=name[:200], email=email[:254], phone=phone[:40],
                tags=["portail immobilier"])
    c.refresh_search_keys()
    c.save()
    return c


@transaction.atomic
def receive(portal: Portal, data: dict) -> PortalLead:
    name = str(data.get("name", "")).strip()[:200]
    email = str(data.get("email", "")).strip()[:200]
    phone = str(data.get("phone", "")).strip()[:40]
    if not name or not (email or phone):
        raise ValidationError({"name": "Nom et email ou téléphone attendus."})
    ext = str(data.get("external_id", "")).strip()[:80]
    if ext:
        old = PortalLead.objects.filter(portal=portal, external_id=ext).first()
        if old:
            return old
    ref = str(data.get("reference", "")).strip()
    listing = Listing.objects.filter(entity_id=portal.entity_id, mandate__number=ref).select_related("mandate") \
        .first() if ref else None
    contact = _contact(portal.entity_id, name, email, phone)
    message = str(data.get("message", ""))[:4000]
    notes = f"Demande reçue de {portal.name}" + (f" pour « {listing.title} »" if listing else "") + \
        (f" :\n{message}" if message else ".")
    lead = Lead.objects.create(entity_id=portal.entity_id, contact=contact,
                               kind=listing.mandate.kind if listing else "sale",
                               property_type=listing.property_type if listing else "",
                               city=listing.city if listing else "",
                               budget_max=listing.price if listing else 0, rooms_min=0, notes=notes)
    with conn.call(NAME, portal.entity_id, "demande de contact", provider=portal.name[:20], direction="in") as n:
        n["detail"] = f"piste {lead.pk}"
    return PortalLead.objects.create(portal=portal, entity_id=portal.entity_id, external_id=ext, listing=listing,
                                     lead=lead, name=name, email=email, phone=phone, message=message)


def by_token(token: str) -> Portal:
    p = Portal.objects.filter(token=token, active=True).first()
    if p is None or not hmac.compare_digest(p.token, token or ""):
        raise ValidationError({"portal": "Portail inconnu."})
    return p


# ── screen ───────────────────────────────────────────────────────────────────────────────────────────────────
def _get(actor, entity_id: int, pk) -> Portal:
    ensure_perm(actor, MANAGE, entity_id=entity_id)
    p = Portal.objects.filter(pk=pk, entity_id=entity_id).first()
    if p is None:
        raise ValidationError({"portal": "Portail introuvable."})
    return p


def save(actor, entity_id: int, data: dict) -> Portal:
    ensure_perm(actor, MANAGE, entity_id=entity_id)
    p = _get(actor, entity_id, data["id"]) if data.get("id") else Portal(entity_id=entity_id)
    p.name = str(data.get("name", p.name)).strip()[:120]
    if not p.name:
        raise ValidationError({"name": "Donnez le nom du portail."})
    p.format = data.get("format", p.format)
    if p.format not in ("trovit", "json"):
        raise ValidationError({"format": "XML ou JSON."})
    kinds = data.get("kinds", p.kinds)
    p.kinds = ",".join(k for k in ("sale", "rental") if k in str(kinds)) or "sale,rental"
    if "active" in data:
        p.active = str(data["active"]).lower() in ("1", "true", "on", "yes")
    p.save()
    return p


def new_token(actor, entity_id: int, pk) -> Portal:
    from .models import new_token as make
    p = _get(actor, entity_id, pk)
    p.token = make()
    p.save(update_fields=["token"])
    return p


def simulate(actor, entity_id: int, pk) -> PortalLead:
    p = _get(actor, entity_id, pk)
    if not CONNECTOR.provider(entity_id).demo:
        raise ValidationError({"demo": "La simulation n'existe qu'avec le fournisseur de démonstration."})
    x = listings(p).first()
    if x is None:
        raise ValidationError({"demo": "Aucune annonce publiée dans ce flux."})
    n = PortalLead.objects.filter(portal=p).count() + 1
    return receive(p, {"external_id": f"DEMO-{n}", "reference": x.mandate.number, "name": f"Prospect démo {n}",
                       "phone": f"+237 699 00 {n:02d} {n:02d}", "message": "Bonjour, ce bien est-il disponible ?"})


def overview(actor, entity_id: int) -> dict:
    ensure_perm(actor, VIEW, entity_id=entity_id)
    manager = actor.is_superuser or has_perm(actor, MANAGE, entity_id=entity_id)
    portals = list(Portal.objects.filter(entity_id=entity_id))
    return {
        "provider": CONNECTOR.provider(entity_id).code, "manager": manager,
        "listing_url": get_setting(NAME, "listing_url", entity=entity_id) or "",
        "portals": [{"id": p.pk, "name": p.name, "format": p.format, "kinds": p.kinds, "active": p.active,
                     "pulls": p.pulls, "last_pull": p.last_pull.isoformat() if p.last_pull else None,
                     "listings": listings(p).count(), "leads": p.leads.count(),
                     "feed": f"/api/v1/real_estate_portals/feed/{p.token}.{'json' if p.format == 'json' else 'xml'}"
                     if manager else None,
                     "inbox": f"/api/v1/real_estate_portals/leads/{p.token}" if manager else None} for p in portals],
        "published": Listing.objects.filter(entity_id=entity_id, published=True, mandate__status="active").count(),
        "leads": [{"id": x.pk, "portal": x.portal.name, "name": x.name, "phone": x.phone, "email": x.email,
                   "listing": x.listing.title if x.listing else "", "lead": x.lead_id, "message": x.message[:300],
                   "at": x.received_at.isoformat()}
                  for x in PortalLead.objects.filter(entity_id=entity_id).select_related("portal", "listing")[:30]],
    }


def register() -> None:
    conn.register(CONNECTOR)
