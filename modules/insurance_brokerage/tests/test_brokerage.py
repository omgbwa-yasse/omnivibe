"""Module 67 v0.2: offers comparison, premium and commission, mandate, covers, no cover before payment, instalments,
certificates, endorsements, renewal, cancellation refund, remittance slip, introducers, claims with documents and
indemnities, complaints, reports."""
import datetime as dt
from decimal import Decimal as D

import pytest

from modules.insurance_brokerage import services as s
from modules.insurance_brokerage.models import (Branch, Certificate, Claim, ClaimDocument, CommissionRate, Complaint,
                                                CoverageType, InsuredItem, Insurer, Introducer, IntroducerCommission,
                                                Mandate, Offer, Policy, PolicyCover, Quote, Remittance)
from modules.insurance_brokerage.workflows import claim_flow, complaint_flow, policy_flow, remittance_flow
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world

from django.utils import timezone  # noqa: E402

TODAY = timezone.localdate()


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("insurance_brokerage")
    w.motor = Branch.objects.get(entity=w.a, code="motor")
    w.ins = [Insurer.objects.create(entity=w.a, contact=contact(w.a, n), code=n) for n in ("ACTIVA", "SAHAM")]
    for i, rate in zip(w.ins, ("15", "12")):
        CommissionRate.objects.create(entity=w.a, insurer=i, branch=w.motor, rate=D(rate), renewal_rate=D("10"))
    w.client = contact(w.a, "Transports Ekane")
    w.mandate = Mandate.objects.create(entity=w.a, client=w.client, signed_on=TODAY - dt.timedelta(days=10))
    w.q = Quote.objects.create(entity=w.a, number="COT-1", client=w.client, branch=w.motor, risk="Camion LT 123",
                               sum_insured=D("20000000"), start=TODAY)
    Offer.objects.create(entity=w.a, quote=w.q, insurer=w.ins[0], net_premium=D("400000"), fees=D("10000"))
    Offer.objects.create(entity=w.a, quote=w.q, insurer=w.ins[1], net_premium=D("380000"), fees=D("15000"))
    return w


def policy(w):
    best = s.compare(w.q)[0]
    return s.accept_offer(w.q, w.manager, {"offer_id": best["offer"]})


def test_contract_defaults(w):
    assert_contract("insurance_brokerage")
    assert_defaults_idempotent("insurance_brokerage", w.a)


def test_f02_rg01_rg02_compare_and_price(w):
    rows = s.compare(w.q)
    assert [r["insurer"] for r in rows] == ["SAHAM", "ACTIVA"]
    assert rows[0]["total"] == D("395000") + D("76038")              # 19.25 % on net + fees
    assert rows[0]["commission"] == D("45600")                       # 12 % of 380 000
    p = policy(w)
    assert p.insurer.code == "SAHAM" and p.status == "draft" and p.end.year == TODAY.year + 1
    Quote.objects.filter(pk=w.q.pk).update(status="open")
    other = Branch.objects.get(entity=w.a, code="fire")
    with pytest.raises(Exception, match="RG01"):
        s.validate_policy(Policy(entity=w.a, client=w.client, insurer=w.ins[0], branch=other, risk="x",
                                 start=TODAY, end=TODAY + dt.timedelta(days=30)))


def test_rg04_no_cover_before_payment(w):
    p = policy_flow.run(policy(w), "issue", actor=w.manager)
    assert p.invoice_number
    with pytest.raises(Exception, match="RG04"):
        policy_flow.run(p, "activate", actor=w.manager)
    p = s.collect_premium(p, w.manager, {"amount": "200000"})
    assert p.status == "issued"
    p = s.collect_premium(p, w.manager, {"amount": str(p.total_premium - 200000)})
    assert p.status == "active"


def paid_policy(w):
    p = policy_flow.run(policy(w), "issue", actor=w.manager)
    return s.collect_premium(p, w.manager, {"amount": str(p.total_premium)})


def test_f06_f07_endorse_and_renew(w):
    p = paid_policy(w)
    e = s.endorse(p, w.manager, {"date": p.start.isoformat(), "description": "Ajout bris de glace",
                                 "annual_premium_delta": "36500"})
    assert e.premium_delta > D("36000") and e.invoice_number
    assert s.due_renewals(entity_id=w.a.pk, on=p.end - dt.timedelta(days=30))[0]["policy"] == p.number
    assert s.due_renewals(entity_id=w.a.pk, on=TODAY) == []
    new = s.renew(Policy.objects.get(pk=p.pk), w.manager)
    assert new.previous_id == p.pk and new.start == p.end + dt.timedelta(days=1)
    assert new.commission == (new.net_premium * D("0.10")).quantize(D("1"))     # renewal rate
    assert Policy.objects.get(pk=p.pk).status == "renewed"


def test_f08_rg07_remittance(w):
    p = paid_policy(w)
    r = Remittance(entity=w.a, insurer=p.insurer, period_end=TODAY)
    s.validate_remittance(r)
    r.save()
    r = remittance_flow.run(r, "send", actor=w.manager)
    r.refresh_from_db()
    assert r.gross == p.total_premium and r.net == p.total_premium - p.commission
    r2 = Remittance.objects.create(entity=w.a, insurer=p.insurer, period_end=TODAY, number="B2")
    with pytest.raises(Exception, match="RG07"):                    # already remitted
        remittance_flow.run(r2, "send", actor=w.manager)
    assert s.premiums_held(entity_id=w.a.pk) == []


def test_rg09_rg10_rg11_claims(w):
    p = paid_policy(w)
    c = Claim(entity=w.a, policy=p, occurred_on=TODAY, declared_on=TODAY + dt.timedelta(days=8),
              description="Accident", estimated=D("1500000"))
    s.validate_claim(c)
    c.save()
    assert c.late_declaration
    with pytest.raises(Exception, match="RG09"):
        s.validate_claim(Claim(entity=w.a, policy=p, occurred_on=TODAY - dt.timedelta(days=5),
                               declared_on=TODAY, description="x"))
    claim_flow.run(c, "send", actor=w.manager)
    docs = ClaimDocument.objects.filter(claim=c)
    assert docs.count() == 5                                         # 3 motor + 2 common
    with pytest.raises(Exception, match="RG19"):
        claim_flow.run(Claim.objects.get(pk=c.pk), "settle", actor=w.manager, data={"amount": "1200000"})
    for d in docs.filter(type__required=True):
        s.receive_document(c, w.manager, {"type_id": d.type_id})
    with pytest.raises(Exception, match="RG11"):
        claim_flow.run(Claim.objects.get(pk=c.pk), "settle", actor=w.manager, data={"amount": "99000000"})
    claim_flow.run(Claim.objects.get(pk=c.pk), "settle", actor=w.manager, data={"amount": "1200000"})
    ratio = s.loss_ratio(entity_id=w.a.pk, year=TODAY.year)[0]
    assert ratio["claims"] == D("1200000") and ratio["ratio"] > 100
    c = Claim.objects.get(pk=c.pk)
    with pytest.raises(Exception, match="RG20"):
        s.claim_payment(c, w.manager, {"direction": "out", "amount": "1000"})
    s.claim_payment(c, w.manager, {"direction": "in", "amount": "1200000"})
    with pytest.raises(Exception, match="RG20"):
        claim_flow.run(Claim.objects.get(pk=c.pk), "close", actor=w.manager)
    assert s.indemnities_held(entity_id=w.a.pk)[0]["held"] == D("1200000")
    s.claim_payment(c, w.manager, {"direction": "out", "amount": "1200000"})
    assert claim_flow.run(Claim.objects.get(pk=c.pk), "close", actor=w.manager).status == "closed"
    p = policy_flow.run(Policy.objects.get(pk=p.pk), "cancel", actor=w.manager, data={"reason": "Vente"})
    assert p.refund == 0                                             # no refund after a paid claim (P13)


def test_rg12_mandate_rg13_covers(w):
    Mandate.objects.filter(pk=w.mandate.pk).update(status="revoked")
    with pytest.raises(Exception, match="RG12"):
        policy(w)
    Mandate.objects.filter(pk=w.mandate.pk).update(status="active")
    p = policy(w)
    tpl = CoverageType.objects.get(entity=w.a, code="motor_tpl")
    theft = CoverageType.objects.get(entity=w.a, code="motor_theft")
    fire = CoverageType.objects.get(entity=w.a, code="fire_building")
    with pytest.raises(Exception, match="RG13"):
        s.validate_cover(PolicyCover(entity=w.a, policy=p, coverage=fire))
    PolicyCover.objects.create(entity=w.a, policy=p, coverage=theft, premium=D("100000"))
    with pytest.raises(Exception, match="RG13"):
        policy_flow.run(p, "issue", actor=w.manager)                 # third-party liability is compulsory
    PolicyCover.objects.create(entity=w.a, policy=p, coverage=tpl, premium=D("250000"))
    p = policy_flow.run(Policy.objects.get(pk=p.pk), "issue", actor=w.manager)
    assert p.net_premium == D("350000") and p.commission == D("42000")


def test_rg14_rg15_rg16_installments_and_certificates(w):
    p = policy(w)
    p.installments = 9
    with pytest.raises(Exception, match="RG14"):
        s.validate_policy(p)
    Policy.objects.filter(pk=p.pk).update(installments=2)
    p = policy_flow.run(Policy.objects.get(pk=p.pk), "issue", actor=w.manager)
    plan = list(p.plan.all())
    assert len(plan) == 2 and plan[0].amount + plan[1].amount == p.total_premium
    p = s.collect_premium(p, w.manager, {"amount": str(plan[0].amount)})
    assert p.status == "active"                                       # first instalment paid
    truck = InsuredItem.objects.create(entity=w.a, policy=p, identifier="LT 123 AB", value=D("20000000"))
    with pytest.raises(Exception, match="RG16"):
        s.issue_certificate(p, w.manager, {"item_id": truck.pk})
    c = s.issue_certificate(p, w.manager, {"item_id": truck.pk, "number": "ATT-0001"})
    assert c.valid_until == plan[1].due_on - dt.timedelta(days=1)
    with pytest.raises(Exception, match="RG16"):
        s.issue_certificate(p, w.manager, {"item_id": truck.pk, "number": "ATT-0002"})
    assert s.unpaid_installments(entity_id=w.a.pk, on=plan[1].due_on)[0]["n"] == 2
    assert s.daily(entity_id=w.a.pk, on=plan[1].due_on + dt.timedelta(days=1))["policies"] == 1
    assert Policy.objects.get(pk=p.pk).status == "suspended"
    assert Certificate.objects.get(pk=c.pk).status == "cancelled"


def test_rg17_cancel_refund_rg18_introducer(w):
    intro = Introducer.objects.create(entity=w.a, contact=contact(w.a, "Apporteur"), code="APP1", share=D("25"))
    p = policy(w)
    Policy.objects.filter(pk=p.pk).update(introducer=intro)
    p = policy_flow.run(Policy.objects.get(pk=p.pk), "issue", actor=w.manager)
    ic = IntroducerCommission.objects.get(policy=p)
    assert ic.amount == D("11400")                                    # 25 % of 45 600
    with pytest.raises(Exception, match="RG18"):
        s.pay_introducer(ic, w.manager)
    p = s.collect_premium(p, w.manager, {"amount": str(p.total_premium)})
    assert s.introducer_statement(entity_id=w.a.pk)[0]["payable"] == D("11400")
    assert s.pay_introducer(ic, w.manager).status == "paid"
    p = policy_flow.run(p, "cancel", actor=w.manager, data={"reason": "Véhicule vendu"})
    ratio = D((p.end - TODAY).days) / D((p.end - p.start).days)
    assert p.refund == (p.net_premium * ratio).quantize(D("1")) and p.refund > 0
    assert p.cancelled_on == TODAY


def test_rg21_complaints_and_reports(w):
    c = Complaint.objects.create(entity=w.a, client=w.client, received_on=TODAY - dt.timedelta(days=20),
                                 subject="Retard d'indemnisation")
    row = s.complaints(entity_id=w.a.pk)[0]
    assert row["ack_late"] and not row["answer_late"]
    with pytest.raises(Exception, match="RG21"):
        complaint_flow.run(c, "answer", actor=w.manager)
    c = complaint_flow.run(Complaint.objects.get(pk=c.pk), "answer", actor=w.manager,
                           data={"answer": "Dossier relancé auprès de la compagnie."})
    assert c.answered_on == TODAY and c.acknowledged_on == TODAY
    paid_policy(w)
    for code in s.REPORTS:
        s.run_report(code, entity_id=w.a.pk, actor=w.manager)
    with pytest.raises(Exception):
        s.run_report("R01", entity_id=w.a.pk, actor=w.nobody)
    assert s.production(entity_id=w.a.pk)[0]["policies"] == 1
    assert w.api.get("/api/v1/insurance_brokerage/reports/r08", {"entity": w.a.pk}).status_code == 200


def test_api_isolation(w):
    assert w.api.get("/api/v1/insurance_brokerage/quotes").json()["total"] == 1
    assert w.api_b.get(f"/api/v1/insurance_brokerage/quotes/{w.q.pk}").status_code == 404
    r = w.api.post(f"/api/v1/insurance_brokerage/quotes/{w.q.pk}/compare", {}, format="json")
    assert r.status_code == 200
