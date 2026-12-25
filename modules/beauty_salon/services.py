"""Module 57 Salon de beauté / spa.

RG01 bookings go through 11 Rendez-vous (availability, overlap); RG02 completing a visit consumes one session
of a valid package for that treatment if the customer has one, otherwise it is paid at the till (20);
RG03 commission = treatment price × stylist rate (also when paid by package); RG04 selling a package
invoices it and opens a balance valid P days; RG05 commission report per stylist and period.
"""
from __future__ import annotations

import datetime as dt

from django.db import transaction
from django.utils import timezone

from modules.appointments import services as appointments
from modules.pos import services as pos
from modules.sales import services as sales
from omni.sector import ZERO, RuleError, cents, emit

from .models import Package, PackageBalance, Stylist, Treatment, Visit


def book(*, stylist: Stylist, treatment: Treatment, customer, start, actor=None):
    return appointments.book(provider=stylist.provider, service=treatment.service, contact=customer, start=start,
                             actor=actor)


@transaction.atomic
def sell_package(*, package: Package, customer, actor=None) -> PackageBalance:
    sales.create_invoice(entity=package.entity, customer=customer, origin=f"beauty_package:{package.pk}",
                         actor=actor, lines=[{"label": package.name, "unit_price": package.price}])
    bal = PackageBalance.objects.create(entity=package.entity, customer=customer, package=package,
                                        remaining=package.sessions,
                                        expires_on=timezone.localdate() + dt.timedelta(days=package.validity_days))
    emit("beauty.package_sold", bal)
    return bal


@transaction.atomic
def complete_visit(*, appointment, session=None, payments: list[dict] | None = None, actor=None) -> Visit:
    stylist = Stylist.objects.get(provider=appointment.provider)
    treatment = Treatment.objects.get(service=appointment.service)
    price = treatment.product.sale_price
    bal = PackageBalance.objects.select_for_update().filter(
        customer=appointment.contact, package__treatment=treatment, remaining__gt=0,
        expires_on__gte=timezone.localdate()).order_by("expires_on").first()
    if bal:
        bal.remaining -= 1
        bal.save(update_fields=["remaining", "updated_at"])
    else:
        if session is None or not payments:
            raise RuleError("RG02", "Aucun forfait valide : encaissement en caisse requis.")
        pos.checkout(session, lines=[{"product": treatment.product}], payments=payments,
                     customer=appointment.contact, origin=f"beauty:{appointment.pk}", actor=actor)
    appointments.complete(appointment, actor=actor)
    v = Visit.objects.create(entity=appointment.entity, appointment=appointment, stylist=stylist, amount=price,
                             paid_with_package=bal, commission=cents(price * stylist.commission_percent / 100),
                             date=timezone.localdate(), created_by=actor)
    emit("beauty.visit_completed", v)
    return v


def commissions(entity, start: dt.date, end: dt.date) -> list[dict]:
    out = {}
    for v in Visit.objects.filter(entity=entity, date__range=(start, end)).select_related("stylist__provider"):
        row = out.setdefault(v.stylist_id, {"stylist": v.stylist.provider.name, "visits": 0, "revenue": ZERO,
                                            "commission": ZERO})
        row["visits"] += 1
        row["revenue"] += v.amount
        row["commission"] += v.commission
    return list(out.values())
