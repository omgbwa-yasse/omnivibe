"""A maintenance company: a dispatcher, two technicians (one electrician), a salesperson, an outsider."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal
from types import SimpleNamespace

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from modules.contacts.models import Contact
from modules.field_service import defaults
from modules.field_service import permissions as P
from modules.field_service.models import FailureReason, ServiceSite, ServiceType
from modules.field_service.services import interventions as svc
from modules.field_service.services import resources as res
from omni.core.models import Grant
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder


@pytest.fixture
def co(db):
    ent = EntityFactory(name="Clim Services", code="CLS")
    other = EntityFactory(name="Autre", code="AUT")
    north = UnitFactory(entity=ent, name="Agence Nord")
    south = UnitFactory(entity=ent, name="Agence Sud")
    defaults.install(ent)
    defaults.install(other)
    boss = holder(PositionFactory(unit=north, title="Responsable SAV"), *P.ALL)
    dispatcher = holder(PositionFactory(unit=north, title="Planificatrice"), P.REQUEST, P.VIEW, P.DISPATCH,
                        P.MANAGE, P.REPORT)
    paul = holder(PositionFactory(unit=north, title="Technicien"), P.EXECUTE, P.REQUEST, scope=Grant.Scope.UNIT)
    eric = holder(PositionFactory(unit=south, title="Électricien"), P.EXECUTE, P.REQUEST, scope=Grant.Scope.UNIT)
    south_disp = holder(PositionFactory(unit=south, title="Chef d'agence Sud"), P.VIEW, P.DISPATCH,
                        scope=Grant.Scope.UNIT)
    sales = holder(PositionFactory(unit=north, title="Commercial"), P.REQUEST)
    outsider = holder(PositionFactory(unit=UnitFactory(entity=other, name="X")), *P.ALL)
    for user, unit, skills in ((paul, north, ["froid"]), (eric, south, ["froid", "electricite"])):
        res.save_technician(actor=boss, entity_id=ent.id, user_id=user.pk, unit_id=unit.id, skills=skills)
    customer = Contact.objects.create(entity=ent, kind="company", name="Pharmacie du Centre", phone="+237 600 00 00")
    site = ServiceSite.objects.create(entity=ent, customer=customer, name="Officine", city="Douala",
                                      address="12 rue de la Joie", latitude=Decimal("4.050000"),
                                      longitude=Decimal("9.700000"), phone="+237 699 11 22")
    repair = ServiceType.objects.get(entity=ent, code="repair")
    install = ServiceType.objects.get(entity=ent, code="installation")
    absent = FailureReason.objects.get(entity=ent, code="absent")

    def request(actor=None, **kw):
        kw.setdefault("title", "Climatiseur en panne")
        kw.setdefault("type_id", repair.id)
        kw.setdefault("site_id", site.id)
        return svc.request_intervention(actor=actor or sales, entity_id=kw.pop("entity_id", ent.id),
                                        customer_id=customer.id, **kw)

    def at(hour: int, day: int = 1) -> dt.datetime:
        d = timezone.localdate() + dt.timedelta(days=day)
        return timezone.make_aware(dt.datetime.combine(d, dt.time(hour)))

    def scheduled(tech=None, hour=9, **kw):
        i = request(**kw)
        return svc.schedule_intervention(actor=dispatcher, intervention=i, technician_id=(tech or paul).pk,
                                         start=at(hour))

    checklist = {"safety": True, "cause": "Condensateur HS", "tested": True}
    return SimpleNamespace(ent=ent, other=other, north=north, south=south, boss=boss, dispatcher=dispatcher,
                           paul=paul, eric=eric, south_disp=south_disp, sales=sales, outsider=outsider,
                           customer=customer, site=site, repair=repair, install=install, absent=absent,
                           request=request, at=at, scheduled=scheduled, checklist=checklist)


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.fixture(autouse=True)
def english():
    """Messages are asserted in English; the French catalogue has its own test."""
    from django.utils import translation
    with translation.override("en"):
        yield
