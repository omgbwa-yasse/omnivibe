"""A town hall: SG (secretariat rights, entity), head of the technical unit (unit rights), two agents,
the mayor, and an outsider in another entity. Time zone P11 = Africa/Douala (UTC+1)."""
from __future__ import annotations

import datetime as dt
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from modules.calendar import permissions as P
from modules.calendar.services import calendar as svc
from omni.core import settings as st
from omni.core.models import Grant
from omni.testing import EntityFactory, PositionFactory, UnitFactory, UserFactory, holder

DOUALA = ZoneInfo("Africa/Douala")


@pytest.fixture(autouse=True)
def english():
    from django.utils import translation
    with translation.override("en"):
        yield


def at(days: int, hour: float = 10, minutes: int = 0) -> dt.datetime:
    """A time `days` from today, wall clock of Douala."""
    d = timezone.localdate() + dt.timedelta(days=days)
    return dt.datetime.combine(d, dt.time(int(hour), int(hour % 1 * 60) + minutes), tzinfo=DOUALA)


@pytest.fixture
def hall(db):
    entity = EntityFactory(name="Mairie de Douala 1er")
    other = EntityFactory(name="Mairie de Yaoundé 2e")
    sg_unit = UnitFactory(entity=entity, name="Secrétariat général")
    tech = UnitFactory(entity=entity, name="Service technique")
    sg = holder(PositionFactory(unit=sg_unit, title="Secrétaire général"),
                *[p for p in P.ALL if p != P.VIEW_PRIVATE])
    head_pos = PositionFactory(unit=tech, title="Chef du service technique")
    head = holder(head_pos, P.VIEW, P.ADD)
    for perm in (P.CHANGE, P.CANCEL, P.MANAGE, P.REPORT):
        Grant.objects.create(position=head_pos, permission=perm, scope=Grant.Scope.UNIT)
    agent = holder(PositionFactory(unit=tech, title="Technicien"), P.VIEW, P.ADD)
    clerk = holder(PositionFactory(unit=sg_unit, title="Agent du courrier"), P.VIEW, P.ADD)
    mayor = holder(PositionFactory(unit=sg_unit, title="Maire"), P.VIEW, P.ADD, P.REPORT)
    reader = holder(PositionFactory(unit=sg_unit, title="Stagiaire"))           # no calendar right
    outsider = holder(PositionFactory(unit=UnitFactory(entity=other)), *P.ALL)
    root = UserFactory(is_superuser=True)
    st.set_setting("calendar", "timezone", "Africa/Douala", actor=root, target_id=entity.pk)
    svc.install_default_categories(entity.pk)

    def make(actor=None, title="Réunion de service", start=None, end=None, **kw):
        start = start or at(1, 10)
        return svc.create_event(actor=actor or sg, entity_id=entity.pk, title=title, start=start,
                                end=end or start + dt.timedelta(hours=1), **kw)

    return SimpleNamespace(entity=entity, other=other, sg_unit=sg_unit, tech=tech, sg=sg, head=head, agent=agent,
                           clerk=clerk, mayor=mayor, reader=reader, outsider=outsider, root=root, make=make)


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    client.credentials(HTTP_ACCEPT_LANGUAGE="en")       # messages are asserted in English
    return client
