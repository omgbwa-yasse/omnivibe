import pytest

from addons.crm_enrichment import services as s
from addons.crm_enrichment.models import Enrichment
from modules.crm.models import AccountDomain, Lead
from omni.testing import contact
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def test_fill_only_empty_fields(monkeypatch):
    monkeypatch.setattr("omni.core.activation.is_enabled", lambda *a, **k: True)
    w = world("crm")
    firm = contact(w.a, "BTP Sarl")
    firm.city, firm.country = "Douala", "CM"
    firm.save()
    AccountDomain.objects.create(entity=w.a, account=firm, domain="btp.cm")
    lead = Lead.objects.create(entity=w.a, title="Devis", email="paul@btp.cm", phone="699 00 11 22", city="Kribi")
    e = Enrichment.objects.get(lead=lead)
    lead.refresh_from_db()
    assert e.account == firm and lead.company_name == "BTP Sarl" and lead.city == "Kribi"
    assert lead.phone == "699 00 11 22" and e.filled["phone"] == "suggestion : +237699001122" and "company_name" in e.filled and "city" not in e.filled
    assert s.norm_phone("+33 6 12 34 56 78") == "+33612345678"
