"""accounting_einvoice_archive: sealed at posting, chain verified, tampering detected, kept."""
import pytest
from django.db import transaction

from addons.accounting_einvoice_archive import services as s
from addons.accounting_einvoice_archive.models import Sealed
from modules.sales import services as sales
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_seal_chain(django_capture_on_commit_callbacks):
    w = shop_world()
    with django_capture_on_commit_callbacks(execute=True):
        a = sales.create_invoice(entity=w.entity, customer=w.contact(), lines=[{"label": "A", "unit_price": 1000}])
        b = sales.create_invoice(entity=w.entity, lines=[{"label": "B", "unit_price": 500}])
    sa, sb = Sealed.objects.get(document=a), Sealed.objects.get(document=b)
    assert (sa.sequence, sb.sequence) == (1, 2) and sb.previous == sa.sha256
    assert s.verify(w.entity.pk) == {"checked": 2, "intact": True, "broken": []}
    a.lines.update(label="Modifié")
    assert s.verify(w.entity.pk)["broken"] == [1]
    with pytest.raises(RuleError), transaction.atomic():
        sa.delete()
