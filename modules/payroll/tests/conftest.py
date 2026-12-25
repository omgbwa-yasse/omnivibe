"""Reuse the Douala company of module 33 and add the payroll positions, the pack and the employer registration."""
from __future__ import annotations

import datetime as dt
from types import SimpleNamespace

import pytest
from django.utils import timezone

from modules.attendance.tests.conftest import api_as, company  # noqa: F401 — fixture reused
from modules.hr import permissions as H
from modules.payroll import defaults
from modules.payroll import permissions as P
from modules.payroll.models import EmployerRegistration
from omni.core.settings import set_setting
from omni.testing import PositionFactory, UserFactory, holder

TODAY = timezone.localdate()


def month_back(n: int) -> dt.date:
    """First day of the month `n` months before the current one."""
    y, mth = TODAY.year, TODAY.month - n
    while mth <= 0:
        y, mth = y - 1, mth + 12
    return dt.date(y, mth, 1)


@pytest.fixture
def pay(company):  # noqa: F811
    defaults.install(company.hq.pk)
    EmployerRegistration.objects.filter(entity=company.hq).update(social_number="CNPS-001", tax_id="M0123",
                                                                   family_regime="general", risk_class="A")
    clerk = holder(PositionFactory(unit=company.finance, title="Gestionnaire paie"),
                   *P.DEFAULT_POSITIONS["payroll_clerk"], H.VIEW)
    manager = holder(PositionFactory(unit=company.finance, title="Responsable paie"),
                     *P.DEFAULT_POSITIONS["payroll_manager"], H.VIEW)
    admin = holder(PositionFactory(unit=company.finance, title="Administrateur paie"),
                   *P.DEFAULT_POSITIONS["payroll_admin"])
    root = UserFactory(is_superuser=True)
    set_setting("payroll", "import.require_closed_attendance", False, actor=root, target_id=company.hq.pk)
    return SimpleNamespace(**vars(company), clerk=clerk, pay_manager=manager, pay_admin=admin, root=root)
