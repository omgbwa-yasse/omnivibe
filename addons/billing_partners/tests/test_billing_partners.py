"""billing_partners: commission on paid invoice, once, months limit, statement."""
import datetime as dt
from decimal import Decimal

import pytest

from addons.billing_partners import services as s
from addons.billing_partners.models import Commission, Partner, PartnerAccount, Statement
from modules.cloud_billing.models import Invoice
from modules.cloud_billing.tests.test_billing import TODAY, active, org  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_commission(org):  # noqa: F811
    active(org)
    inv = Invoice.objects.get()
    p = Partner.objects.create(entity=org.entity, name="Revendeur Douala", commission_percent=10, months=12)
    PartnerAccount.objects.create(entity=org.entity, partner=p, account=org.account, since=TODAY)
    s.on_paid("billing.invoice_paid", {"invoice_id": str(inv.pk)})
    s.on_paid("billing.invoice_paid", {"invoice_id": str(inv.pk)})
    c = Commission.objects.get()
    assert c.amount == ((inv.subtotal - inv.discount) / 10).quantize(Decimal("0.01"))
    st = Statement.objects.create(entity=org.entity, partner=p)
    s.pay(st, reference="VIR-1")
    assert st.total == c.amount and st.state == "paid"
    with pytest.raises(RuleError):
        s.gather(st)
    PartnerAccount.objects.filter(partner=p).update(since=TODAY - dt.timedelta(days=500))
    Commission.objects.all().delete()
    s.on_paid("billing.invoice_paid", {"invoice_id": str(inv.pk)})
    assert not Commission.objects.exists()                  # beyond 12 months
