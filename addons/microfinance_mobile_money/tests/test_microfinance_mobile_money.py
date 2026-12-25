"""Add-on microfinance_mobile_money: RG01–RG04."""
import datetime as dt
from decimal import Decimal as D

import pytest
from django.core.exceptions import ValidationError

from addons.microfinance_mobile_money import services as s
from addons.microfinance_mobile_money.models import RepaymentRequest as R
from modules.microfinance.models import Repayment
from modules.microfinance.tests.test_microfinance import disbursed, loan, w  # noqa: F401 — fixture
from modules.payments import services as pay
from modules.payments.defaults import install as install_payments
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


@pytest.fixture
def mw(w):  # noqa: F811
    install_payments(w.a)
    w.member.contact.phone = "699001122"
    w.member.contact.save()
    w.loan = disbursed(w)
    return w


def test_rg01_rg02_link_for_next_instalment_reused(mw):
    first = mw.loan.schedule.order_by("n").first()
    req = s.request_link(mw.loan, actor=mw.manager)
    assert req.amount == first.due and req.due_date == first.due_date and "/payer/" in req.link
    assert req.payment.source == "microfinance_mm" and req.payment.status == "pending"
    assert req.sms_state == "sent"                                              # RG04
    assert s.request_link(mw.loan, actor=mw.manager).pk == req.pk               # same amount: same link
    late = first.due_date + dt.timedelta(days=10)                               # penalties now: new amount
    req2 = s.request_link(mw.loan, on=late)
    assert req2.pk != req.pk and req2.amount > req.amount
    req.refresh_from_db()
    req.payment.refresh_from_db()
    assert req.state == "cancelled" and req.payment.status == "cancelled"


def test_rg03_confirmation_books_the_repayment_once(mw, django_capture_on_commit_callbacks):
    req = s.request_link(mw.loan, actor=mw.manager)
    with django_capture_on_commit_callbacks(execute=True):
        pay.confirm_payment(payment=req.payment, actor=mw.admin, reference="MP-123")
    req.refresh_from_db()
    assert req.state == "repaid" and req.repayment.channel == "mobile" and req.repayment.amount == req.amount
    assert s.settle(req).repayment_id == req.repayment_id and Repayment.objects.filter(loan=mw.loan).count() == 1


def test_rg03_refused_by_microfinance_kept_to_settle(mw, django_capture_on_commit_callbacks):
    req = s.request_link(mw.loan, actor=mw.manager)
    R.objects.filter(pk=req.pk).update(amount=D("99999999"))
    req.payment.amount = D("99999999")
    req.payment.save(update_fields=["amount"])
    with django_capture_on_commit_callbacks(execute=True):
        pay.confirm_payment(payment=req.payment, actor=mw.admin, reference="MP-124")
    req.refresh_from_db()
    assert req.state == "failed" and req.error


def test_rules_and_api(mw):
    with pytest.raises(ValidationError):
        s.request_link(loan(mw))                                                  # not disbursed
    api = client(mw.manager)
    r = api.post(f"/api/v1/microfinance_mobile_money/loans/{mw.loan.pk}/link")
    assert r.status_code == 200, r.content
    data = api.get(f"/api/v1/microfinance_mobile_money/requests?entity={mw.a.pk}").json()
    assert data["open"] == 1 and data["items"][0]["loan"] == mw.loan.number
