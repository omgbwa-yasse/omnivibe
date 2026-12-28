import pytest

from addons.contacts_enrichment import services as s
from addons.contacts_enrichment.models import Profile
from modules.contacts.models.contact import Contact
from omni.sector import RuleError
from omni.testing import EntityFactory

pytestmark = pytest.mark.django_db


def test_normalise_and_check():
    ent = EntityFactory()
    firm = Contact.objects.create(entity=ent, kind="company", name="BTP Sarl")
    p = Profile.objects.create(contact=firm, tax_id="m 0123 4567 8901 a", trade_register="RC/DLA/2019/B/1234",
                               website="www.btp.cm", linkedin="linkedin.com/company/btp")
    assert (p.tax_id, p.trade_register, p.domain) == ("M012345678901A", "CM-DLA-2019-B-1234", "btp.cm")
    assert p.linkedin.startswith("https://")
    with pytest.raises(RuleError, match="NIU"):
        Profile.objects.create(contact=Contact.objects.create(entity=ent, kind="company", name="X"), tax_id="123")
    with pytest.raises(RuleError, match="BTP Sarl"):
        Profile.objects.create(contact=Contact.objects.create(entity=ent, kind="company", name="Y"),
                               tax_id="M012345678901A")
    awa = Contact.objects.create(entity=ent, kind="person", name="Awa", email="awa@gmail.com", company=firm)
    assert Profile.objects.create(contact=awa).domain == "btp.cm"           # public mailbox → company domain
    assert s.find_by_domain(ent.id, "paul@btp.cm").contact == firm
