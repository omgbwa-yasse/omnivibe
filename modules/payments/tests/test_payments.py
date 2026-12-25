"""Module 28: rules RG01–RG06, treasury link, workflow, API rights, isolation, contract, defaults."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from modules.payments import services as s
from modules.payments.models import PaymentMethod
from modules.treasury.models import CashAccount
from modules.treasury.services import balance
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world


def api_for(user) -> APIClient:
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")
    return c


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("payments")
    w.till = CashAccount.objects.create(entity=w.a, code="caisse", name="Caisse", kind="cash", currency="XAF",
                                        opening_date=dt.date(2026, 1, 1))
    w.momo = CashAccount.objects.create(entity=w.a, code="momo", name="Mobile money", kind="mobile_money",
                                        currency="XAF", opening_date=dt.date(2026, 1, 1))
    PaymentMethod.objects.filter(entity=w.a, code="cash").update(account=w.till)
    PaymentMethod.objects.filter(entity=w.a, code="mobile_money").update(account=w.momo, fee_rate=Decimal("1.5"))
    w.client = contact(w.a, "Client Ngono", kind="person")
    w.api, w.api_b, w.api_nobody = api_for(w.manager), api_for(w.outsider), api_for(w.nobody)
    return w


def pay(w, amount="10000", method="cash", **kw):
    return s.request_payment(entity_id=w.a.pk, amount=Decimal(amount), method_code=method, actor=w.manager,
                             party_id=w.client.pk, source="courier", source_ref="42", **kw)


def test_contract_and_defaults(w):
    assert_contract("payments")
    assert_defaults_idempotent("payments", w.a)
    assert PaymentMethod.objects.filter(entity=w.a).count() == 5


def test_f01_rg03_number_and_fee(w):
    p = pay(w, "20000", "mobile_money")
    assert p.number.startswith("PAY-") and p.fee == Decimal("300.00") and p.status == "pending"


def test_rg01_limits(w):
    PaymentMethod.objects.filter(entity=w.a, code="cash").update(max_amount=Decimal("5000"))
    with pytest.raises(Exception, match="RG01"):
        pay(w, "6000")


def test_f02_rg04_confirm_records_treasury_movement_net_of_fee(w, django_capture_on_commit_callbacks):
    p = pay(w, "20000", "mobile_money")
    with pytest.raises(Exception, match="RG02"):                # operator reference required
        s.confirm_payment(payment=p, actor=w.manager)
    p = s.confirm_payment(payment=p, actor=w.manager, reference="MP123")
    assert p.status == "confirmed" and p.movement_ref
    assert balance(w.momo) == Decimal("19700.00")
    with pytest.raises(Exception, match="RG05"):                # same operator reference twice
        s.confirm_payment(payment=pay(w, "100", "mobile_money"), actor=w.manager, reference="MP123")


def test_f04_rg06_partial_then_full_refund(w):
    p = s.confirm_payment(payment=pay(w), actor=w.manager)
    s.refund_payment(payment=p, amount=Decimal("4000"), reason="Colis abîmé", actor=w.manager)
    with pytest.raises(Exception, match="RG06"):
        s.refund_payment(payment=p, amount=Decimal("7000"), reason="Trop", actor=w.manager)
    s.refund_payment(payment=p, amount=Decimal("6000"), reason="Annulation", actor=w.manager)
    p.refresh_from_db()
    assert p.status == "refunded" and balance(w.till) == Decimal("0")
    assert s.payments_for(entity_id=w.a.pk, source="courier", source_ref="42")["paid"] == Decimal("0")


def test_forbidden_transitions_and_rights(w):
    p = s.confirm_payment(payment=pay(w), actor=w.manager)
    with pytest.raises(InvalidTransition):
        s.confirm_payment(payment=p, actor=w.manager)
    with pytest.raises(PermissionDenied):
        s.request_payment(entity_id=w.a.pk, amount=Decimal("1"), method_code="cash", actor=w.nobody)


def test_api_flow_rights_and_isolation(w):
    method = PaymentMethod.objects.get(entity=w.a, code="cash")
    r = w.api.post("/api/v1/payments/payments", {"entity_id": w.a.pk, "method_id": method.pk, "amount": "5000",
                                                 "date": "2026-12-01", "currency": "XAF"}, format="json")
    assert r.status_code == 201, r.json()
    pk = r.json()["id"]
    assert r.json()["number"].startswith("PAY-") and "confirm" in r.json()["allowed_actions"]
    assert w.api.patch(f"/api/v1/payments/payments/{pk}", {"status": "confirmed"},
                       format="json").json()["status"] == "pending"          # status only via the workflow
    assert w.api.post(f"/api/v1/payments/payments/{pk}/confirm", {}, format="json").json()["status"] == "confirmed"
    assert w.api.post(f"/api/v1/payments/payments/{pk}/confirm", {}, format="json").status_code == 409
    assert w.api.delete(f"/api/v1/payments/payments/{pk}").status_code == 409
    assert w.api_nobody.get("/api/v1/payments/payments").json()["total"] == 0
    assert w.api_nobody.post("/api/v1/payments/payments", {"entity_id": w.a.pk}, format="json").status_code == 403
    assert w.api_b.get(f"/api/v1/payments/payments/{pk}").status_code == 404


# ── Refonte 1.0: allocations, receipts, void, cash ceiling, batches ────────────────────────────

def test_rg07_cash_ceiling_from_setting(w):
    from omni.core.settings import set_setting
    set_setting("payments", "cash.max_amount", "50000", actor=w.manager, target_id=w.a.pk)
    with pytest.raises(Exception, match="RG07"):
        pay(w, "60000")
    assert pay(w, "60000", "mobile_money").status == "pending"          # other methods are not limited


def test_rg08_allocations_settle_several_documents(w):
    p = s.request_payment(entity_id=w.a.pk, amount=Decimal("30000"), method_code="cash", actor=w.manager,
                          allocations=[{"source": "sales", "source_ref": "F1", "amount": "20000", "label": "FA-1"},
                                       {"source": "sales", "source_ref": "F2", "amount": "10000"}])
    with pytest.raises(Exception, match="RG08"):
        s.allocate(payment=p, actor=w.manager, source="sales", source_ref="F3", amount="1")
    s.allocate(payment=p, actor=w.manager, source="sales", source_ref="F2", amount="5000")        # replaces
    assert s.payments_for(entity_id=w.a.pk, source="sales", source_ref="F1") == {"paid": 0, "count": 0, "pending": 1}
    s.confirm_payment(payment=p, actor=w.manager)
    assert s.payments_for(entity_id=w.a.pk, source="sales", source_ref="F1")["paid"] == Decimal("20000")
    assert s.payments_for(entity_id=w.a.pk, source="sales", source_ref="F2")["paid"] == Decimal("5000")


def test_rg09_receipts_gapless_and_only_for_income(w):
    a = s.confirm_payment(payment=pay(w), actor=w.manager)
    s.request_payment(entity_id=w.a.pk, amount=Decimal("100"), method_code="cash", actor=w.manager)   # pending
    b = s.confirm_payment(payment=pay(w, "2000"), actor=w.manager)
    out = s.confirm_payment(payment=pay(w, "500", direction="out"), actor=w.manager)
    assert a.receipt_number.startswith("REC-") and int(b.receipt_number[-6:]) == int(a.receipt_number[-6:]) + 1
    assert out.receipt_number == ""
    pdf = s.receipt_pdf(payment=a, actor=w.manager)
    assert pdf.startswith(b"%PDF")
    with pytest.raises(Exception, match="RG09"):
        s.receipt_pdf(payment=out, actor=w.manager)


def test_rg10_void_cancels_treasury_movement(w):
    p = s.confirm_payment(payment=pay(w), actor=w.manager)
    assert balance(w.till) == Decimal("10000.00")
    with pytest.raises(ValidationError):
        s.void_payment(payment=p, actor=w.manager, reason="")
    p = s.void_payment(payment=p, actor=w.manager, reason="Chèque sans provision")
    assert p.status == "voided" and balance(w.till) == Decimal("0")
    q = s.confirm_payment(payment=pay(w), actor=w.manager)
    s.refund_payment(payment=q, amount=Decimal("1000"), reason="Geste", actor=w.manager)
    with pytest.raises(Exception, match="RG10"):
        s.void_payment(payment=q, actor=w.manager, reason="Erreur")


def test_f06_batch_confirms_all_or_nothing(w):
    from modules.payments.models import Payment, PaymentBatch
    from modules.payments.workflows import batch_flow
    b = PaymentBatch.objects.create(entity=w.a, label="Fournisseurs décembre", date=dt.date(2026, 12, 20))
    p1, p2 = pay(w, "1000", direction="out"), pay(w, "2000", "mobile_money", direction="out")
    s.batch_add_action(b, w.manager, {"payment_ids": [p1.pk, p2.pk]})
    s.confirm_payment(payment=pay(w, "50000"), actor=w.manager)                     # funds in the till
    with pytest.raises(Exception, match="RG02"):                                    # p2 needs a reference
        batch_flow.run(b, "confirm", actor=w.manager)
    p1.refresh_from_db()
    assert p1.status == "pending"                                                   # nothing confirmed
    Payment.objects.filter(pk=p2.pk).update(reference="MP-OUT-1")
    PaymentMethod.objects.filter(entity=w.a, code="mobile_money").update(account=w.till)
    b = batch_flow.run(b, "confirm", actor=w.manager)
    assert b.status == "confirmed" and set(b.payments.values_list("status", flat=True)) == {"confirmed"}


def test_api_receipt_and_allocation(w):
    p = s.confirm_payment(payment=pay(w), actor=w.manager)
    r = w.api.get(f"/api/v1/payments/payments/{p.pk}/receipt")
    assert r.status_code == 200 and r["Content-Type"] == "application/pdf"
    assert w.api_b.get(f"/api/v1/payments/payments/{p.pk}/receipt").status_code == 403
    r = w.api.post(f"/api/v1/payments/payments/{p.pk}/allocate", {"source": "rent", "source_ref": "L7",
                                                                    "amount": "4000"}, format="json")
    assert r.status_code == 200 and r.json()["allocated"] == "4000.00"
