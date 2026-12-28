"""attendance_workflow: RG01–RG04."""
import datetime as dt
from decimal import Decimal

import pytest

from addons.attendance_workflow import services as s
from addons.attendance_workflow.models import Approval, Rule
from modules.attendance.models import LeaveRequest
from modules.attendance.services import leave
from modules.attendance.tests.conftest import company  # noqa: F401 — fixture reused
from modules.attendance.tests.test_smoke import cp, credit, next_workday
from omni.sector import RuleError
from omni.testing import PositionFactory, holder

pytestmark = pytest.mark.django_db


def _approve_all(company, req):  # noqa: F811
    req = leave.approve(actor=company.fin_line, req=req)
    if leave.needs_hr(req):
        req = leave.approve(actor=company.hr2, req=req)
    return req


def test_extra_level_blocks_until_director(company, django_capture_on_commit_callbacks):  # noqa: F811
    dg = holder(PositionFactory(unit=company.finance, title="Directeur général"), "attendance_workflow.operate")
    Rule.objects.create(entity=company.hq, name="Direction générale", min_days=Decimal("3"), approver=dg)
    credit(company, company.alice)
    start = next_workday(30)
    end = start + dt.timedelta(days=6)
    with django_capture_on_commit_callbacks(execute=True):
        long_req, _w = leave.create_request(actor=company.alice_user, employee=company.alice,
                                            data={"absence_type": cp(company), "starts_on": start, "ends_on": end})
    a = Approval.objects.get(request=long_req)
    assert a.state == "pending" and a.approver == dg
    with pytest.raises(RuleError, match="RG02"):
        _approve_all(company, long_req)
    long_req.refresh_from_db()
    assert long_req.status != LeaveRequest.Status.APPROVED

    with pytest.raises(RuleError, match="RG03"):
        s.approve(a, actor=company.manager)
    with pytest.raises(RuleError, match="RG03"):
        s.refuse(a, actor=dg)
    s.approve(a, actor=dg, note="OK")
    long_req.refresh_from_db()
    assert _approve_all(company, long_req).status == LeaveRequest.Status.APPROVED

    with django_capture_on_commit_callbacks(execute=True):  # short request: no extra level
        short, _w = leave.create_request(actor=company.alice_user, employee=company.alice,
                                         data={"absence_type": cp(company), "starts_on": next_workday(60),
                                               "ends_on": next_workday(60)})
    assert not Approval.objects.filter(request=short).exists()
