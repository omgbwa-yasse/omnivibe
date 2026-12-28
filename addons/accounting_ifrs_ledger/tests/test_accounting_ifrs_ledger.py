"""accounting_ifrs_ledger: longest prefix, unmapped accounts, restatements."""
import datetime as dt
from decimal import Decimal

import pytest

from addons.accounting_ifrs_ledger import services as s
from addons.accounting_ifrs_ledger.models import Adjustment, IfrsLine, Mapping, Report
from addons.accounting_consolidation.tests.test_accounting_consolidation import D, L, books
from modules.accounting import services as svc
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_ifrs_report():
    e = books("IFR")
    svc.post_entry(actor=None, entity_id=e.pk, journal_code="VT", date=D, label="Vente",
                   lines=[L("411", debit=Decimal(1000), partner_name="Client"), L("701", credit=Decimal(1000))])
    rec = IfrsLine.objects.create(entity=e, code="TR", name="Clients", statement="position")
    rev = IfrsLine.objects.create(entity=e, code="REV", name="Produits des activités ordinaires", statement="profit")
    other = IfrsLine.objects.create(entity=e, code="OTH", name="Autres", statement="profit")
    Mapping.objects.create(entity=e, prefix="4", line=other)
    Mapping.objects.create(entity=e, prefix="41", line=rec)
    end = dt.date(2026, 12, 31)
    with pytest.raises(RuleError):
        Adjustment.objects.create(entity=e, year_end=end, standard="IFRS 15", label="x", debit_line=rev,
                                  credit_line=rev, amount=1)
    Adjustment.objects.create(entity=e, year_end=end, standard="IFRS 15", label="Produit différé",
                              debit_line=rev, credit_line=rec, amount=200)
    r = s.compute(Report.objects.create(entity=e, start=dt.date(2026, 1, 1), end=end))
    rows = {x["code"]: x for x in r.rows}
    assert rows["TR"]["local"] == "1000.00" and rows["TR"]["ifrs"] == "800.00"
    assert [u["account"] for u in r.unmapped] == ["701"]
