"""Add-on purchases_tender: RG01 lines and suppliers only while draft; RG02 opening needs a line and two suppliers;
RG03 a bid prices every line; RG04 award needs P01 bids, creates the purchase order with the bid prices and closes
the tender; RG05 P02 updates the supplier prices."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from modules.contacts.models import Contact
from modules.products.models import Product
from modules.purchases import services as purchases
from modules.purchases.models import SupplierPrice
from omni.core import audit
from omni.core.settings import get_setting

from .models import Bid, BidLine, Line, Tender

NAME = "purchases_tender"
S = Tender.State


def _flag(key: str, eid: int) -> bool:
    return get_setting(NAME, key, entity=eid) not in (False, "false", "0")


def _require(t: Tender, *states) -> None:
    if t.state not in states:
        raise ValidationError({"state": [f"Impossible : l'appel d'offres est « {t.get_state_display()} »."]})


def _dec(v, field: str) -> Decimal:
    try:
        d = Decimal(str(v).replace(",", ".").replace(" ", ""))
    except (InvalidOperation, ValueError):
        raise ValidationError({field: ["Nombre invalide."]}) from None
    if d < 0:
        raise ValidationError({field: ["Nombre négatif."]})
    return d


@transaction.atomic
def create(*, entity_id: int, actor, title: str, deadline=None) -> Tender:
    if not (title or "").strip():
        raise ValidationError({"title": ["Objet obligatoire."]})
    year = timezone.localdate().year
    n = Tender.objects.select_for_update().filter(entity_id=entity_id, number__startswith=f"AO-{year}-").count() + 1
    t = Tender.objects.create(
        entity_id=entity_id,
        number=f"AO-{year}-{n:04d}",
        title=title.strip()[:200],
        deadline=deadline or None,
        created_by=actor,
    )
    audit.log(actor=actor, action="purchases_tender.created", obj=t, entity_id=entity_id, data={"number": t.number})
    return t


def add_line(t: Tender, data: dict) -> Line:
    _require(t, S.DRAFT)
    product = Product.objects.filter(pk=data["product"], entity_id=t.entity_id).first() if data.get("product") else None
    label = (data.get("label") or (product.name if product else "")).strip()
    if not label:
        raise ValidationError({"label": ["Article ou libellé obligatoire."]})
    qty = _dec(data.get("quantity") or 1, "quantity")
    if qty <= 0:
        raise ValidationError({"quantity": ["Quantité positive."]})
    return Line.objects.create(tender=t, product=product, label=label[:255], quantity=qty)


def invite(t: Tender, supplier_id) -> Bid:
    _require(t, S.DRAFT, S.OPEN)
    sup = Contact.objects.filter(pk=supplier_id, entity_id=t.entity_id).first()
    if sup is None:
        raise ValidationError({"supplier": ["Fournisseur inconnu."]})
    bid, created = Bid.objects.get_or_create(tender=t, supplier=sup)
    if t.state == S.OPEN and created:
        _send(t, bid)
    return bid


def _send(t: Tender, bid: Bid) -> None:
    bid.invited_at = timezone.now()
    bid.save(update_fields=["invited_at"])
    if not (_flag("email_suppliers", t.entity_id) and bid.supplier.email):
        return
    lines = "\n".join(f"- {ln.label} : {ln.quantity.normalize():f}" for ln in t.lines.all())
    when = f" avant le {t.deadline:%d/%m/%Y}" if t.deadline else ""
    send_mail(
        f"Appel d'offres {t.number} : {t.title}",
        f"Bonjour,\n\nMerci de nous adresser votre meilleure offre{when} pour :\n{lines}\n\n{t.entity.name}",
        None,
        [bid.supplier.email],
        fail_silently=True,
    )


def open_tender(t: Tender, actor) -> Tender:
    _require(t, S.DRAFT)
    if not t.lines.exists() or t.bids.count() < 2:
        raise ValidationError({"state": ["Il faut au moins une ligne et deux fournisseurs."]})
    t.state = S.OPEN
    t.save(update_fields=["state"])
    for bid in t.bids.select_related("supplier"):
        _send(t, bid)
    audit.log(actor=actor, action="purchases_tender.opened", obj=t, entity_id=t.entity_id)
    return t


@transaction.atomic
def record_bid(t: Tender, data: dict) -> Bid:
    _require(t, S.OPEN)
    bid = t.bids.filter(supplier_id=data.get("supplier")).first()
    if bid is None:
        raise ValidationError({"supplier": ["Ce fournisseur n'est pas consulté."]})
    total = Decimal("0")
    for ln in t.lines.all():
        raw = data.get(f"price_{ln.pk}")
        if raw in (None, ""):
            raise ValidationError({f"price_{ln.pk}": [f"Prix manquant pour « {ln.label} »."]})
        price = _dec(raw, f"price_{ln.pk}")
        BidLine.objects.update_or_create(bid=bid, line=ln, defaults={"unit_price": price})
        total += (price * ln.quantity).quantize(Decimal("1"))
    bid.total, bid.submitted_at = total, timezone.now()
    bid.lead_days = int(data["lead_days"]) if str(data.get("lead_days") or "").isdigit() else None
    bid.notes = (data.get("notes") or "")[:500]
    bid.save()
    return bid


@transaction.atomic
def award(t: Tender, bid_id, actor):
    _require(t, S.OPEN)
    bid = t.bids.filter(pk=bid_id, submitted_at__isnull=False).select_related("supplier").first()
    if bid is None:
        raise ValidationError({"bid": ["Offre introuvable ou non reçue."]})
    need = int(get_setting(NAME, "min_bids", entity=t.entity_id) or 2)
    if t.bids.filter(submitted_at__isnull=False).count() < need:
        raise ValidationError({"bid": [f"Il faut au moins {need} offres reçues pour attribuer."]})
    prices = {bl.line_id: bl.unit_price for bl in bid.lines.all()}
    lines = [
        {"product": ln.product, "label": ln.label, "quantity": ln.quantity, "unit_price": prices[ln.pk]}
        for ln in t.lines.select_related("product")
    ]
    po = purchases.create_order(
        entity=t.entity, supplier=bid.supplier, lines=lines, actor=actor, origin=f"purchases_tender:{t.number}"
    )
    if _flag("update_prices", t.entity_id):
        for ln in lines:
            if ln["product"] is not None:
                SupplierPrice.objects.update_or_create(
                    entity=t.entity,
                    supplier=bid.supplier,
                    product=ln["product"],
                    defaults={"price": ln["unit_price"], **({"lead_days": bid.lead_days} if bid.lead_days else {})},
                )
    t.state, t.order = S.AWARDED, po
    t.save(update_fields=["state", "order"])
    audit.log(
        actor=actor,
        action="purchases_tender.awarded",
        obj=t,
        entity_id=t.entity_id,
        data={"supplier": str(bid.supplier), "total": str(bid.total), "order": po.number or str(po.pk)},
    )
    return po


def cancel(t: Tender, actor) -> Tender:
    _require(t, S.DRAFT, S.OPEN)
    t.state = S.CANCELLED
    t.save(update_fields=["state"])
    audit.log(actor=actor, action="purchases_tender.cancelled", obj=t, entity_id=t.entity_id)
    return t


def detail(t: Tender) -> dict:
    lines = list(t.lines.all())
    bids = list(t.bids.select_related("supplier").prefetch_related("lines"))
    price = {(bl.bid_id, bl.line_id): bl.unit_price for b in bids for bl in b.lines.all()}
    received = [b for b in bids if b.submitted_at]
    best_line = {
        ln.pk: min((price[(b.pk, ln.pk)] for b in received if (b.pk, ln.pk) in price), default=None) for ln in lines
    }
    best_total = min((b.total for b in received), default=None)
    return {
        "id": t.pk,
        "number": t.number,
        "title": t.title,
        "state": t.state,
        "state_label": t.get_state_display(),
        "deadline": t.deadline and t.deadline.isoformat(),
        "order": (t.order.number or f"brouillon n° {t.order_id}") if t.order_id else "",
        "lines": [
            {
                "id": ln.pk,
                "label": ln.label,
                "quantity": format(ln.quantity.normalize(), "f"),
                "best": str(best_line[ln.pk]) if best_line[ln.pk] is not None else "",
            }
            for ln in lines
        ],
        "bids": [
            {
                "id": b.pk,
                "supplier": b.supplier.name,
                "supplier_id": str(b.supplier_id),
                "email": bool(b.supplier.email),
                "received": bool(b.submitted_at),
                "total": str(b.total),
                "lead_days": b.lead_days,
                "notes": b.notes,
                "best": b.submitted_at is not None and b.total == best_total,
                "prices": {str(ln.pk): str(price[(b.pk, ln.pk)]) for ln in lines if (b.pk, ln.pk) in price},
            }
            for b in bids
        ],
    }


def rows(entity_id: int) -> list[dict]:
    return [
        {
            "id": t.pk,
            "number": t.number,
            "title": t.title,
            "state": t.state,
            "state_label": t.get_state_display(),
            "deadline": t.deadline and t.deadline.isoformat(),
            "bids": t.bids.filter(submitted_at__isnull=False).count(),
            "invited": t.bids.count(),
        }
        for t in Tender.objects.filter(entity_id=entity_id)[:200]
    ]


def suppliers(entity_id: int) -> list[dict]:
    qs = Contact.objects.filter(entity_id=entity_id, kind="company").order_by("name")[:300]
    return [{"id": str(c.pk), "name": c.name} for c in qs]
