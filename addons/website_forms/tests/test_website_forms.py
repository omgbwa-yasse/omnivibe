import pytest

from modules.forms.models import Form, Submission
from modules.forms.workflows import form_flow
from modules.website.testing import online_site, post
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def test_form_block_and_answer(django_capture_on_commit_callbacks):
    w = world("website", "forms")
    form = Form.objects.get(entity=w.a, code="contact")
    form_flow.run(form, "publish", actor=w.manager)
    site, c = online_site(w.a, [{"type": "form", "data": {"title": "Écrivez-nous", "form": "contact"}}])
    html = c.get(f"/api/v1/s/{site.slug}/").content.decode()
    assert "_do/form" in html and 'name="email"' in html
    r = post(
        c,
        site,
        "form",
        {"nom": "Awa", "email": "awa@example.org", "sujet": "Devis", "message": "Bonjour", "_consent": "1"},
        f"&form={form.slug}",
    )
    assert r.status_code == 200 and "bien été enregistrée" in r.content.decode()
    sub = Submission.objects.get(form=form)
    assert sub.source == "website" and sub.page_url == "/"
    r = post(c, site, "form", {"nom": "X", "_consent": "1"}, f"&form={form.slug}")
    assert r.status_code == 422 and "omni-err" in r.content.decode()
