"""Rules of module 109 (RG01–RG06)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db.models import F
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import bill, require

from .models import ClientFile, Package, Session

M = "paramedical"


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def validate_package(p: Package) -> None:
    """RG01 at least one session."""
    require(p.sessions >= 1, "RG01", _("A package has at least one session."), "sessions")
    require(p.file.closed_on is None, "RG06", _("This file is closed."))


def bill_package(p: Package, actor=None, data=None) -> Package:
    """RG01 the package is billed once, when sold."""
    require(not p.invoice_id and p.price > 0, "RG01", _("Already billed, or no price."))
    inv = bill(entity_id=p.entity_id, customer=p.file.contact, actor=actor, origin=f"{M}.package:{p.pk}",
                   lines=[{"label": _("Package of %(n)s sessions — %(d)s") % {"n": p.sessions, "d": p.file.discipline},
                           "quantity": 1, "unit_price": p.price, "tax_rate": _p("invoice.tax_rate", p.entity_id)}])
    Package.objects.filter(pk=p.pk).update(invoice=inv)
    p.invoice = inv
    return p


def validate_session(s: Session) -> None:
    """RG02 no overlapping session for the practitioner; RG06 not on a closed file."""
    require(s.file.closed_on is None, "RG06", _("This file is closed."), "file")
    if s.practitioner_id:
        minutes = s.file.discipline.session_minutes
        end = s.starts_at + dt.timedelta(minutes=minutes)
        clash = Session.objects.filter(entity_id=s.entity_id, practitioner_id=s.practitioner_id, status="planned",
                                       starts_at__lt=end, starts_at__gt=s.starts_at - dt.timedelta(minutes=minutes))
        require(not clash.exclude(pk=s.pk).exists(), "RG02", _("The practitioner already has a session then."),
                "starts_at")


def _open_package(s: Session):
    today = timezone.localdate()
    return (Package.objects.filter(file=s.file).exclude(valid_until__lt=today)
            .filter(used__lt=F("sessions")).order_by("id").first())


def _consume_or_bill(s: Session, actor, price: Decimal, label: str) -> None:
    """RG03 a session uses the oldest open package, otherwise it is billed at the discipline price."""
    pk = _open_package(s)
    if pk:
        Package.objects.filter(pk=pk.pk).update(used=pk.used + 1)
        s.package = pk
    elif price:
        s.invoice = bill(entity_id=s.entity_id, customer=s.file.contact, actor=actor, origin=f"{M}.session:{s.pk}",
                         lines=[{"label": label, "quantity": 1, "unit_price": price,
                                 "tax_rate": _p("invoice.tax_rate", s.entity_id)}])


def effect_done(s: Session, actor, data) -> None:
    _consume_or_bill(s, actor, s.file.discipline.session_price,
                     _("Session %(d)s of %(t)s") % {"d": s.file.discipline,
                                                   "t": timezone.localtime(s.starts_at).date().isoformat()})


def effect_no_show(s: Session, actor, data) -> None:
    """RG04 a missed session is charged (P02) unless disabled."""
    if _p("no_show.charged", s.entity_id):
        _consume_or_bill(s, actor, s.file.discipline.session_price, _("Missed session %(t)s") % {
            "t": timezone.localtime(s.starts_at).date().isoformat()})


def guard_cancel(s: Session, actor, data) -> None:
    """RG05 cancelling is free only P03 hours ahead; later it is a no-show."""
    hours = int(_p("cancel.notice_hours", s.entity_id))
    require(s.starts_at - timezone.now() >= dt.timedelta(hours=hours), "RG05",
            _("Less than %(h)s hours before the session: record it as missed.") % {"h": hours})


def balance(f: ClientFile, actor=None, data=None) -> dict:
    """R01 packages and sessions of a client file."""
    return {"file": str(f), "packages": [{"sessions": p.sessions, "used": p.used, "left": p.sessions - p.used}
                                         for p in f.packages.all()],
            "sessions": f.session_set.filter(status="done").count(),
            "missed": f.session_set.filter(status="no_show").count()}
