"""A ministry: a director, a manager of the IT unit (sub-unit of the direction), an employee, an outsider,
and two test indicators (a stock and a flow) registered for the duration of each test."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from rest_framework.test import APIClient

from modules.dashboards import permissions as P
from omni import indicators
from omni.core.models import Grant
from omni.indicators import Indicator, Value
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

STATE = {"stock": 5, "flow": {}, "fail": False}


def _stock(*, entity_id, start, end):
    if STATE["fail"]:
        raise RuntimeError("boom")
    return Value(STATE["stock"], series=[("a", 2), ("b", 3)], rows=[{"k": "a", "v": 2}, {"k": "b", "v": 3}])


def _flow(*, entity_id, start, end):
    return Value(STATE["flow"].get(start, 10))


@pytest.fixture(autouse=True)
def test_indicators():
    STATE.update(stock=5, flow={}, fail=False)
    indicators.register(Indicator("test.backlog", "test", "Backlog", "dashboards.alerts", _stock, direction="down",
                                  shapes=("kpi", "trend", "bar", "line", "table"), stock=True))
    indicators.register(Indicator("test.sales", "test", "Sales", "dashboards.use", _flow))
    yield STATE
    indicators.unregister("test.backlog")
    indicators.unregister("test.sales")


@pytest.fixture
def org(db):
    ent = EntityFactory(name="Ministère des Finances", code="MINFI")
    other = EntityFactory(name="Ministère de la Santé", code="MINSANTE")
    direction = UnitFactory(entity=ent, name="Direction")
    it = UnitFactory(entity=ent, name="Informatique", parent=direction)
    hr = UnitFactory(entity=ent, name="Ressources humaines")
    boss = holder(PositionFactory(unit=direction, title="Directeur"), *P.ALL)
    manager = holder(PositionFactory(unit=it, title="Chef informatique"), P.USE, P.SHARE, P.ALERTS)
    employee = holder(PositionFactory(unit=it, title="Technicien"), P.USE)
    clerk = holder(PositionFactory(unit=hr, title="Assistant RH"), P.USE, scope=Grant.Scope.UNIT)
    outsider = holder(PositionFactory(unit=UnitFactory(entity=other, name="IT")), *P.ALL)
    return SimpleNamespace(ent=ent, other=other, direction=direction, it=it, hr=hr, boss=boss, manager=manager,
                           employee=employee, clerk=clerk, outsider=outsider)


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client
