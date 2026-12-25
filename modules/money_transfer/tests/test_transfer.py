"""Module 98 v0.2: prices, published rates, limits, KYC, send/pay, wrong codes, expiry, amendment, exchange,
float requests and counts, network, commissions, settlements, reports, API."""
import datetime as dt
from decimal import Decimal as D

import pytest
from django.core.cache import cache
from django.utils import timezone

from country_packs.compliance_aml.models import CustomerDueDiligence
from modules.money_transfer import services as s
from modules.money_transfer.defaults import install
from modules.money_transfer.models import (Agent, CommissionStatement, Corridor, Correspondent, Exchange,
                                           ExchangeRate, FeeBand, Float, FloatMovement, FloatRequest,
                                           IdDocumentType, SavedReceiver, Settlement, TillCount, Transfer,
                                           TransferAmendment)
from modules.money_transfer.workflows import (agent_flow, amendment_flow, count_flow, exchange_flow, request_flow,
                                              settlement_flow, statement_flow, transfer_flow)
from modules.payments.defaults import install as pay_defaults
from omni.core.settings import set_setting
from omni.testing import UserFactory, contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    cache.clear()
    w = world("money_transfer", "payments")
    pay_defaults(w.a)
    install(w.a)
    w.admin = UserFactory(is_superuser=True)
    w.cni = IdDocumentType.objects.get(entity=w.a, code="cni")
    w.dla = Agent.objects.create(entity=w.a, code="DLA", name="Douala", country="CM", can_exchange=True)
    w.abj = Agent.objects.create(entity=w.a, code="ABJ", name="Abidjan", country="CI", commission_share=D("40"))
    w.c = Corridor.objects.create(entity=w.a, code="CM-CI", from_country="CM", to_country="CI", send_currency="XAF",
                                  receive_currency="XOF", max_per_transfer=D("2000000"), payout_methods="cash,mobile")
    FeeBand.objects.create(entity=w.a, corridor=w.c, up_to=D("100000"), fixed=D("1500"))
    FeeBand.objects.create(entity=w.a, corridor=w.c, up_to=D("2000000"), fixed=D("1000"), percent=D("2"))
    for base, quote, mid in (("XAF", "XOF", "1"), ("EUR", "XAF", "655.957")):
        r = ExchangeRate.objects.create(entity=w.a, base=base, quote=quote, mid=D(mid), buy_margin=D("1") if
                                        base == "EUR" else 0, sell_margin=D("1") if base == "EUR" else 0,
                                        valid_from=timezone.now())
        s.publish_rate(r, w.manager)
    Float.objects.create(entity=w.a, agent=w.abj, currency="XOF")
    Float.objects.filter(agent=w.abj).update(balance=D("1000000"))
    w.sender = contact(w.a, "Paul Mbarga")
    CustomerDueDiligence.objects.create(entity=w.a, contact=w.sender, level="enhanced")
    return w


def transfer(w, amount="300000", sender=None, **kw):
    t = Transfer(entity=w.a, corridor=w.c, send_agent=w.dla, sender=sender or w.sender, receiver_name="Koffi",
                 receiver_phone="+225", amount=D(amount), number=f"T{Transfer.objects.count()}", created_by=w.manager,
                 sender_id_type=w.cni, sender_id_number="CM123", **kw)
    s.validate_transfer(t)
    t.save()
    return t


def pay(w, t, code, agent=None):
    return s.pay_out(t, w.manager, {"agent_id": (agent or w.abj).pk, "secret_code": code, "receiver_id_number": "CI1"})


def test_contract_and_defaults(w):
    assert_contract("money_transfer")
    assert_defaults_idempotent("money_transfer", w.a)


def test_rg01_rg02_rg23_prices_limits_kyc(w):
    t = transfer(w)
    assert t.fee == D("7000") and t.payout_amount == D("300000")
    assert s.quote(t)["total"] == D("307000")
    with pytest.raises(Exception, match="RG02"):
        transfer(w, "3000000")
    with pytest.raises(Exception, match="RG02"):
        transfer(w, payout_method="bank")
    with pytest.raises(Exception, match="RG02"):
        transfer(w, payout_method="mobile")
    with pytest.raises(Exception, match="RG23"):
        s.validate_transfer(Transfer(entity=w.a, corridor=w.c, send_agent=w.dla, sender=w.sender, receiver_name="K",
                                     receiver_phone="1", amount=D("1000")))
    w.c.max_per_day = D("500000")
    w.c.save()
    s.send(transfer(w), w.manager)
    with pytest.raises(Exception, match="RG02"):
        transfer(w)


def test_rg03_rg14_published_rates(w):
    draft = ExchangeRate.objects.create(entity=w.a, base="USD", quote="XAF", mid=D("600"), valid_from=timezone.now())
    with pytest.raises(Exception, match="RG03"):
        s.rate_for(w.a.pk, "USD", "XAF")
    with pytest.raises(Exception):
        s.publish_rate(draft, w.outsider)
    s.publish_rate(draft, w.manager)
    assert s.rate_for(w.a.pk, "USD", "XAF") == D("600")
    assert s.rate_for(w.a.pk, "XAF", "USD").quantize(D("0.000001")) == (D(1) / D(600)).quantize(D("0.000001"))
    with pytest.raises(Exception, match="RG14"):
        s.validate_rate(draft)


def test_f02_f03_send_pay_and_commission(w):
    t = transfer(w)
    out = s.send(t, w.manager)
    assert out["status"] == "available" and len(out["secret_code"]) == 8 and out["expires_on"]
    assert SavedReceiver.objects.filter(sender=w.sender).count() == 1
    with pytest.raises(Exception, match="RG08"):
        pay(w, t, out["secret_code"], agent=w.dla)
    t = pay(w, t, out["secret_code"])
    assert t.status == "paid"
    assert Float.objects.get(agent=w.abj).balance == D("700000")
    assert Float.objects.get(agent=w.dla).balance == D("307000")
    assert FloatMovement.objects.filter(float__agent=w.dla, kind="send").exists()
    today = timezone.localdate()
    com = {r["agent"]: r["commission"] for r in s.agent_commissions(entity_id=w.a.pk, start=today, end=today)}
    assert com["ABJ"] == D("1400")


def test_rg07_wrong_codes_block_then_unblock(w):
    t = transfer(w)
    code = s.send(t, w.manager)["secret_code"]
    for left in (2, 1, 0):
        r = pay(w, t, "00000000")
        assert r["paid"] is False and r["attempts_left"] == left
    t.refresh_from_db()
    assert t.blocked and t.attempts.filter(success=False).count() == 3
    with pytest.raises(Exception, match="RG07"):
        pay(w, t, code)
    s.unblock(t, w.manager, {})
    assert pay(w, Transfer.objects.get(pk=t.pk), code).status == "paid"


def test_rg04_float_and_rg06_aml_hold(w):
    big = transfer(w, "1500000")
    code = s.send(big, w.manager)["secret_code"]
    with pytest.raises(Exception, match="RG04"):
        pay(w, big, code)
    other = contact(w.a, "Sans KYC")
    t = transfer(w, "50000", sender=other)
    assert s.send(t, w.manager)["status"] == "on_hold"
    assert [h["number"] for h in s.holds(entity_id=w.a.pk)] == [t.number]
    with pytest.raises(Exception, match="RG06"):
        transfer_flow.run(Transfer.objects.get(pk=t.pk), "release", actor=w.manager)


def test_rg10_cancel_and_rg19_expiry(w):
    t = transfer(w)
    s.send(t, w.manager)
    transfer_flow.run(Transfer.objects.get(pk=t.pk), "cancel", actor=w.manager, data={"reason": "Erreur"})
    assert Float.objects.get(agent=w.dla).balance == 0                    # fee refunded within 30 min
    t2 = transfer(w)
    s.send(t2, w.manager)
    later = timezone.localdate() + dt.timedelta(days=31)
    assert s.daily(entity_id=w.a.pk, on=later)["expired"] == 1
    t2.refresh_from_db()
    assert t2.status == "expired" and s.unpaid(entity_id=w.a.pk)[0]["number"] == t2.number
    t2 = s.refund_expired(t2, w.manager)
    assert t2.refunded == D("300000")                                     # fee kept (P05 off)
    assert Float.objects.get(agent=w.dla).balance == D("7000")
    with pytest.raises(Exception, match="RG19"):
        s.refund_expired(t2, w.manager)


def test_rg20_amendment(w):
    t = transfer(w)
    code = s.send(t, w.manager)["secret_code"]
    t = Transfer.objects.get(pk=t.pk)
    a = TransferAmendment(entity=w.a, transfer=t, new_receiver_name="Awa", reason="Erreur de nom",
                          created_by=w.manager)
    s.validate_amendment(a)
    a.save()
    assert a.fee == D("1000") and a.old_receiver_name == "Koffi"
    with pytest.raises(Exception, match="RG20"):
        amendment_flow.run(a, "apply", actor=w.manager)
    amendment_flow.run(a, "apply", actor=w.admin)
    t.refresh_from_db()
    assert t.receiver_name == "Awa" and Float.objects.get(agent=w.dla).balance == D("308000")
    pay(w, t, code)
    with pytest.raises(Exception, match="RG20"):
        s.validate_amendment(TransferAmendment(entity=w.a, transfer=Transfer.objects.get(pk=t.pk),
                                               new_receiver_name="X", reason="r"))


def test_f05_exchange_rg11_rg12_rg15(w):
    Float.objects.create(entity=w.a, agent=w.dla, currency="XAF")
    Float.objects.filter(agent=w.dla, currency="XAF").update(balance=D("1000000"))
    x = Exchange(entity=w.a, agent=w.dla, customer=w.sender, side="buy", foreign_currency="EUR",
                 foreign_amount=D("100"), created_by=w.manager)
    s.validate_exchange(x)
    x.save()
    assert x.local_amount == D("64940") and x.margin == D("656")
    assert Float.objects.get(agent=w.dla, currency="EUR").balance == D("100")
    with pytest.raises(Exception, match="RG04"):
        s.validate_exchange(Exchange(entity=w.a, agent=w.dla, customer=w.sender, side="sell",
                                     foreign_currency="EUR", foreign_amount=D("500")))
    with pytest.raises(Exception, match="RG15"):
        s.validate_exchange(Exchange(entity=w.a, agent=w.dla, customer=w.sender, side="buy",
                                     foreign_currency="EUR", foreign_amount=D("5")))
    with pytest.raises(Exception, match="RG15"):
        shop = Agent.objects.create(entity=w.a, code="SHOP", name="Boutique", country="CM", kind="sub",
                                    license_number="AG-2")
        s.validate_exchange(Exchange(entity=w.a, agent=shop, customer=w.sender, side="buy",
                                     foreign_currency="EUR", foreign_amount=D("100")))
    with pytest.raises(Exception, match="RG12"):
        s.validate_exchange(Exchange(entity=w.a, agent=w.dla, customer=w.sender, side="buy",
                                     foreign_currency="EUR", foreign_amount=D("9000")))
    exchange_flow.run(x, "cancel", actor=w.manager, data={"reason": "Erreur"})
    assert Float.objects.get(agent=w.dla, currency="XAF").balance == D("1000000")
    assert s.fx_statement(entity_id=w.a.pk, start=timezone.localdate(), end=timezone.localdate()) == []


def test_rg17_float_request_rg18_count(w):
    r = FloatRequest.objects.create(entity=w.a, agent=w.dla, currency="XAF", amount=D("500000"), created_by=w.manager)
    with pytest.raises(Exception, match="RG17"):
        request_flow.run(r, "approve", actor=w.manager)
    request_flow.run(r, "approve", actor=w.admin)
    request_flow.run(FloatRequest.objects.get(pk=r.pk), "execute", actor=w.admin)
    assert Float.objects.get(agent=w.dla, currency="XAF").balance == D("500000")
    with pytest.raises(Exception, match="RG18"):
        s.validate_count(TillCount(entity=w.a, agent=w.dla, currency="XAF", date=timezone.localdate(),
                                   counted=D("499000")))
    c = TillCount(entity=w.a, agent=w.dla, currency="XAF", date=timezone.localdate(), counted=D("499000"),
                  note="Billet faux", created_by=w.manager)
    s.validate_count(c)
    c.save()
    assert c.difference == D("-1000")
    with pytest.raises(Exception, match="RG18"):
        count_flow.run(c, "validate", actor=w.manager)
    count_flow.run(c, "validate", actor=w.admin)
    assert Float.objects.get(agent=w.dla, currency="XAF").balance == D("499000")


def test_rg24_network(w):
    sub = Agent(entity=w.a, code="SUB", name="Boutique", country="CM", kind="sub", parent=w.dla)
    with pytest.raises(Exception, match="RG24"):
        s.validate_agent(sub)
    sub.license_number = "AG-1"
    s.validate_agent(sub)
    sub.save()
    agent_flow.run(sub, "suspend", actor=w.manager, data={"reason": "Contrôle"})
    sub.refresh_from_db()
    assert not sub.is_active
    with pytest.raises(Exception, match="RG02"):
        s.validate_transfer(Transfer(
            entity=w.a, corridor=w.c, send_agent=sub, sender=w.sender, receiver_name="K", receiver_phone="1",
            amount=D("1000"), sender_id_type=w.cni, sender_id_number="1"))
    with pytest.raises(Exception, match="RG24"):
        agent_flow.run(w.abj, "terminate", actor=w.manager, data={"reason": "Fin"})
    w.dla.contract_end = timezone.localdate() - dt.timedelta(days=1)
    w.dla.save()
    assert s.daily(entity_id=w.a.pk)["agents_suspended"] == 1


def test_rg21_statement_rg22_settlement(w):
    corr = Correspondent.objects.create(entity=w.a, code="PART", name="Partenaire", country="CI",
                                        fee_share=D("30"))
    w.c.correspondent = corr
    w.c.save()
    t = transfer(w)
    s.send(t, w.manager)
    s.mark_paid_abroad(Transfer.objects.get(pk=t.pk), w.manager, {"reference": "P-77"})
    today = timezone.localdate()
    st = CommissionStatement.objects.create(entity=w.a, agent=w.dla, start=today, end=today, created_by=w.manager)
    assert s.compute_statement(st, w.manager)["total"] == D("0")          # DLA share 0 %
    w.dla.commission_share = D("50")
    w.dla.save()
    st.refresh_from_db()
    assert s.compute_statement(st, w.manager)["total"] == D("1225")       # 7000 × 70 % / 2 × 50 %
    with pytest.raises(Exception, match="RG21"):
        statement_flow.run(st, "approve", actor=w.manager)
    statement_flow.run(st, "approve", actor=w.admin)
    with pytest.raises(Exception, match="RG21"):
        s.validate_statement(CommissionStatement(entity=w.a, agent=w.dla, start=today, end=today))
    se = Settlement.objects.create(entity=w.a, correspondent=corr, start=today, end=today, created_by=w.manager)
    out = s.compute_settlement(se, w.manager)
    assert out == {"transfers": 1, "net": D("302100")}
    settlement_flow.run(se, "confirm", actor=w.manager)
    with pytest.raises(Exception, match="RG22"):
        settlement_flow.run(Settlement.objects.get(pk=se.pk), "settle", actor=w.manager)
    settlement_flow.run(Settlement.objects.get(pk=se.pk), "settle", actor=w.manager, data={"reference": "VIR-1"})


def test_reports_and_settings(w):
    s.send(transfer(w), w.manager)
    for code in s.REPORTS:
        s.run_report(code, entity_id=w.a.pk, actor=w.manager, data={})
    with pytest.raises(Exception):
        s.run_report("R01", entity_id=w.a.pk, actor=w.outsider)
    assert s.volumes(entity_id=w.a.pk, start=timezone.localdate(), end=timezone.localdate())[0]["count"] == 1
    set_setting("money_transfer", "kyc.sender_id_from", "500000", actor=w.admin, target_id=w.a.pk)
    cache.clear()
    s.validate_transfer(Transfer(entity=w.a, corridor=w.c, send_agent=w.dla, sender=w.sender, receiver_name="K",
                                 receiver_phone="1", amount=D("1000")))


def test_api(w):
    r = w.api.get("/api/v1/money_transfer/transfers")
    assert r.status_code == 200
    assert w.api.get("/api/v1/money_transfer/reports/r02", {"entity": w.a.pk}).status_code == 200
