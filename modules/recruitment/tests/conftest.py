"""Reuse the Douala company of module 33 and add the recruitment positions and defaults."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from modules.attendance.tests.conftest import api_as, company, events  # noqa: F401 — fixtures reused
from modules.recruitment import defaults
from modules.recruitment import permissions as P
from modules.recruitment.models import PipelineTemplate, RejectionReason, Requisition, RequisitionReason, Scorecard
from omni.core.models import Grant
from omni.testing import PositionFactory, holder


@pytest.fixture
def rec(company):  # noqa: F811
    hq = company.hq
    defaults.install(hq.pk)
    recruiter = holder(PositionFactory(unit=company.finance, title="Chargé de recrutement"),
                       *P.DEFAULT_POSITIONS["recruiter"])
    recruiter2 = holder(PositionFactory(unit=company.finance, title="Chargé de recrutement 2"),
                        *P.DEFAULT_POSITIONS["recruiter"])
    director = holder(PositionFactory(unit=company.finance, title="Directeur général"),
                      *P.DEFAULT_POSITIONS["recruitment_director"])
    admin = holder(PositionFactory(unit=company.finance, title="Administrateur recrutement"),
                   *P.DEFAULT_POSITIONS["recruitment_admin"])
    boss = holder(PositionFactory(unit=company.finance, title="Chef comptable"),
                  *P.DEFAULT_POSITIONS["line_manager"], scope=Grant.Scope.UNIT)
    juror = holder(PositionFactory(unit=company.tech, title="Ingénieur"))
    return SimpleNamespace(
        **vars(company), recruiter=recruiter, recruiter2=recruiter2, director=director, rec_admin=admin, boss=boss,
        juror=juror, pipeline=PipelineTemplate.objects.get(entity=hq, code="STANDARD"),
        scorecard=Scorecard.objects.get(entity=hq, code="STANDARD"),
        creation=RequisitionReason.objects.get(entity=hq, code="CREATION"),
        profile=RejectionReason.objects.get(entity=hq, code="PROFILE"), Requisition=Requisition)
