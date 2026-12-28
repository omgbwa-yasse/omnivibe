"""payroll_portal: RG01–RG03."""
import pytest

from addons.payroll_portal.models import PayslipRead
from modules.attendance.tests.conftest import company  # noqa: F401 — fixture reused
from modules.payroll.services import period
from modules.payroll.tests.conftest import month_back, pay  # noqa: F401 — fixtures reused
from omni.testing import PositionFactory, holder
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


def test_own_closed_payslips_only(pay, django_capture_on_commit_callbacks):  # noqa: F811
    start = month_back(2)
    per = period.open_period(actor=pay.clerk, entity_id=pay.hq.pk, year=start.year, month=start.month)
    period.calculate(actor=pay.clerk, period=per)
    alice = client(pay.alice_user)
    assert alice.get("/api/v1/payroll_portal/me/payslips").json()["data"] == []  # RG01: not closed yet
    period.validate(actor=pay.pay_manager, period=per)
    with django_capture_on_commit_callbacks(execute=True):
        period.close(actor=pay.pay_manager, period=per)

    rows = alice.get("/api/v1/payroll_portal/me/payslips").json()["data"]
    assert len(rows) == 1 and rows[0]["read_at"] is None
    sid = rows[0]["id"]
    r = alice.get(f"/api/v1/payroll_portal/me/payslips/{sid}/pdf")
    assert r.status_code == 200 and r["Content-Type"] == "application/pdf" and r.content[:4] == b"%PDF"
    alice.get(f"/api/v1/payroll_portal/me/payslips/{sid}/pdf")
    assert PayslipRead.objects.get(payslip_id=sid).count == 2
    assert client(pay.bob_user).get(f"/api/v1/payroll_portal/me/payslips/{sid}/pdf").status_code == 404

    summ = alice.get(f"/api/v1/payroll_portal/me/summary?year={start.year}").json()
    assert summ["payslips"] == 1 and float(summ["net"]) == float(rows[0]["net"])

    hr = holder(PositionFactory(unit=pay.finance, title="Paie lecture"), "payroll_portal.view")
    reads = client(hr).get(f"/api/v1/payroll_portal/reads?period={per.pk}").json()["data"]
    assert any(r["read_at"] for r in reads) and any(not r["read_at"] for r in reads)
    assert alice.get(f"/api/v1/payroll_portal/reads?period={per.pk}").status_code == 403
