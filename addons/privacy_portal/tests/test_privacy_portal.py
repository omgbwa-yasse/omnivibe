import pytest

from addons.portal.forms import submit
from addons.privacy_portal import services as s
from addons.privacy_portal.models import OnlineRequest
from modules.contacts.models.contact import Contact
from modules.privacy.models import SubjectRequest
from modules.privacy.tests.conftest import co  # noqa: F401
from omni.core.models import Entity

pytestmark = pytest.mark.django_db


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setattr(s, "_on", lambda entity_id: True)


def test_request_filed_from_portal(co, on):  # noqa: F811
    who = Contact.objects.create(entity=co.ent, kind="person", name="Awa", email="awa@example.org")
    msg = submit(s.FORM, who, {"kind": "access", "description": "Copie de mon dossier"})
    r = SubjectRequest.objects.get(entity=co.ent)
    assert r.number in msg and r.channel == "portal" and r.requester_contact == "awa@example.org"
    assert OnlineRequest.objects.filter(contact=who, request=r).exists()
    sec = s.section(who)
    assert sec[0]["rows"][0]["id"] == str(r.pk) and sec[0]["forms"] == [s.FORM]
    other = Contact.objects.create(entity=co.ent, kind="person", name="Bob")
    assert s.section(other)[0]["rows"] == []
    assert Entity.objects.filter(pk=co.ent.pk).exists()


def test_open_requests_are_capped(co, on):  # noqa: F811
    from django.core.exceptions import ValidationError
    who = Contact.objects.create(entity=co.ent, kind="person", name="Awa", email="a@example.org")
    for _ in range(3):
        submit(s.FORM, who, {"kind": "erasure"})
    with pytest.raises(ValidationError):
        submit(s.FORM, who, {"kind": "erasure"})
