import pytest

from modules.marketing.models import MailingList, Subscription
from modules.website.testing import online_site, post
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def test_newsletter_signup_needs_consent():
    w = world("website")
    MailingList.objects.get_or_create(entity=w.a, code="newsletter", defaults={"name": "Lettre"})
    site, c = online_site(w.a, [{"type": "newsletter", "data": {"title": "Restez informé"}}])
    assert "Je m" in c.get(f"/api/v1/s/{site.slug}/").content.decode()
    assert post(c, site, "newsletter", {"list": "newsletter", "email": "a@b.cd"}).status_code == 422
    r = post(c, site, "newsletter", {"list": "newsletter", "email": "a@b.cd", "consent": "1"})
    assert r.status_code == 200 and Subscription.objects.filter(email="a@b.cd").exists()
