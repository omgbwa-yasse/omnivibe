import pytest

from addons.contacts_consent import services as s
from modules.contacts.models.contact import Contact
from omni.testing import EntityFactory

pytestmark = pytest.mark.django_db


def test_channel_preferences():
    ent = EntityFactory()
    c = Contact.objects.create(entity=ent, kind="person", name="Awa")
    assert not s.may_contact(c, "sms")                       # opt-in by default
    assert s.may_contact(c, "sms", "service")
    p = s.set_preference(c, "sms", True, source="formulaire")
    assert s.may_contact(c, "sms")
    s.opt_out(c, "sms")
    assert not s.may_contact(c, "sms") and p.changes.count() == 2
    s.opt_out_everything(c)
    assert not s.may_contact(c, "email") and s.may_contact(c, "email", "service")
