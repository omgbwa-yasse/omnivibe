import pytest
from django.test import Client

from addons.marketing_landing_pages import services as s
from addons.marketing_landing_pages.models import Page
from modules.crm.models import CaptureForm, Lead
from omni.sector import RuleError
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def test_page_online_and_lead_created():
    w = world("marketing", "crm")
    form = CaptureForm.objects.create(entity=w.a, code="lp", name="Offre", ask_consent=True)
    p = Page.objects.create(entity=w.a, title="Offre Noël", headline="<b>-20 %</b> sur tout", form=None,
                            sections=[{"title": "Pourquoi", "text": "Parce que <script>"}])
    with pytest.raises(RuleError):
        s.publish(p)
    p.form = form
    p.save()
    s.publish(p)
    c = Client()
    html = c.get(f"/api/v1/lp/{p.slug}").content.decode()
    assert "&lt;b&gt;-20 %&lt;/b&gt;" in html and "<script>" not in html
    r = c.post(f"/api/v1/lp/{p.slug}/submit", {"contact_name": "Awa", "email": "awa@example.org", "consent": "1"},
               REMOTE_ADDR="10.0.0.1")
    assert r.status_code == 200 and "Merci" in r.content.decode()
    p.refresh_from_db()
    assert (p.visits, p.conversions) == (1, 1) and Lead.objects.filter(entity=w.a, email="awa@example.org").exists()
    r = c.post(f"/api/v1/lp/{p.slug}/submit", {"contact_name": "Bob"}, REMOTE_ADDR="10.0.0.2")
    assert r.status_code == 400
    with pytest.raises(RuleError):
        p.color = "red"
        p.save()
