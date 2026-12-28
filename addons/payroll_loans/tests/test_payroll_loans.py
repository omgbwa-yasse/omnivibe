"""payroll_loans: RG01–RG05, deduction on the payslip, repayment at closing."""
from decimal import Decimal

import pytest

from addons.payroll_loans import services as s
from addons.payroll_loans.models import Installment, Loan
from modules.attendance.tests.conftest import company  # noqa: F401 — fixture reused
from modules.payroll.services import period
from modules.payroll.tests.conftest import month_back, pay  # noqa: F401 — fixtures reused
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_loan_deducted_and_repaid(pay, django_capture_on_commit_callbacks):  # noqa: F811
    start = month_back(3)
    too_big = Loan.objects.create(entity=pay.hq, employee=pay.alice, principal=300000, installment=100000,
                                  first_month=start)
    with pytest.raises(RuleError, match="RG01"):  # 100 000 > 33 % of 250 000
        s.approve(too_big)
    loan = Loan.objects.create(entity=pay.hq, employee=pay.alice, principal=60000, installment=40000,
                               first_month=start)
    s.approve(loan)
    assert loan.state == "active" and loan.number.startswith("PRET-")
    with pytest.raises(RuleError, match="RG02"):
        s.approve(Loan.objects.create(entity=pay.hq, employee=pay.alice, principal=50000, installment=10000,
                                      first_month=start))
    adv = Loan.objects.create(entity=pay.hq, employee=pay.bob, kind="advance", principal=50000, installment=40000,
                              first_month=start)
    with pytest.raises(RuleError, match="RG01"):  # an advance is repaid at once
        s.approve(adv)

    per = period.open_period(actor=pay.clerk, entity_id=pay.hq.pk, year=start.year, month=start.month)
    assert s.post_period(per) == 1 and s.post_period(per) == 0
    period.calculate(actor=pay.clerk, period=per)
    slip = per.payslips.get(employee=pay.alice)
    assert slip.lines.filter(code="PRET", amount=Decimal("40000")).exists()
    with pytest.raises(RuleError, match="RG05"):
        Installment.objects.filter(loan=loan).update(state="deducted")
        s.cancel(loan)
    Installment.objects.filter(loan=loan).update(state="planned")

    period.validate(actor=pay.pay_manager, period=per)
    with django_capture_on_commit_callbacks(execute=True):
        period.close(actor=pay.pay_manager, period=per)
    loan.refresh_from_db()
    assert loan.repaid == 40000 and loan.state == "active" and loan.balance == 20000
    assert s.schedule(loan)[0]["amount"] == "20000.00"
