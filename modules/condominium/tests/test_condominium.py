"""Module 100: allocation, budget calls invoiced per co-owner, regularisation, assembly votes, works."""
import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.condominium import services as s
from modules.condominium.models import (AllocationKey, Assembly, Budget, BudgetLine, CallShare, Condominium,
                                        Expense, FundCall, KeyShare, Lot, Resolution, Works)
from modules.condominium.workflows import assembly_flow, budget_flow, call_flow, works_flow
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("condominium")
    w.condo = Condominium.objects.create(entity=w.a, code="RES1", name="Résidence Les Palmiers")
    w.owners = [contact(w.a, f"Copropriétaire {i}", kind="person") for i in range(3)]
    w.lots = [Lot.objects.create(entity=w.a, condominium=w.condo, number=str(i + 1), owner=o, shares=sh)
              for i, (o, sh) in enumerate(zip(w.owners, (500, 300, 200)))]
    w.general = AllocationKey.objects.create(entity=w.a, condominium=w.condo, code="gen", name="Générales",
                                             is_general=True)
    w.lift = AllocationKey.objects.create(entity=w.a, condominium=w.condo, code="lift", name="Ascenseur")
    KeyShare.objects.create(entity=w.a, key=w.lift, lot=w.lots[1], shares=1)
    KeyShare.objects.create(entity=w.a, key=w.lift, lot=w.lots[2], shares=1)
    w.budget = Budget.objects.create(entity=w.a, condominium=w.condo, year=2026)
    BudgetLine.objects.create(entity=w.a, budget=w.budget, key=w.general, label="Gardiennage",
                              amount=Decimal("1000000"))
    BudgetLine.objects.create(entity=w.a, budget=w.budget, key=w.lift, label="Ascenseur", amount=Decimal("400000"))
    return w


def test_contract_defaults(w):
    assert_contract("condominium")
    assert_defaults_idempotent("condominium", w.a)


def test_rg02_allocation_rounding_sums_exactly():
    out = s.allocate(Decimal("100"), {1: 1, 2: 1, 3: 1})
    assert sum(out.values()) == Decimal("100") and out[1] == Decimal("33.34")


def test_rg04_rg05_quarter_call_invoiced_per_owner(w):
    call = FundCall.objects.create(entity=w.a, condominium=w.condo, budget=w.budget, label="T1 2026",
                                   due_date=dt.date(2026, 1, 15))
    with pytest.raises(Exception, match="RG04"):
        call_flow.run(call, "issue", actor=w.manager)
    budget_flow.run(w.budget, "vote", actor=w.manager)
    call = call_flow.run(call, "issue", actor=w.manager)
    shares = {cs.lot_id: cs.amount for cs in CallShare.objects.filter(call=call)}
    # 250 000 general (50/30/20 %) + 100 000 lift (lots 2 and 3)
    assert shares == {w.lots[0].pk: Decimal("125000.00"), w.lots[1].pk: Decimal("125000.00"),
                      w.lots[2].pk: Decimal("100000.00")}
    assert call.total == Decimal("350000.00") and call.number.startswith("APF-")
    assert all(cs.invoice and cs.invoice.state == "posted" for cs in CallShare.objects.filter(call=call))
    balances = s.owner_balances(condominium_id=w.condo.pk)
    assert sorted(b["unpaid"] for b in balances) == [Decimal("100000.00"), Decimal("125000.00"),
                                                     Decimal("125000.00")]


def test_rg06_rg07_regularisation(w):
    budget_flow.run(w.budget, "vote", actor=w.manager)
    call_flow.run(FundCall.objects.create(entity=w.a, condominium=w.condo, budget=w.budget, label="T1",
                                          fraction=Decimal("1"), due_date=dt.date(2026, 1, 15)), "issue",
                  actor=w.manager)
    Expense.objects.create(entity=w.a, condominium=w.condo, budget=w.budget, key=w.general, date=dt.date(2026, 6, 1),
                           label="Gardiennage", amount=Decimal("1200000"))
    rows = {r["lot"]: r for r in s.regularisation(Budget.objects.get(pk=w.budget.pk))["lots"]}
    assert rows["1"]["balance"] == "100000.00"                   # 600 000 actual − 500 000 called
    assert rows["3"]["balance"] == "-160000.00"                  # 240 000 − 400 000 (200 000 + lift 200 000)


def test_rg08_rg09_assembly_votes_by_majority(w):
    a = Assembly.objects.create(entity=w.a, condominium=w.condo, date=timezone.now() + dt.timedelta(days=5))
    with pytest.raises(Exception, match="RG08"):
        assembly_flow.run(a, "convene", actor=w.manager)
    Assembly.objects.filter(pk=a.pk).update(date=timezone.now() + dt.timedelta(days=30))
    assembly_flow.run(a, "convene", actor=w.manager)
    assembly_flow.run(a, "hold", actor=w.manager, data={"present_shares": 1000})
    votes = {w.lots[0].pk: "abstain", w.lots[1].pk: "for", w.lots[2].pk: "against"}
    simple = Resolution.objects.create(entity=w.a, assembly=a, title="Approbation des comptes")
    assert s.cast_votes(simple, w.manager, {"votes": votes}).result == "adopted"       # 300 for > 200 against
    absolute = Resolution.objects.create(entity=w.a, assembly=a, title="Ravalement", majority="absolute")
    assert s.cast_votes(absolute, w.manager, {"votes": votes}).result == "rejected"    # 300 of 1000 is not > ½
    double = Resolution.objects.create(entity=w.a, assembly=a, title="Vente partie commune", majority="double")
    assert s.cast_votes(double, w.manager, {"votes": votes}).result == "rejected"      # 300 < ⅔ of the shares
    works = Works.objects.create(entity=w.a, condominium=w.condo, title="Ravalement", resolution=absolute)
    with pytest.raises(Exception, match="RG10"):
        works_flow.run(works, "approve", actor=w.manager)
    Works.objects.filter(pk=works.pk).update(resolution=simple)
    assert works_flow.run(works, "approve", actor=w.manager).status == "approved"


def test_api_isolation(w):
    assert w.api.get("/api/v1/condominium/lots").json()["total"] == 3
    assert w.api_nobody.get("/api/v1/condominium/lots").json()["total"] == 0
    assert w.api_b.get(f"/api/v1/condominium/condominiums/{w.condo.pk}").status_code == 404


def test_rg06_p03_expense_posted_to_accounting(w):
    """P03: a voted-budget expense becomes a balanced entry in the configured journal (605 / 401), once only."""
    import datetime as _dt

    from modules.accounting import services as acc
    from modules.accounting.models import FiscalYear, JournalEntry, Ledger
    from omni.vertical import BusinessRuleError

    acc.install_defaults(entity_id=w.a.id)
    ledger = Ledger.objects.get(entity=w.a)
    if not FiscalYear.objects.filter(ledger=ledger, start=_dt.date(2026, 1, 1)).exists():
        acc.open_fiscal_year(actor=None, ledger=ledger, start=_dt.date(2026, 1, 1))
    budget_flow.run(w.budget, "vote", actor=w.manager)
    supplier = contact(w.a, "Sécuri Plus", kind="company")
    e = Expense.objects.create(entity=w.a, condominium=w.condo, budget=w.budget, key=w.general, supplier=supplier,
                               date=dt.date(2026, 6, 1), label="Gardiennage juin", amount=Decimal("150000"))
    s.post_expense(e, w.manager, {})
    e.refresh_from_db()
    entry = JournalEntry.objects.get(pk=e.entry_ref)
    assert entry.journal.kind == "purchase" and entry.source == "condominium"
    lines = {ln.account.code: (ln.debit, ln.credit) for ln in entry.lines.select_related("account")}
    assert lines["605"] == (Decimal("150000"), Decimal("0"))
    assert lines["401"] == (Decimal("0"), Decimal("150000"))
    with pytest.raises(BusinessRuleError):
        s.post_expense(e, w.manager, {})
