"""Module 114 Pompes funèbres.

RG01 a file needs the family contact and the date of death (not in the future); numbered at opening;
RG02 a service is priced from the catalogue unless overridden; RG03 ceremonies in one of our places never
overlap (gap P02 included); end after start; RG04 invoicing to the family: an active pre-need contract (76)
pays first, up to its remaining amount (consumed on the contract, shown as a payment), the family pays the
rest; RG05 an invoiced file is locked (no more services); closing needs the invoice fully paid.
"""
from __future__ import annotations

import datetime as dt

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from modules.contracts import services as contracts
from modules.sales import services as sales
from omni.core.settings import get_setting
from omni.sector import D, RuleError, assign_number, emit, transition

from .models import Ceremony, DeceasedFile, FileService

F = DeceasedFile.State


@transaction.atomic
def open_file(*, family_contact, deceased_name: str, death_date: dt.date, actor=None, **extra) -> DeceasedFile:
    if death_date > timezone.localdate():
        raise RuleError("RG01", "La date de décès ne peut être future.", "death_date")
    f = DeceasedFile(entity=family_contact.entity, family_contact=family_contact, deceased_name=deceased_name,
                     death_date=death_date, created_by=actor, **extra)
    assign_number(f, name="funeral.file", pattern=get_setting("funeral", "numbering.file_pattern",
                                                              entity=f.entity))
    f.save()
    emit("funeral.file_opened", f)
    return f


def add_service(f: DeceasedFile, *, product, quantity=1, unit_price=None, actor=None) -> FileService:
    if f.state != F.OPEN:
        raise RuleError("RG05", "Dossier facturé : plus de prestation possible.")
    return FileService.objects.create(entity=f.entity, file=f, product=product, quantity=D(quantity),
                                      unit_price=D(unit_price) if unit_price is not None else product.sale_price)


@transaction.atomic
def schedule_ceremony(*, file: DeceasedFile, kind: str, start: dt.datetime, end: dt.datetime, place=None,
                      external_place: str = "", officiant: str = "", actor=None) -> Ceremony:
    if end <= start:
        raise RuleError("RG03", "La fin doit suivre le début.", "end")
    if place is not None:
        gap = dt.timedelta(minutes=int(get_setting("funeral", "ceremony.min_gap_minutes", entity=file.entity)))
        if Ceremony.objects.filter(Q(place=place), start__lt=end + gap, end__gt=start - gap).exists():
            raise RuleError("RG03", f"{place.name} est déjà réservé sur ce créneau.", "start")
    c = Ceremony.objects.create(entity=file.entity, file=file, kind=kind, place=place, external_place=external_place,
                                start=start, end=end, officiant=officiant, created_by=actor)
    emit("funeral.ceremony_scheduled", c)
    return c


@transaction.atomic
def invoice(f: DeceasedFile, *, actor=None) -> DeceasedFile:
    if not f.services.exists():
        raise RuleError("RG04", "Aucune prestation au dossier.")
    transition(f, F.INVOICED, allowed={F.OPEN}, action="invoice")
    f.invoice = sales.create_invoice(
        entity=f.entity, customer=f.family_contact, origin=f"funeral:{f.number}", actor=actor,
        notes=f"Obsèques de {f.deceased_name}",
        lines=[{"product": s.product, "quantity": s.quantity, "unit_price": s.unit_price}
               for s in f.services.select_related("product")])
    c = f.pre_need_contract
    if c is not None and c.state == "active":
        covered = min(c.amount - c.consumed, f.invoice.total)
        if covered > 0:
            contracts.consume(c, amount=covered, actor=actor)
            sales.register_payment(f.invoice, amount=covered, method="pre_need", reference=c.number, actor=actor)
    f.save()
    emit("funeral.invoiced", f, total=str(f.invoice.total))
    return f


@transaction.atomic
def close(f: DeceasedFile, *, actor=None) -> DeceasedFile:
    if f.invoice is None or f.invoice.state != "paid":
        raise RuleError("RG05", "La facture doit être soldée avant la clôture.")
    transition(f, F.CLOSED, allowed={F.INVOICED}, action="close")
    f.save()
    return f
