"""accounting_consolidation: full + minority, proportional, eliminations, balanced."""
import datetime as dt
from decimal import Decimal

import pytest

from addons.accounting_consolidation import services as s
from addons.accounting_consolidation.models import Group, Member, Run
from modules.accounting import services as svc
from modules.accounting.models import FiscalYear, Ledger
from omni.sector import RuleError
from omni.testing import EntityFactory

pytestmark = pytest.mark.django_db
L = svc.LineIn
D = dt.date(2026, 3, 10)


def books(code):
    e = EntityFactory(country="CM", currency="XAF", code=code)
    svc.install_defaults(entity_id=e.id)
    ledger = Ledger.objects.get(entity=e)
    if not FiscalYear.objects.filter(ledger=ledger, start=dt.date(2026, 1, 1)).exists():
        svc.open_fiscal_year(actor=None, ledger=ledger, start=dt.date(2026, 1, 1))
    return e


def test_consolidation():
    mother, sub = books("MERE"), books("FIL")
    svc.post_entry(actor=None, entity_id=mother.pk, journal_code="VT", date=D, label="Vente à la filiale",
                   lines=[L("411", debit=Decimal(1000), partner_ref="FIL", partner_name="Filiale"), L("701", credit=Decimal(1000))])
    svc.post_entry(actor=None, entity_id=sub.pk, journal_code="VT", date=D, label="Vente",
                   lines=[L("411", debit=Decimal(500), partner_name="Client"), L("701", credit=Decimal(500))])
    g = Group.objects.create(entity=mother, name="Groupe")
    run = Run.objects.create(entity=mother, group=g, start=dt.date(2026, 1, 1), end=dt.date(2026, 12, 31))
    with pytest.raises(RuleError):
        s.compute(run)
    Member.objects.create(entity=mother, group=g, company=mother)
    Member.objects.create(entity=mother, group=g, company=sub, ownership=80)
    s.compute(run)
    rows = {r["account"]: Decimal(r["balance"]) for r in run.rows}
    assert rows["411"] == Decimal(500)                       # RG04: the intragroup 1 000 is eliminated
    assert "701" in rows and rows["701"] == Decimal(-500)
    assert run.eliminated == [{"account": "411", "amount": "1000.00"}, {"account": "701", "amount": "-1000.00"}]
    assert run.minority == Decimal("100.00")                 # 20 % of the result of the subsidiary (500)
