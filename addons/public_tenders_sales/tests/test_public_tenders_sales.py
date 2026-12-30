"""Add-on public_tenders_sales: one invoice per approved statement (RG01), the retention at the end (RG02)."""
import datetime as dt
from decimal import Decimal as D

import pytest

from addons.public_tenders_sales import services as ps
from modules.public_tenders import workflows as w
from modules.public_tenders.models import Buyer, Contract, RuleSet
from modules.public_tenders.tests.test_public_tenders import contract, order, refused, statement
from modules.sales.models import SalesDocument
from omni.core.permissions import PermissionDenied
from omni.testing import contact
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def test_statement_then_retention():
    x = world("public_tenders", "public_tenders_sales")
    x.buyer = Buyer.objects.create(entity=x.a, name="Commune")
    x.rules = RuleSet.objects.get(entity=x.a, code="CM")
    c = contract(x, retention_rate=D(10))
    order(c, x, "start", dt.date(2027, 1, 10))
    st = statement(c, x, 119250)
    refused("RG01", ps.invoice, st, x.manager)
    w.statement_flow.run(st, "send", actor=x.manager)
    st = w.statement_flow.run(st, "approve", actor=x.manager)
    refused("RG01", ps.invoice, st, x.manager)                               # the buyer has no contact yet
    x.buyer.contact = contact(x.a)
    x.buyer.save()
    st.refresh_from_db()
    with pytest.raises(PermissionDenied):
        ps.invoice(st, x.nobody)
    r = ps.invoice(st, x.manager)
    doc = SalesDocument.objects.get()
    assert abs(doc.total - st.net) <= D("0.02") and doc.customer == x.buyer.contact
    assert ps.invoice(st, x.manager) == r and SalesDocument.objects.count() == 1
    refused("RG02", ps.invoice_retention, c, x.manager)
    Contract.objects.filter(pk=c.pk).update(status="closed")
    ps.invoice_retention(Contract.objects.get(pk=c.pk), x.manager)
    assert abs(SalesDocument.objects.order_by("-id").first().total - D("11925")) <= D("0.02")
