"""tax_einvoicing: sent at posting with the demo provider, rejected then sent again."""
import pytest

from addons.tax_einvoicing import services as s
from addons.tax_einvoicing.models import Submission
from modules.sales import services as sales
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_submission(django_capture_on_commit_callbacks):
    w = shop_world()
    with django_capture_on_commit_callbacks(execute=True):
        inv = sales.create_invoice(entity=w.entity, customer=w.contact(), lines=[{"label": "A", "unit_price": 1000}])
    sub = Submission.objects.get(document=inv)
    assert sub.state == "accepted" and sub.tax_uid.startswith("DEMO-") and sub.qr
    with pytest.raises(RuleError):
        s.send(sub)
    inv.lines.update(label=" ")
    sub2 = Submission.objects.create(entity=w.entity, document=sales.credit_note(inv, amount=100, reason="x"))
    sub2.document.lines.update(label="")
    s.send(sub2)
    assert sub2.state == "rejected" and "label" in sub2.error
    sub2.document.lines.update(label="Avoir")
    s.send(sub2)
    assert sub2.state == "accepted" and sub2.attempts == 2
