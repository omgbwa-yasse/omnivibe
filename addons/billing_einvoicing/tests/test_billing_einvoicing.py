"""billing_einvoicing: subscription invoice sent with the tax_einvoicing provider of the issuer entity."""
import pytest

from addons.billing_einvoicing import services as s
from addons.billing_einvoicing.models import Submission
from modules.cloud_billing.models import BillingSettings, Invoice
from modules.cloud_billing.tests.test_billing import active, org  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_send(org):  # noqa: F811
    active(org)
    inv = Invoice.objects.get()
    s.on_issued("billing.invoice_issued", {"invoice_id": str(inv.pk)})
    assert not Submission.objects.exists()                  # RG01: no issuer entity
    bs = BillingSettings.get()
    bs.issuer_entity_id = org.entity.pk
    bs.save()
    s.on_issued("billing.invoice_issued", {"invoice_id": str(inv.pk)})
    sub = Submission.objects.get()
    assert sub.state == "accepted" and sub.tax_uid.startswith("DEMO-") and sub.payload["number"] == inv.number
    with pytest.raises(RuleError):
        s.send(sub)
