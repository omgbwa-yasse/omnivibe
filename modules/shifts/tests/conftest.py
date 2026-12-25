"""Reuse the Douala company of module 33 (units, employees with accounts, managers) and add the planning posts."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from rest_framework.test import APIClient

from modules.attendance.tests.conftest import company  # noqa: F401 — fixture reused
from modules.hr import permissions as H
from modules.shifts import defaults
from modules.shifts import permissions as P
from modules.shifts.models import Team, TeamMember
from omni.core.models import Grant
from omni.testing import PositionFactory, holder


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.fixture
def world(company):  # noqa: F811
    defaults.install(company.hq.pk)
    planner = holder(PositionFactory(unit=company.finance, title="Planificateur"), *P.DEFAULT_POSITIONS["planner"],
                     H.VIEW, scope=Grant.Scope.UNIT)
    hrm = holder(PositionFactory(unit=company.finance, title="RRH planning"), *P.DEFAULT_POSITIONS["hr_manager"],
                 P.ADMIN, P.MANAGE_REFERENCE, H.VIEW)
    team = Team.objects.create(entity=company.hq, code="EQA", name="Équipe A", unit=company.finance)
    for e in (company.alice, company.carol):
        TeamMember.objects.create(team=team, employee=e)
    return SimpleNamespace(**vars(company), planner=planner, hrm=hrm, team=team)
