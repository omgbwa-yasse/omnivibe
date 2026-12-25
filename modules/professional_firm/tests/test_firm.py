"""Module 68 v0.2: conflict check, engagement, KYC, time, trust funds, pre-bill, billing, payments, deadlines."""
import datetime as dt
from decimal import Decimal as D

import pytest

from modules.professional_firm import services as s
from modules.professional_firm.models import (Bill, BillLine, ClientCheck, ConflictCheck, Deadline, Disbursement,
                                             EngagementLetter, ExpenseType, Matter, MatterParty, Phase, PracticeArea,
                                             Rate, TimeEntry)
from modules.professional_firm.workflows import bill_flow, check_flow, letter_flow, matter_flow, time_flow
from omni.core.settings import set_setting
from omni.testing import UserFactory
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world

from django.utils import timezone  # noqa: E402

TODAY = timezone.localdate()


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("professional_firm")
    w.area = PracticeArea.objects.get(entity=w.a, code="litigation")
    w.client = contact(w.a, "SOCAPALM")
    w.adverse = contact(w.a, "M. Ndzana")
    Rate.objects.create(entity=w.a, user=w.manager, area=w.area, hourly=D("80000"), valid_from=TODAY.replace(day=1))
    w.admin = UserFactory(is_superuser=True)
    for c in (w.client, w.adverse):
        identified(w, c)
    return w


def identified(w, c):
    return ClientCheck.objects.create(entity=w.a, client=c, checked_on=TODAY, id_document="RC/DLA/1",
                                      status="approved", valid_until=TODAY + dt.timedelta(days=700))


def matter(w, client=None, adverse=None, mode="hourly", n="DOS-1", **kw):
    m = Matter.objects.create(entity=w.a, number=n, client=client or w.client, title="Litige foncier", area=w.area,
                              responsible=w.manager, fee_mode=mode, engagement_signed_on=TODAY, **kw)
    if adverse:
        m.opposing.add(adverse)
    return m


def opened(w, **kw):
    m = matter(w, adverse=w.adverse, **kw)
    s.check_conflicts(m, w.manager)
    return matter_flow.run(Matter.objects.get(pk=m.pk), "open", actor=w.manager)


def test_contract_defaults(w):
    assert_contract("professional_firm")
    assert_defaults_idempotent("professional_firm", w.a)


def test_rg01_rg02_conflict_and_engagement(w):
    opened(w)
    reverse = matter(w, client=w.adverse, adverse=w.client, n="DOS-2")      # adverse party becomes client
    with pytest.raises(Exception, match="RG01"):
        matter_flow.run(reverse, "open", actor=w.manager)                  # no check yet
    hits = s.check_conflicts(reverse, w.manager)
    assert hits and hits[0]["matter"] == "DOS-1"
    with pytest.raises(Exception, match="RG01"):
        matter_flow.run(Matter.objects.get(pk=reverse.pk), "open", actor=w.manager)
    other = contact(w.a, "Autre")
    identified(w, other)
    nolett = Matter.objects.create(entity=w.a, number="DOS-3", client=other, title="x", area=w.area,
                                   responsible=w.manager)
    s.check_conflicts(nolett, w.manager)
    with pytest.raises(Exception, match="RG02"):
        matter_flow.run(Matter.objects.get(pk=nolett.pk), "open", actor=w.manager)


def test_rg04_rg05_time(w):
    m = opened(w)
    t = TimeEntry(entity=w.a, matter=m, user=w.manager, date=TODAY, minutes=40, description="Conclusions")
    s.validate_time(t)
    assert t.billed_minutes == 42 and t.rate == D("80000") and t.amount == D("56000")
    t2 = TimeEntry(entity=w.a, matter=m, user=w.outsider, date=TODAY, minutes=60, description="Recherche")
    s.validate_time(t2)
    assert t2.rate == D("50000")                                             # default P05
    with pytest.raises(Exception, match="RG05"):
        s.validate_time(TimeEntry(entity=w.a, matter=m, user=w.manager, date=TODAY + dt.timedelta(days=1),
                                  minutes=5, description="x"))


def test_rg06_trust_and_f06_billing(w):
    m = opened(w)
    s.post_trust(m, w.manager, {"kind": "deposit", "amount": "500000"})
    with pytest.raises(Exception, match="RG06"):
        s.post_trust(m, w.manager, {"kind": "refund", "amount": "600000"})
    t = TimeEntry(entity=w.a, matter=m, user=w.manager, date=TODAY, minutes=300, description="Audience")
    s.validate_time(t)
    t.save()
    time_flow.run(t, "approve", actor=w.manager)
    Disbursement.objects.create(entity=w.a, matter=m, date=TODAY, label="Huissier", amount=D("35000"))
    b = Bill(entity=w.a, matter=m, period_end=TODAY, number="NH-1")
    s.validate_bill(b)
    b.save()
    assert b.fees == D("400000") and b.disbursements_total == D("35000")
    b = bill_flow.run(b, "issue", actor=w.manager)
    b.refresh_from_db()
    assert b.invoice_number and b.trust_applied == D("500000")             # 400 000 + 19.25 % + 35 000 > 500 000
    assert s.trust_balance(m) == 0
    assert TimeEntry.objects.get(pk=t.pk).status == "billed"
    matter_flow.run(Matter.objects.get(pk=m.pk), "close", actor=w.manager)


def test_rg03_rg08_rg10_close_fixed_success(w):
    m = opened(w, mode="fixed", fixed_fee=D("1000000"))
    Deadline.objects.create(entity=w.a, matter=m, title="Appel", due=TODAY + dt.timedelta(days=3), owner=w.manager)
    assert s.deadlines_due(entity_id=w.a.pk)[0]["title"] == "Appel"
    with pytest.raises(Exception, match="RG03"):
        matter_flow.run(Matter.objects.get(pk=m.pk), "close", actor=w.manager)
    b1 = Bill(entity=w.a, matter=m, period_end=TODAY, number="NH-1")
    s.validate_bill(b1)
    b1.save()
    bill_flow.run(b1, "issue", actor=w.manager)
    b2 = Bill(entity=w.a, matter=m, period_end=TODAY, number="NH-2", success_fee=D("10"))
    s.validate_bill(b2)
    assert b2.fees == 0                                                     # fixed fee billed once
    b2.save()
    with pytest.raises(Exception, match="RG10"):
        bill_flow.run(b2, "issue", actor=w.manager)


def test_reports_and_api(w):
    m = opened(w)
    t = TimeEntry(entity=w.a, matter=m, user=w.manager, date=TODAY, minutes=60, description="x")
    s.validate_time(t)
    t.save()
    assert s.wip(entity_id=w.a.pk)[0]["unbilled_time"] == D("80000")
    assert s.realisation(entity_id=w.a.pk, year=TODAY.year)[0]["realisation"] == 0
    for code in s.REPORTS:
        s.run_report(code, entity_id=w.a.pk, actor=w.manager)
    with pytest.raises(Exception):
        s.run_report("R01", entity_id=w.a.pk, actor=w.nobody)
    assert w.api.get("/api/v1/professional_firm/matters").json()["total"] == 1
    assert w.api_b.get(f"/api/v1/professional_firm/matters/{m.pk}").status_code == 404


def test_rg12_kyc_rg13_letter_rg14_parties(w):
    newc = contact(w.a, "Nouveau client")
    m = Matter.objects.create(entity=w.a, number="DOS-9", client=newc, title="Conseil", area=w.area,
                              responsible=w.manager)
    s.check_conflicts(m, w.manager)
    lt = EngagementLetter(entity=w.a, matter=m, scope="Conseil", fee_mode="fixed", created_by=w.manager)
    s.validate_letter(lt)
    lt.save()
    with pytest.raises(Exception, match="RG13"):
        letter_flow.run(lt, "sign", actor=w.manager, data={"document": "LM-9"})       # matter is hourly
    EngagementLetter.objects.filter(pk=lt.pk).update(fee_mode="hourly")
    with pytest.raises(Exception, match="RG13"):
        letter_flow.run(EngagementLetter.objects.get(pk=lt.pk), "sign", actor=w.manager)
    letter_flow.run(EngagementLetter.objects.get(pk=lt.pk), "sign", actor=w.manager, data={"document": "LM-9"})
    with pytest.raises(Exception, match="RG12"):
        matter_flow.run(Matter.objects.get(pk=m.pk), "open", actor=w.manager)
    c = ClientCheck(entity=w.a, client=newc, checked_on=TODAY, id_document="CNI 1", pep=True, created_by=w.manager)
    s.validate_check(c)
    c.save()
    assert c.valid_until.year == TODAY.year + 1 or c.valid_until <= TODAY + dt.timedelta(days=370)
    with pytest.raises(Exception, match="RG12"):
        check_flow.run(c, "approve", actor=w.manager)
    with pytest.raises(Exception, match="RG12"):
        check_flow.run(ClientCheck.objects.get(pk=c.pk), "approve", actor=w.admin)      # origin of funds
    ClientCheck.objects.filter(pk=c.pk).update(funds_origin="Salaires")
    check_flow.run(ClientCheck.objects.get(pk=c.pk), "approve", actor=w.admin)
    m = matter_flow.run(Matter.objects.get(pk=m.pk), "open", actor=w.manager)
    assert m.team.filter(user=w.manager, role="partner").exists()
    m2 = matter(w, client=w.adverse, n="DOS-10")
    MatterParty.objects.create(entity=w.a, matter=m2, contact=newc, role="adverse_counsel")
    assert s.check_conflicts(m2, w.manager)[0]["matter"] == "DOS-9"
    assert ConflictCheck.objects.filter(matter=m2).count() == 1


def test_rg11_rg15_rg20_time_rules(w):
    m = opened(w)
    ph = Phase.objects.create(entity=w.a, matter=m, name="Première instance", budget=D("100000"))
    set_setting("professional_firm", "budget.block", True, actor=w.admin, target_id=w.a.pk)
    set_setting("professional_firm", "time.four_eyes", True, actor=w.admin, target_id=w.a.pk)
    set_setting("professional_firm", "team.restrict_time", True, actor=w.admin, target_id=w.a.pk)
    from django.core.cache import cache
    cache.clear()
    with pytest.raises(Exception, match="RG11"):
        s.validate_time(TimeEntry(entity=w.a, matter=m, user=w.outsider, date=TODAY, minutes=60, description="x"))
    t = TimeEntry(entity=w.a, matter=m, user=w.manager, date=TODAY, minutes=60, description="x", phase=ph)
    s.validate_time(t)
    t.save()
    with pytest.raises(Exception, match="RG20"):
        s.validate_time(TimeEntry(entity=w.a, matter=m, user=w.manager, date=TODAY, minutes=30, description="y",
                                  phase=ph))
    with pytest.raises(Exception, match="RG15"):
        time_flow.run(t, "approve", actor=w.manager)
    time_flow.run(t, "approve", actor=w.admin)


def test_rg16_prebill_rg17_payment_rg21_disbursement(w):
    m = opened(w)
    t = TimeEntry(entity=w.a, matter=m, user=w.manager, date=TODAY, minutes=60, description="Conclusions")
    s.validate_time(t)
    t.save()
    time_flow.run(t, "approve", actor=w.manager)
    bailiff = ExpenseType.objects.get(entity=w.a, code="bailiff")
    d = Disbursement(entity=w.a, matter=m, date=TODAY, label="Signification", amount=D("25000"), type=bailiff)
    with pytest.raises(Exception, match="RG21"):
        s.validate_disbursement(d)
    d.receipt = "Reçu 44"
    s.validate_disbursement(d)
    d.save()
    b = Bill(entity=w.a, matter=m, period_end=TODAY, number="NH-1")
    s.validate_bill(b)
    b.save()
    assert s.prebill(b, w.manager) == {"lines": 2, "value": D("105000")}
    ln = BillLine.objects.get(bill=b, kind="time")
    ln.amount = D("60000")
    with pytest.raises(Exception, match="RG16"):
        s.validate_line(ln)
    ln.adjustment_reason = "Geste commercial"
    s.validate_line(ln)
    ln.save()
    b = bill_flow.run(Bill.objects.get(pk=b.pk), "issue", actor=w.manager)
    assert b.fees == D("60000") and b.total == D("60000") * D("1.1925") + D("25000")
    assert TimeEntry.objects.get(pk=t.pk).billed_amount == D("60000")
    assert s.receivables(entity_id=w.a.pk)[0]["balance"] == b.total
    with pytest.raises(Exception, match="RG17"):
        s.record_payment(b, w.manager, {"amount": str(b.total + 1)})
    b = s.record_payment(b, w.manager, {"amount": str(b.total)})
    assert b.paid == b.total and s.receivables(entity_id=w.a.pk) == []
    assert s.profitability(entity_id=w.a.pk)[0]["write_down"] == D("20000")


def test_rg18_trust_transfer_rg19_recurring(w):
    m1 = opened(w)
    m2 = opened(w, n="DOS-2")
    s.post_trust(m1, w.manager, {"kind": "deposit", "amount": "100000"})
    other = matter(w, client=contact(w.a, "Tiers"), n="DOS-3")
    with pytest.raises(Exception, match="RG18"):
        s.transfer_trust(m1, w.manager, {"to_matter_id": other.pk, "amount": "1000"})
    s.transfer_trust(m1, w.manager, {"to_matter_id": m2.pk, "amount": "40000"})
    assert s.trust_balance(m1) == D("60000") and s.trust_balance(m2) == D("40000")
    assert len(s.trust_ledger(entity_id=w.a.pk)) == 2
    d = Deadline.objects.create(entity=w.a, matter=m1, kind="tax", title="Déclaration TVA", due=TODAY,
                                owner=w.manager, recurrence="monthly")
    s.complete_deadline(d, w.manager, {"outcome": "Télédéclaration n° 12"})
    nxt = Deadline.objects.get(matter=m1, done_on__isnull=True)
    assert nxt.due.month != TODAY.month and nxt.recurrence == "monthly"
    with pytest.raises(Exception, match="RG19"):
        s.complete_deadline(Deadline.objects.get(pk=d.pk), w.manager, {})
