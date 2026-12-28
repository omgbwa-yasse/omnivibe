import pytest
from django.utils import timezone

from addons.privacy_consents import services as s
from addons.privacy_consents.models import Consent
from modules.contacts.models.contact import Contact
from modules.privacy.models import Processing
from modules.privacy.tests.conftest import co  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def _proc(ent, basis="consent", n="T1"):
    return Processing.objects.create(entity=ent, number=n, name="Newsletter", legal_basis=basis, status="active")


def test_consent_lifecycle(co):  # noqa: F811
    p = _proc(co.ent)
    who = Contact.objects.create(entity=co.ent, kind="person", name="Awa", email="awa@example.org")
    c = Consent.objects.create(entity=co.ent, contact=who, processing=p, channel="site", wording="J'accepte",
                               given_at=timezone.now())
    assert s.has_consent(who, p)
    c2 = Consent.objects.create(entity=co.ent, contact=who, processing=p, channel="papier", wording="J'accepte",
                                given_at=timezone.now())
    c.refresh_from_db()
    assert c.state == "expired" and c2.state == "given"
    s.withdraw(c2, note="par courriel")
    assert not s.has_consent(who, p) and c2.history.filter(event="withdrawn").exists()
    with pytest.raises(RuleError):
        Consent.objects.create(entity=co.ent, contact=who, processing=_proc(co.ent, "contract", "T2"),
                               channel="x", wording="x", given_at=timezone.now())


def test_expiry(co):  # noqa: F811
    p = _proc(co.ent)
    who = Contact.objects.create(entity=co.ent, kind="person", name="Awa")
    Consent.objects.create(entity=co.ent, contact=who, processing=p, channel="site", wording="ok",
                           given_at=timezone.now(), expires_on=timezone.localdate().replace(year=2020))
    assert s.expire() == 1 and not s.has_consent(who, p)
