"""Reuse the Douala company of module 33 and add the training positions and defaults."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from modules.attendance.tests.conftest import api_as, company, events  # noqa: F401 — fixtures reused
from modules.hr import permissions as H
from modules.training import defaults
from modules.training import permissions as P
from modules.training.models import Course, Skill, SkillFamily
from omni.core.models import Assignment, Grant
from omni.testing import PositionFactory, holder


@pytest.fixture
def trn(company):  # noqa: F811
    hq = company.hq
    defaults.install(hq.pk)
    officer = holder(PositionFactory(unit=company.finance, title="Responsable formation"),
                     *P.DEFAULT_POSITIONS["training_officer"], H.VIEW)
    admin = holder(PositionFactory(unit=company.finance, title="Administrateur formation"),
                   *P.DEFAULT_POSITIONS["training_admin"])
    # Unit manager of Finance (alice, carol) with the training rights of a line manager.
    mgr = holder(PositionFactory(unit=company.finance, title="Chef de service finance"), H.VIEW,
                 *P.DEFAULT_POSITIONS["line_manager"], scope=Grant.Scope.UNIT)
    for user in (company.alice_user, company.bob_user):
        pos = Assignment.objects.filter(user=user).first().position
        for p in P.DEFAULT_POSITIONS["employee"]:
            Grant.objects.create(position=pos, permission=p, scope=Grant.Scope.UNIT)
    tech = SkillFamily.objects.get(entity=hq, code="TECH")
    excel = Skill.objects.create(entity=hq, code="EXCEL", name="Excel", family=tech)
    sap = Skill.objects.create(entity=hq, code="SAP", name="SAP", family=tech)
    course = Course.objects.create(entity=hq, code="XL2", name="Excel avancé", hours=14)
    course.skill_targets.create(skill=excel, level=3)
    return SimpleNamespace(**vars(company), trn_officer=officer, trn_admin=admin, mgr=mgr, excel=excel, sap=sap,
                           course=course)
