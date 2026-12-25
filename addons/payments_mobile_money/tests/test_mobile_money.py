"""Add-on payments_mobile_money: link, customer page, demo operator, confirmation in Payments, safety."""
import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.test import Client
from django.utils import timezone

from addons.payments_mobile_money import services as mm
from addons.payments_mobile_money.models import MobileMoneyRequest
from modules.payments.models import Payment
from modules.payments.tests.test_payments import (
    pay,
    w,  # noqa: F401 — fixture
)
from omni.core.models import AuditLog
from omni.core.permissions import PermissionDenied
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


@pytest.fixture
def link(w):  # noqa: F811
    p = pay(w, amount="15000", method="mobile_money", label="Loyer janvier")
    return p, mm.create_link(actor=w.manager, payment=p)


def test_paid_by_the_customer_confirms_the_payment(w, link):  # noqa: F811
    p, req = link
    req = mm.start(req, phone="+237 650 00 00 00", operator="mtn")
    assert req.status == "sent" and req.phone == "+237650000000"
    req = mm.demo_answer(req, True)
    p.refresh_from_db()
    assert req.status == "successful" and p.status == "confirmed" and p.reference == req.provider_ref
    assert AuditLog.objects.filter(action="confirm", object_id=str(p.pk), actor__username=mm.ROBOT).exists()
    assert mm.refresh(req).status == "successful"                      # idempotent


def test_refused_then_retried(w, link):  # noqa: F811
    p, req = link
    req = mm.demo_answer(mm.start(req, phone="237650000000", operator="orange"), False)
    p.refresh_from_db()
    assert req.status == "failed" and p.status == "pending"
    assert mm.start(req, phone="237650000000", operator="orange").status == "sent"


def test_checks(w, link):  # noqa: F811
    p, req = link
    with pytest.raises(ValidationError):
        mm.start(req, phone="12", operator="mtn")
    with pytest.raises(ValidationError):
        mm.start(req, phone="237650000000", operator="inconnu")
    MobileMoneyRequest.objects.filter(pk=req.pk).update(expires_at=timezone.now() - dt.timedelta(minutes=1))
    assert mm.by_token(req.token).status == "expired"
    with pytest.raises(PermissionDenied):
        mm.create_link(actor=w.nobody, payment=p)
    out = pay(w, amount="500", method="cash", direction="out")
    with pytest.raises(ValidationError):
        mm.create_link(actor=w.manager, payment=out)


def test_one_live_link_per_payment(w, link):  # noqa: F811
    p, req = link
    assert mm.create_link(actor=w.manager, payment=p).pk == req.pk


def test_public_page_and_staff_api(w, link):  # noqa: F811
    p, req = link
    web = Client()
    data = web.get(f"/api/v1/pay/{req.token}").json()
    assert data["amount"] == "15000.00" and data["demo"] and data["label"] == "Loyer janvier"
    assert "created_by" not in data
    r = web.post(f"/api/v1/pay/{req.token}", {"phone": "237650000000", "operator": "wave"},
                 content_type="application/json")
    assert r.status_code == 200 and r.json()["status"] == "sent" and r.json()["phone"] == "0000"
    r = web.post(f"/api/v1/pay/{req.token}/demo", {"approve": True}, content_type="application/json")
    assert r.json()["status"] == "successful"
    assert Payment.objects.get(pk=p.pk).status == "confirmed"
    assert web.get("/api/v1/pay/00000000-0000-0000-0000-000000000000").status_code == 422
    staff = client(w.manager).get("/api/v1/payments_mobile_money/links", {"payment": p.pk}).json()
    assert staff[0]["status"] == "successful" and staff[0]["url"].endswith(str(req.token))
    assert client(w.outsider).get("/api/v1/payments_mobile_money/links", {"payment": p.pk}).status_code == 404


def test_callback_reads_back_the_operator(w, link):  # noqa: F811
    p, req = link
    req = mm.start(req, phone="237650000000", operator="mtn")
    Client().post("/api/v1/payments_mobile_money/callback/demo",
                  {"referenceId": req.provider_ref, "status": "SUCCESSFUL"}, content_type="application/json")
    req.refresh_from_db()
    assert req.status == "sent"               # the callback's content is not trusted

