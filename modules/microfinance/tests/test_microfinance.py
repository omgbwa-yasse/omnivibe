"""Module 66 v0.2: members, savings, cash, credit cycle, committee, guarantees, recovery, provisions, postings."""
import datetime as dt
from decimal import Decimal as D

import pytest
from django.utils import timezone

from country_packs.compliance_aml.models import CustomerDueDiligence, Watchlist, WatchlistEntry
from country_packs.compliance_finance.services import install_defaults as install_scale
from modules.microfinance import services as s
from modules.microfinance.models import (AccountingRule, Branch, CashDesk, CashSession, CashTransfer,
                                         CommitteeSession, CreditAnalysis, GroupMembership, Guarantee, GuaranteeType,
                                         Loan, LoanProduct, Member, ProvisionRun, RecoveryAction, Repayment,
                                         SavingsAccount, SavingsProduct, SavingsTransaction, StandingOrder)
from modules.microfinance.workflows import (committee_flow, guarantee_flow, loan_flow, member_flow, provision_flow,
                                            savings_flow, session_flow, transfer_flow)
from omni.core.settings import set_setting
from omni.testing import PositionFactory, UserFactory, contact, holder
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, assert_isolated, module_perms, world

TODAY = timezone.localdate()


def new_member(w, name, *, kyc="enhanced", income="600000", kind="individual", admit=True, **kw):
    c = contact(w.a, name, kind="person")
    if kyc:
        CustomerDueDiligence.objects.create(entity=w.a, contact=c, level=kyc)
    m = Member(entity=w.a, contact=c, joined_on=TODAY, monthly_income=D(income), kind=kind, branch=w.branch,
               gender="f", **kw)
    s.validate_member(m)
    m.save()
    if admit:
        s.subscribe_shares(m, w.manager, {"count": 2})
        m = member_flow.run(m, "admit", actor=w.manager)
    return m


def open_account(w, member, code="demand"):
    a = SavingsAccount(entity=w.a, member=member, product=SavingsProduct.objects.get(entity=w.a, code=code),
                       opened_on=TODAY)
    s.validate_savings(a)
    a.save()
    return a


@pytest.fixture
def w(db):
    w = world("microfinance")
    install_scale(w.a)
    w.checker = holder(PositionFactory(unit=w.unit, title="Chef d'agence"), *module_perms("microfinance"))
    w.admin = UserFactory(is_superuser=True)
    w.branch = Branch.objects.get(entity=w.a, code="head")
    w.desk = CashDesk.objects.create(entity=w.a, code="g1", name="Guichet 1", branch=w.branch)
    w.desk2 = CashDesk.objects.create(entity=w.a, code="g2", name="Guichet 2", branch=w.branch)
    w.session = CashSession.objects.create(entity=w.a, desk=w.desk, teller=w.manager, date=TODAY,
                                           opening_cash=D("5000000"))
    w.member = new_member(w, "Awa Ngono")
    w.acc = open_account(w, w.member)
    s.post_savings(w.acc, kind="deposit", amount=100000, actor=w.manager)
    return w


def loan(w, amount="500000", months=6, code="trade", member=None, guarantee=True, capacity=True, **kw):
    """An application entered by the manager, analysed and guaranteed."""
    o = Loan(entity=w.a, member=member or w.member, product=LoanProduct.objects.get(entity=w.a, code=code),
             amount=D(amount), term_months=months, created_by=w.manager, **kw)
    s.validate_loan(o)
    o.number = f"CR-{Loan.objects.count() + 1}"
    o.save()
    if capacity:
        a = CreditAnalysis(entity=w.a, loan=o, business_revenue=D("900000"), business_expenses=D("300000"))
        s.validate_analysis(a)
        a.save()
    if guarantee:
        g = Guarantee(entity=w.a, loan=o, type=GuaranteeType.objects.get(entity=w.a, code="deposit"),
                      description="Dépôt", value=D(amount))
        s.validate_guarantee(g)
        g.save()
    return o


def approved(w, **kw):
    o = loan_flow.run(loan(w, **kw), "submit", actor=w.manager)
    return loan_flow.run(o, "approve", actor=w.checker)


def disbursed(w, on=None, **kw):
    return loan_flow.run(approved(w, **kw), "disburse", actor=w.manager,
                         data={"date": (on or TODAY).isoformat(), "savings_account_id": w.acc.pk})


# ── Contract, defaults, isolation ───────────────────────────────────────────────────────────────
def test_contract_defaults_isolation(w):
    assert_contract("microfinance")
    assert_defaults_idempotent("microfinance", w.a)
    assert w.member.number and w.acc.number.startswith("EP-") and w.member.status == "active"
    assert AccountingRule.objects.filter(entity=w.a).count() == len(AccountingRule.OPERATIONS)
    assert_isolated(w.api_b, "microfinance/members", w.member.pk)
    assert_isolated(w.api_b, "microfinance/cash-sessions", w.session.pk)


# ── SD02 Members ────────────────────────────────────────────────────────────────────────────────
def test_rg19_admission_needs_shares_kyc_and_clean_screening(w):
    m = new_member(w, "Paul Ndi", kyc="simplified", admit=False)
    with pytest.raises(Exception, match="RG19"):                       # simplified < standard (P23)
        member_flow.run(m, "admit", actor=w.manager)
    CustomerDueDiligence.objects.filter(contact=m.contact).update(level="standard")
    with pytest.raises(Exception, match="RG19"):                       # no share (P11 = 1)
        member_flow.run(m, "admit", actor=w.manager)
    t = s.subscribe_shares(m, w.manager, {"count": 3})
    assert t.amount == D("15000") and Member.objects.get(pk=m.pk).share_capital == D("15000")
    wl = Watchlist.objects.create(entity=w.a, code="un", name="ONU", kind="sanctions")
    WatchlistEntry.objects.create(entity=w.a, watchlist=wl, name="Paul Ndi")
    with pytest.raises(Exception, match="RG19"):
        member_flow.run(m, "admit", actor=w.manager)
    wl.delete()
    assert member_flow.run(m, "admit", actor=w.manager).status == "active"


def test_rg20_exit_refunds_shares_only_when_everything_is_closed(w):
    with pytest.raises(Exception, match="RG20"):
        member_flow.run(w.member, "leave", actor=w.manager, data={"reason": "Départ", "exit_kind": "resigned"})
    before = CashSession.objects.get(pk=w.session.pk).cash_out
    assert savings_flow.run(w.acc, "close", actor=w.manager, data={"reason": "Départ"}).balance == 0
    m = member_flow.run(w.member, "leave", actor=w.manager, data={"reason": "Départ", "exit_kind": "deceased"})
    assert m.status == "left" and m.exit_kind == "deceased" and m.share_capital == 0
    assert CashSession.objects.get(pk=w.session.pk).cash_out - before == D("110000")   # 100 000 + 10 000 shares


def test_rg34_groups(w):
    g = new_member(w, "GIC Espoir", kind="group", admit=False)
    s.subscribe_shares(g, w.manager, {"count": 1})
    with pytest.raises(Exception, match="RG34"):
        member_flow.run(g, "admit", actor=w.manager)
    for i in range(3):
        gm = GroupMembership(entity=w.a, group=g, member=new_member(w, f"Membre {i}"), joined_on=TODAY)
        s.validate_group_membership(gm)
        gm.save()
    g = member_flow.run(g, "admit", actor=w.manager)
    with pytest.raises(Exception, match="RG34"):                       # trade product: individuals only
        loan(w, member=g)
    o = loan(w, code="group", member=g, amount="300000", months=6, guarantee=False)
    assert o.frequency == "biweekly"
    assert len(s.schedule_view(o)["rows"]) == 13


# ── SD03 Savings and SD04 cash ──────────────────────────────────────────────────────────────────
def test_rg02_rg03_withdrawal_limits_and_fee(w):
    SavingsProduct.objects.filter(entity=w.a, code="demand").update(withdrawal_fee=D("500"))
    with pytest.raises(Exception, match="RG02"):                       # 5 000 minimum + 500 fee kept
        s.post_savings(w.acc, kind="withdrawal", amount=95000, actor=w.manager)
    t = s.post_savings(w.acc, kind="withdrawal", amount=94500, actor=w.manager)
    assert t.amount == D("-94500") and SavingsAccount.objects.get(pk=w.acc.pk).balance == D("5000")
    term = open_account(w, w.member, "booked")
    s.post_savings(term, kind="deposit", amount=1000, actor=w.manager)
    with pytest.raises(Exception, match="RG03"):
        s.post_savings(term, kind="withdrawal", amount=500, actor=w.manager)
    assert s.break_deposit(term, w.manager).amount == D("-1000")


def test_rg05_aml_blocks_without_kyc(w):
    other = new_member(w, "Sans KYC", admit=False, kyc=None)
    Member.objects.filter(pk=other.pk).update(status="active")
    other.refresh_from_db()
    a = open_account(w, other)
    with pytest.raises(Exception, match="RG05"):
        s.post_savings(a, kind="deposit", amount=1000, actor=w.manager)


def test_rg15_rg16_cash_session_close_and_four_eyes(w):
    with pytest.raises(Exception, match="RG15"):                       # the checker has no open session
        s.post_savings(w.acc, kind="deposit", amount=1000, actor=w.checker)
    sess = CashSession.objects.get(pk=w.session.pk)
    assert sess.expected_cash == D("5000000") + D("100000") + D("10000")   # deposit + shares
    with pytest.raises(Exception, match="RG16"):
        session_flow.run(sess, "close", actor=w.manager, data={"counted_amount": "5109000"})
    sess = session_flow.run(sess, "close", actor=w.manager, data={"counted_amount": "5109000",
                                                                  "reason": "Billet manquant"})
    assert sess.difference == D("-1000")
    with pytest.raises(Exception, match="RG16"):
        session_flow.run(sess, "validate", actor=w.manager)
    assert session_flow.run(sess, "validate", actor=w.checker).validated_by == w.checker


def test_rg17_cash_transfer(w):
    t = CashTransfer(entity=w.a, from_session=w.session, to_desk=w.desk2, amount=D("1000000"))
    s.validate_transfer(t)
    t.save()
    with pytest.raises(Exception, match="RG17"):                       # no open session on desk 2
        transfer_flow.run(t, "receive", actor=w.checker)
    other = CashSession.objects.create(entity=w.a, desk=w.desk2, teller=w.checker, date=TODAY)
    transfer_flow.run(t, "receive", actor=w.checker)
    assert CashSession.objects.get(pk=other.pk).cash_in == D("1000000")
    assert CashSession.objects.get(pk=w.session.pk).cash_out == D("1000000")
    big = CashTransfer(entity=w.a, from_session=w.session, to_desk=w.desk2, amount=D("99000000"))
    with pytest.raises(Exception, match="RG17"):
        s.validate_transfer(big)


def test_rg21_dormancy(w):
    SavingsAccount.objects.filter(pk=w.acc.pk).update(last_activity=TODAY - dt.timedelta(days=400))
    assert s.mark_dormant(entity_id=w.a.pk, on=TODAY) == 1
    with pytest.raises(Exception, match="RG21"):
        s.post_savings(w.acc, kind="withdrawal", amount=1000, actor=w.manager)
    s.post_savings(w.acc, kind="deposit", amount=1000, actor=w.manager)
    assert SavingsAccount.objects.get(pk=w.acc.pk).status == "active"


def test_rg29_reversal(w):
    t = s.post_savings(w.acc, kind="deposit", amount=20000, actor=w.manager)
    with pytest.raises(Exception, match="RG29"):
        s.reverse_transaction(t, w.manager, {})
    r = s.reverse_transaction(t, w.manager, {"reason": "Erreur de compte"})
    assert r.amount == D("-20000") and SavingsAccount.objects.get(pk=w.acc.pk).balance == D("100000")
    with pytest.raises(Exception, match="RG29"):
        s.reverse_transaction(SavingsTransaction.objects.get(pk=t.pk), w.manager, {"reason": "encore"})


def test_f04_interest_idempotent(w):
    term = open_account(w, w.member, "booked")
    s.post_savings(term, kind="deposit", amount=1200000, actor=w.manager)
    assert s.accrue_interest(entity_id=w.a.pk, on=TODAY) == 1
    assert s.accrue_interest(entity_id=w.a.pk, on=TODAY) == 0
    assert SavingsAccount.objects.get(pk=term.pk).balance == D("1204500")


# ── SD05–SD06 Credit decision ───────────────────────────────────────────────────────────────────
def test_rg18_schedules():
    rows = s.build_schedule(amount=D("120000"), annual_rate=D("12"), months=12, method="declining")
    assert sum(p for p, _ in rows) == D("120000") and rows[0] == (D("9462"), D("1200"))
    flat = s.build_schedule(amount=D("120000"), annual_rate=D("12"), months=12, method="flat")
    assert flat[5] == (D("10000"), D("1200"))
    weekly = s.build_schedule(amount=D("120000"), annual_rate=D("12"), months=3, method="declining",
                              frequency="weekly")
    assert len(weekly) == 13 and sum(p for p, _ in weekly) == D("120000")
    grace = s.build_schedule(amount=D("120000"), annual_rate=D("12"), months=12, method="declining", grace=3)
    assert grace[0] == (D("0"), D("1200")) and sum(p for p, _ in grace) == D("120000")


def test_rg07_rg22_rg26_submission(w):
    with pytest.raises(Exception, match="RG07"):
        loan(w, amount="10000")
    o = loan(w, capacity=False)
    with pytest.raises(Exception, match="RG22"):
        loan_flow.run(o, "submit", actor=w.manager)
    a = CreditAnalysis(entity=w.a, loan=o, business_revenue=D("100000"), business_expenses=D("90000"))
    s.validate_analysis(a)
    a.save()
    assert a.capacity == D("5000")
    with pytest.raises(Exception, match="RG22"):
        loan_flow.run(o, "submit", actor=w.manager)
    p = loan(w, guarantee=False)
    g = Guarantee(entity=w.a, loan=p, type=GuaranteeType.objects.get(entity=w.a, code="equipment"),
                  description="Moto", value=D("500000"))
    s.validate_guarantee(g)
    g.save()
    assert g.retained_value == D("250000")                             # 50 % haircut
    with pytest.raises(Exception, match="RG26"):
        loan_flow.run(p, "submit", actor=w.manager)
    with pytest.raises(Exception, match="RG27"):
        s.validate_guarantee(Guarantee(entity=w.a, loan=p, kind="guarantor", description="x", value=1,
                                       guarantor=w.member.contact))


def test_rg12_rg23_committee_above_delegation(w):
    o = loan_flow.run(loan(w, amount="900000", months=10), "submit", actor=w.manager)
    with pytest.raises(Exception, match="RG23"):
        loan_flow.run(o, "approve", actor=w.checker)
    c = CommitteeSession(entity=w.a, date=TODAY, branch=w.branch)
    s.validate_committee(c)
    c.save()
    assert c.number.startswith("CC-")
    with pytest.raises(Exception, match="RG12"):                       # the maker sits on the committee
        s.decide(c, w.manager, {"loan_id": o.pk, "decision": "approved"})
    with pytest.raises(Exception, match="RG35"):
        s.decide(c, w.checker, {"loan_id": o.pk, "decision": "approved", "approved_amount": "950000"})
    s.decide(c, w.checker, {"loan_id": o.pk, "decision": "approved", "approved_amount": "800000",
                            "conditions": "Montant réduit"})
    o.refresh_from_db()
    assert o.status == "approved" and o.amount == D("800000") and o.committee_decision.decision == "approved"
    with pytest.raises(Exception, match="RG35"):
        committee_flow.run(c, "close", actor=w.checker)
    CommitteeSession.objects.filter(pk=c.pk).update(minutes="Séance du jour")
    assert committee_flow.run(c, "close", actor=w.checker).status == "closed"


def test_rg24_insider_always_goes_to_committee(w):
    Member.objects.filter(pk=w.member.pk).update(is_insider=True)
    o = loan_flow.run(loan(w, amount="100000", months=4), "submit", actor=w.manager)
    with pytest.raises(Exception, match="RG23"):
        loan_flow.run(o, "approve", actor=w.checker)
    assert s.insiders(entity_id=w.a.pk)[0]["loan"] == o.number


def test_rg10_rg25_exposure(w):
    set_setting("microfinance", "loan.max_active", 2, actor=w.admin, target_id=w.a.pk)
    set_setting("microfinance", "exposure.max_per_member", "800000", actor=w.admin, target_id=w.a.pk)
    approved(w)
    with pytest.raises(Exception, match="RG25"):
        loan_flow.run(loan(w, amount="400000"), "submit", actor=w.manager)


# ── SD07–SD08 Disbursement, repayment, guarantees ───────────────────────────────────────────────
def test_f06_disburse_net_to_savings_and_repay_closes(w):
    o = disbursed(w, months=6)
    assert o.fees == D("5000") and o.insurance == D("2500") and o.effective_rate > D("15")
    acc = SavingsAccount.objects.get(pk=w.acc.pk)
    assert acc.balance == D("100000") + D("492500") and acc.pledged == D("50000")
    first = o.schedule.get(n=1)
    late_day = first.due_date + dt.timedelta(days=10)
    r = s.repay(o, w.manager, {"amount": str(first.principal + first.interest + 2000), "date": late_day.isoformat()})
    assert r.penalty > 0 and r.allocation[0]["n"] == 1 and len(r.allocation) == 2
    with pytest.raises(Exception, match="RG14"):                       # more than what remains
        s.repay(o, w.manager, {"amount": "9000000", "date": late_day.isoformat()})
    rest = sum(i.due for i in o.schedule.all()) + s.amount_due(o, late_day) - sum(
        i.due for i in o.schedule.filter(due_date__lte=late_day, paid_on__isnull=True))
    s.repay(o, w.manager, {"amount": str(rest), "date": late_day.isoformat()})
    o.refresh_from_db()
    assert o.status == "closed" and o.pledges == []
    assert SavingsAccount.objects.get(pk=w.acc.pk).pledged == 0
    assert not o.guarantees.filter(status="held").exists()


def test_f06_cash_disbursement_goes_through_the_till(w):
    o = loan_flow.run(approved(w, months=6), "disburse", actor=w.manager, data={"date": TODAY.isoformat()})
    assert CashSession.objects.get(pk=w.session.pk).cash_out == D("492500")
    assert o.disbursement_account_id is None


def test_rg29_repayment_reversal(w):
    o = disbursed(w, months=6)
    r = s.repay(o, w.manager, {"amount": "50000"})
    before = o.schedule.get(n=1).paid_principal + o.schedule.get(n=1).paid_interest
    assert before == D("50000")
    rev = s.reverse_repayment(r, w.manager, {"reason": "Mauvais crédit"})
    assert rev.amount == D("-50000") and o.schedule.get(n=1).paid_principal == 0
    with pytest.raises(Exception, match="RG29"):
        s.reverse_repayment(Repayment.objects.get(pk=r.pk), w.manager, {"reason": "encore"})


def test_rg28_reschedule(w):
    o = disbursed(w, on=TODAY - dt.timedelta(days=75), months=6)
    left = s.outstanding(o)
    r = s.reschedule(o, w.manager, {"term_months": 9, "reason": "Perte de récolte"})
    o.refresh_from_db()
    assert r.days_past_due > 0 and o.restructured_count == 1 and s.outstanding(o) == left
    assert s.days_past_due(o) == 0
    with pytest.raises(Exception, match="RG28"):                       # P21 = 1
        s.reschedule(o, w.manager, {"term_months": 12, "reason": "encore"})
    assert s.portfolio(entity_id=w.a.pk)["loans"][0]["restructured"]


def test_rg13_write_off_realize_and_recovery(w):
    o = disbursed(w, on=TODAY - dt.timedelta(days=420), months=6)
    with pytest.raises(Exception, match="RG13"):
        set_setting("microfinance", "write_off.min_days", 1000, actor=w.admin, target_id=w.a.pk)
        loan_flow.run(o, "write_off", actor=w.manager, data={"reason": "Perte"})
    set_setting("microfinance", "write_off.min_days", 360, actor=w.admin, target_id=w.a.pk)
    o = loan_flow.run(o, "write_off", actor=w.manager, data={"reason": "Insolvable"})
    assert SavingsAccount.objects.get(pk=w.acc.pk).pledged == 0
    g = o.guarantees.get()
    guarantee_flow.run(g, "realize", actor=w.manager, data={"reason": "Vente", "amount": "100000"})
    s.repay(o, w.manager, {"amount": "20000"})
    o.refresh_from_db()
    assert o.recovered == D("120000") and o.repayments.filter(kind="recovery").count() == 2


def test_rg32_standing_order_and_daily(w):
    o = disbursed(w, on=TODAY - dt.timedelta(days=40), months=6)
    so = StandingOrder(entity=w.a, account=w.acc, loan=o)
    s.validate_standing_order(so)
    so.save()
    assert s.days_past_due(o) > 0
    out = s.daily(entity_id=w.a.pk)
    assert out["standing_orders"] == 1 and s.days_past_due(o) == 0


def test_promises_checked(w):
    o = disbursed(w, on=TODAY - dt.timedelta(days=40), months=6)
    a = RecoveryAction(entity=w.a, loan=o, date=TODAY - dt.timedelta(days=5), kind="visit",
                       promise_on=TODAY - dt.timedelta(days=1), promise_amount=D("50000"))
    s.validate_recovery(a)
    a.save()
    assert s.check_promises(entity_id=w.a.pk, on=TODAY) == 1
    assert RecoveryAction.objects.get(pk=a.pk).promise_kept is False
    assert s.recovery(entity_id=w.a.pk)[0]["broken_promises"] == 1


# ── SD10 Provisions, SD13 postings, reports ─────────────────────────────────────────────────────
def test_rg30_provision_runs(w):
    disbursed(w, on=TODAY - dt.timedelta(days=200), months=6)
    run = ProvisionRun(entity=w.a, date=TODAY)
    s.validate_provision_run(run)
    run.save()
    res = s.compute_provisions(run, w.manager)
    run.refresh_from_db()
    assert res["loans"] == 1 and run.provisions > 0 and run.change == run.provisions
    provision_flow.run(run, "validate", actor=w.manager)
    with pytest.raises(Exception, match="RG30"):
        s.validate_provision_run(ProvisionRun(entity=w.a, date=TODAY - dt.timedelta(days=30)))


def test_rg31_postings_to_accounting(w):
    from modules.accounting import services as acc
    from modules.accounting.models import FiscalYear, JournalEntry, Ledger
    acc.install_defaults(entity_id=w.a.id)
    ledger = Ledger.objects.get(entity=w.a)
    if not FiscalYear.objects.filter(ledger=ledger, start=TODAY.replace(month=1, day=1)).exists():
        acc.open_fiscal_year(actor=None, ledger=ledger, start=TODAY.replace(month=1, day=1))
    journal = ledger.journals.filter(kind="cash").first() or ledger.journals.first()
    accounts = list(ledger.accounts.values_list("code", flat=True)[:2])
    AccountingRule.objects.filter(entity=w.a, operation="deposit").update(
        journal_code=journal.code, debit_account=accounts[0], credit_account=accounts[1])
    t = s.post_savings(w.acc, kind="deposit", amount=7000, actor=w.manager)
    e = JournalEntry.objects.get(source="microfinance", source_ref=f"deposit:E{t.pk}")
    assert e.lines.count() == 2
    s.post_savings(w.acc, kind="withdrawal", amount=1000, actor=w.manager)    # no rule: nothing posted
    assert JournalEntry.objects.filter(source="microfinance").count() == 1


def test_reports_and_api(w):
    o = loan(w, amount="200000", months=6)
    assert w.api.post(f"/api/v1/microfinance/loans/{o.pk}/submit", {}, format="json").status_code == 200
    assert w.api.post(f"/api/v1/microfinance/loans/{o.pk}/approve", {}, format="json").status_code == 422  # RG12
    loan_flow.run(o, "cancel", actor=w.manager, data={"reason": "Test"})
    schema = w.api.get("/api/v1/microfinance/_schema").json()
    loans = next(x for x in schema["resources"] if x["slug"] == "loans")
    assert {"submit", "approve", "reschedule", "repay"} <= {a["name"] for a in loans["actions"]}
    disbursed(w, on=TODAY - dt.timedelta(days=45), months=6)
    assert s.aging(entity_id=w.a.pk)[0]["loans"] == 1
    assert s.regulatory(entity_id=w.a.pk)["members"]["women"] == 1
    assert s.deposits(entity_id=w.a.pk)[0]["accounts"] == 1
    assert s.disbursements(entity_id=w.a.pk, start=TODAY - dt.timedelta(days=60), end=TODAY)["count"] == 1
    r = w.api.get(f"/api/v1/microfinance/reports/r10?entity={w.a.pk}")
    assert r.status_code == 200 and r.json()["result"]["loans"] == 1
    assert w.api_nobody.get(f"/api/v1/microfinance/reports/r10?entity={w.a.pk}").status_code == 403


def test_configuration_checks_c01_c05(w):
    from omni.core.configuration import is_configured, status
    import modules.microfinance.settings  # noqa: F401  (registers the checks)
    codes = {c.code: c for c in status("microfinance", w.a.pk)}
    assert {"C01", "C02", "C03", "C04", "C05"} <= set(codes)
    assert is_configured("microfinance", w.a.pk)
    CashDesk.objects.filter(entity=w.a).update(is_active=False)
    assert not is_configured("microfinance", w.a.pk)                    # C05 with P16 on
    set_setting("microfinance", "cash.require_session", False, actor=w.admin, target_id=w.a.pk)
    assert is_configured("microfinance", w.a.pk)
    LoanProduct.objects.filter(entity=w.a).update(is_active=False)
    assert not is_configured("microfinance", w.a.pk)                    # C01


def test_rg33_term_deposit_renewal(w):
    SavingsProduct.objects.filter(entity=w.a, code="booked").update(auto_renew=True)
    term = open_account(w, w.member, "booked")
    SavingsAccount.objects.filter(pk=term.pk).update(maturity=TODAY)
    assert s.renew_term_deposits(entity_id=w.a.pk, on=TODAY) == 1
    assert SavingsAccount.objects.get(pk=term.pk).maturity > TODAY
