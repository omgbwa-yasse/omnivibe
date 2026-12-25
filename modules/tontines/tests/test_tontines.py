"""Module 99 v0.2: constitution and bureau, sessions with quorum, contributions, fines and debts, beneficiary by
order and auction, payout net of debts, hand transfers and rank swaps, exclusion, loans, aid, closing, renewal."""
import datetime as dt
from decimal import Decimal as D

import pytest
from django.core.cache import cache
from django.utils import timezone

from modules.tontines import services as s
from modules.tontines.defaults import install
from modules.tontines.models import (AidRequest, AidType, Debt, HandTransfer, Loan, Officer, Payout, Penalty,
                                     RankSwap, Session, Tontine, TontineMember)
from modules.tontines.workflows import (aid_flow, loan_flow, member_flow, payout_flow, session_flow, swap_flow,
                                        tontine_flow, transfer_flow)
from omni.core.settings import set_setting
from omni.testing import UserFactory, contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world

TODAY = timezone.localdate()


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    cache.clear()
    w = world("tontines")
    install(w.a)
    w.admin = UserFactory(is_superuser=True)
    w.t = Tontine.objects.create(entity=w.a, code="NJANGI", name="Njangi du quartier", share_amount=D("10000"),
                                 late_penalty=D("1000"), absence_penalty=D("2000"), solidarity_amount=D("500"),
                                 start_date=TODAY)
    w.g = contact(w.a, "Garant")
    w.m = [TontineMember.objects.create(entity=w.a, tontine=w.t, contact=contact(w.a, f"M{i}"), order=i,
                                        guarantor=w.g, hands=2 if i == 3 else 1, joined_on=TODAY - dt.timedelta(days=400))
           for i in (1, 2, 3)]
    for role, m in (("president", w.m[0]), ("treasurer", w.m[1])):
        Officer.objects.create(entity=w.a, tontine=w.t, member=m, role=role, since=TODAY)
    return w


def start(w):
    return tontine_flow.run(Tontine.objects.get(pk=w.t.pk), "start", actor=w.manager)


def pay_all(w, sess, late=(), skip=()):
    for m in w.m:
        if m in skip:
            continue
        d = sess.date + dt.timedelta(days=2 if m in late else 0)
        s.contribute(sess, w.manager, {"member_id": m.pk, "date": d.isoformat()})


def close(w, sess, actor=None):
    return session_flow.run(Session.objects.get(pk=sess.pk), "close", actor=actor or w.manager)


def test_contract_and_defaults(w):
    assert_contract("tontines")
    assert_defaults_idempotent("tontines", w.a)


def test_rg01_rg21_start(w):
    with pytest.raises(Exception, match="RG21"):
        s.validate_officer(Officer(entity=w.a, tontine=w.t, member=w.m[2], role="president", since=TODAY))
    TontineMember.objects.filter(pk=w.m[1].pk).update(order=1)
    with pytest.raises(Exception, match="RG01"):
        start(w)
    TontineMember.objects.filter(pk=w.m[1].pk).update(order=2)
    Officer.objects.filter(role="treasurer").delete()
    with pytest.raises(Exception, match="RG21"):
        start(w)
    Officer.objects.create(entity=w.a, tontine=w.t, member=w.m[1], role="treasurer", since=TODAY)
    Tontine.objects.filter(pk=w.t.pk).update(entry_fee=D("5000"))
    with pytest.raises(Exception, match="RG01"):
        start(w)
    for m in w.m:
        s.pay_entry_fee(m, w.manager)
    t = start(w)
    assert t.sessions.count() == 4 and t.sessions.get(n=2).date.month != TODAY.month
    assert s.fund_balance(t) == D("15000")
    with pytest.raises(Exception, match="RG01"):
        s.validate_member(TontineMember(entity=w.a, tontine=t, contact=contact(w.a, "Tard"), hands=1))
    t.share_amount = D("20000")
    with pytest.raises(Exception, match="RG01"):
        s.validate_tontine(t)


def test_rg02_rg03_rg05_rg06_rg11_session_cycle(w):
    start(w)
    s1 = w.t.sessions.get(n=1)
    with pytest.raises(Exception, match="RG02"):
        s.contribute(s1, w.manager, {"member_id": w.m[2].pk, "amount": "10000"})   # 2 hands → 20 000
    s.contribute(s1, w.manager, {"member_id": w.m[0].pk})
    with pytest.raises(Exception, match="RG02"):
        s.contribute(s1, w.manager, {"member_id": w.m[0].pk})
    with pytest.raises(Exception, match="RG05"):
        close(w, s1)
    for m in w.m[1:]:
        s.contribute(s1, w.manager, {"member_id": m.pk, "date": (s1.date + dt.timedelta(days=3)).isoformat()})
    s1 = close(w, s1)
    assert s1.beneficiary_id == w.m[0].pk and s1.pot == D("40000")
    assert s.fund_balance(w.t) == D("2000") + D("2000")             # solidarity 4 hands + 2 late fines
    assert Penalty.objects.filter(session=s1, paid=True).count() == 2
    p = Payout.objects.get(session=s1)
    assert p.net == D("40000")
    with pytest.raises(Exception, match="RG11"):
        payout_flow.run(p, "pay", actor=w.manager, data={"method": "mobile"})
    p = payout_flow.run(Payout.objects.get(pk=p.pk), "pay", actor=w.manager, data={"method": "mobile",
                                                                                   "reference": "OM-1"})
    assert p.status == "paid" and p.paid_on == TODAY


def test_rg05_rg19_debts_and_deduction(w):
    start(w)
    set_setting("tontines", "session.close_with_missing", True, actor=w.admin, target_id=w.a.pk)
    cache.clear()
    s1 = w.t.sessions.get(n=1)
    pay_all(w, s1, skip=(w.m[1],))
    close(w, s1)
    debts = Debt.objects.filter(member=w.m[1])
    assert sorted(d.amount for d in debts) == [D("2000"), D("10000")]
    assert s.debt_of(w.m[1]) == D("12000")
    s2 = w.t.sessions.get(n=2)
    pay_all(w, s2)
    s2 = close(w, s2)
    assert s2.beneficiary_id == w.m[2].pk                            # the debtor waits (P08)
    s3 = w.t.sessions.get(n=3)
    pay_all(w, s3)
    s3 = close(w, s3)
    assert s3.beneficiary_id == w.m[2].pk                            # second hand of M3
    s4 = w.t.sessions.get(n=4)
    pay_all(w, s4)
    s4 = close(w, s4)
    p = Payout.objects.get(session=s4)
    assert p.member_id == w.m[1].pk and p.deductions == D("12000") and p.net == D("28000")
    payout_flow.run(p, "pay", actor=w.manager)
    assert s.debt_of(w.m[1]) == 0
    assert s.debts_report(w.t) == []


def test_rg22_quorum(w):
    start(w)
    s1 = w.t.sessions.get(n=1)
    pay_all(w, s1)
    s.record_attendance(s1, w.manager, {"member_id": w.m[0].pk})
    for m in w.m[1:]:
        s.record_attendance(s1, w.manager, {"member_id": m.pk, "presence": "absent"})
    with pytest.raises(Exception, match="RG22"):
        close(w, s1)
    with pytest.raises(Exception, match="RG22"):
        s.record_attendance(s1, w.manager, {"member_id": w.m[1].pk, "presence": "represented"})
    s.record_attendance(s1, w.manager, {"member_id": w.m[1].pk, "presence": "represented", "proxy": "Son épouse"})
    assert close(w, s1).present == 2
    assert {r["member"]: r["rate"] for r in s.attendance_report(w.t)}["M1"] == 100


def test_rg04_rg07_auction_and_guarantor(w):
    Tontine.objects.filter(pk=w.t.pk).update(allocation="auction")
    start(w)
    s1 = w.t.sessions.get(n=1)
    pay_all(w, s1)
    with pytest.raises(Exception, match="RG04"):
        s.bid(s1, w.manager, {"member_id": w.m[1].pk, "amount": "30000"})
    s.bid(s1, w.manager, {"member_id": w.m[2].pk, "amount": "3000"})
    with pytest.raises(Exception, match="RG04"):
        s.bid(s1, w.manager, {"member_id": w.m[1].pk, "amount": "3000"})
    s.bid(s1, w.manager, {"member_id": w.m[1].pk, "amount": "5000"})
    TontineMember.objects.filter(pk=w.m[1].pk).update(guarantor=None)
    with pytest.raises(Exception, match="RG07"):
        close(w, s1)
    TontineMember.objects.filter(pk=w.m[1].pk).update(guarantor=w.m[0].contact)
    s1 = close(w, s1)
    assert s1.beneficiary_id == w.m[1].pk and s1.pot == D("35000")


def test_rg12_hand_transfer_rg13_swap(w):
    start(w)
    newcomer = contact(w.a, "Nouvelle")
    h = HandTransfer.objects.create(entity=w.a, tontine=w.t, member=w.m[2], to_contact=newcomer, price=D("0"),
                                    created_by=w.manager)
    s.validate_hand_transfer(h)
    with pytest.raises(Exception, match="RG12"):
        transfer_flow.run(h, "approve", actor=w.manager)
    transfer_flow.run(h, "approve", actor=w.admin)
    new = TontineMember.objects.get(tontine=w.t, contact=newcomer)
    assert new.hands == 1 and new.order == 3 and TontineMember.objects.get(pk=w.m[2].pk).hands == 1
    r = RankSwap.objects.create(entity=w.a, tontine=w.t, first=w.m[0], second=w.m[1], created_by=w.manager)
    s.validate_swap(r)
    swap_flow.run(r, "approve", actor=w.admin)
    assert TontineMember.objects.get(pk=w.m[0].pk).order == 2 and TontineMember.objects.get(pk=w.m[1].pk).order == 1
    s1 = w.t.sessions.get(n=1)
    s.contribute(s1, w.manager, {"member_id": new.pk})
    for m in w.m:
        s.contribute(s1, w.manager, {"member_id": m.pk})
    assert close(w, s1).beneficiary_id == w.m[1].pk
    with pytest.raises(Exception, match="RG13"):
        s.validate_swap(RankSwap(entity=w.a, tontine=w.t, first=TontineMember.objects.get(pk=w.m[1].pk),
                                 second=TontineMember.objects.get(pk=w.m[0].pk)))


def test_rg14_exclusion_after_payout(w):
    start(w)
    s1 = w.t.sessions.get(n=1)
    pay_all(w, s1)
    close(w, s1)                                                     # M1 served
    m1 = member_flow.run(TontineMember.objects.get(pk=w.m[0].pk), "exclude", actor=w.manager,
                         data={"reason": "Ne cotise plus"})
    assert m1.status == "excluded"
    d = Debt.objects.get(member=m1)
    assert d.amount == D("30000") and d.status == "guarantor"
    s.settle_debts(m1, w.manager, {"amount": "30000", "by_guarantor": True})
    assert Debt.objects.get(pk=d.pk).status == "settled"


def test_rg16_rg17_loans(w):
    s._fund(w.t, "solidarity", D("200000"))
    ln = Loan(entity=w.a, tontine=w.t, member=w.m[0], amount=D("80000"), months=2, created_by=w.manager)
    with pytest.raises(Exception, match="RG16"):
        s.validate_loan(ln)                                          # 30 % of 200 000 = 60 000
    ln.amount = D("60000")
    with pytest.raises(Exception, match="RG16"):
        s.validate_loan(ln)                                          # guarantor from 50 000
    ln.guarantor = w.g
    s.validate_loan(ln)
    ln.save()
    assert ln.interest == D("12000")                                 # 10 % × 2 months
    with pytest.raises(Exception, match="RG16"):
        loan_flow.run(ln, "approve", actor=w.manager)
    loan_flow.run(ln, "approve", actor=w.admin)
    ln = loan_flow.run(Loan.objects.get(pk=ln.pk), "disburse", actor=w.admin)
    assert s.fund_balance(w.t) == D("140000") and ln.due_on
    with pytest.raises(Exception, match="RG17"):
        s.repay_loan(ln, w.manager, {"amount": "99999"})
    ln = s.repay_loan(ln, w.manager, {"amount": "72000"})
    assert ln.status == "repaid" and s.fund_balance(w.t) == D("212000")
    ln2 = Loan(entity=w.a, tontine=w.t, member=w.m[1], amount=D("10000"), created_by=w.manager)
    s.validate_loan(ln2)
    ln2.save()
    loan_flow.run(ln2, "approve", actor=w.admin)
    loan_flow.run(Loan.objects.get(pk=ln2.pk), "disburse", actor=w.admin)
    assert s.daily(entity_id=w.a.pk, on=TODAY + dt.timedelta(days=70))["defaulted_loans"] == 1
    assert Debt.objects.get(member=w.m[1], kind="loan").status == "guarantor"


def test_rg18_aid(w):
    s._fund(w.t, "solidarity", D("60000"))
    death = AidType.objects.get(entity=w.a, code="death")
    a = AidRequest(entity=w.a, tontine=w.t, member=w.m[0], type=death, amount=D("150000"), event_date=TODAY,
                   created_by=w.manager)
    with pytest.raises(Exception, match="RG18"):
        s.validate_aid(a)
    a.amount = D("80000")
    with pytest.raises(Exception, match="RG18"):
        s.validate_aid(a)                                            # document missing
    a.document = "Acte de décès n° 12"
    s.validate_aid(a)
    a.save()
    with pytest.raises(Exception, match="RG18"):
        aid_flow.run(a, "approve", actor=w.manager)
    aid_flow.run(a, "approve", actor=w.admin)
    with pytest.raises(Exception, match="RG18"):
        aid_flow.run(AidRequest.objects.get(pk=a.pk), "pay", actor=w.admin)   # cash box 60 000
    s._fund(w.t, "other", D("40000"), label="Don")
    aid_flow.run(AidRequest.objects.get(pk=a.pk), "pay", actor=w.admin)
    assert s.fund_balance(w.t) == D("20000")
    TontineMember.objects.filter(pk=w.m[1].pk).update(joined_on=TODAY)
    with pytest.raises(Exception, match="RG18"):
        s.validate_aid(AidRequest(entity=w.a, tontine=w.t, member=TontineMember.objects.get(pk=w.m[1].pk),
                                  type=death, amount=D("1000"), event_date=TODAY, document="x"))


def test_rg20_closing_and_renewal(w):
    t = start(w)
    with pytest.raises(Exception, match="RG20"):
        tontine_flow.run(t, "close", actor=w.manager)
    for sess in t.sessions.order_by("n"):
        pay_all(w, sess)
        close(w, sess)
    for p in Payout.objects.filter(session__tontine=t):
        payout_flow.run(p, "pay", actor=w.manager)
    out = s.compute_closing(Tontine.objects.get(pk=t.pk), w.manager)
    assert out["fund"] == D("8000")                                  # solidarity 500 × 4 hands × 4 sessions
    t = tontine_flow.run(Tontine.objects.get(pk=t.pk), "close", actor=w.manager)
    shares = {str(ln.member): ln.fund_share for ln in t.closure.all()}
    assert shares == {"M1": D("2000"), "M2": D("2000"), "M3": D("4000")}
    assert s.fund_balance(t) == 0
    new = s.renew(t, w.manager)
    assert new.cycle == 2 and new.members.count() == 3 and new.officers.count() == 2
    assert s.calendar(t)[0]["beneficiary"] == "M1"


def test_reports_and_api(w):
    start(w)
    for code in s.REPORTS:
        s.report(w.t, w.manager, {"code": code})
    with pytest.raises(Exception):
        s.report(w.t, w.nobody, {"code": "R01"})
    assert [r["beneficiary"] for r in s.calendar(w.t)] == ["M1", "M2", "M3", "M3"]
    assert w.api.get("/api/v1/tontines/tontines").json()["total"] == 1
    assert w.api_b.get(f"/api/v1/tontines/tontines/{w.t.pk}").status_code == 404
