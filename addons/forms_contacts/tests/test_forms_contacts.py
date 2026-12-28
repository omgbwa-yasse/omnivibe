import pytest

from modules.contacts.models import Contact
from modules.forms import services as fs
from modules.forms.models import Form
from modules.forms.workflows import form_flow
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def test_answer_creates_then_reuses_contact(django_capture_on_commit_callbacks):
    w = world("forms")
    form = Form.objects.get(entity=w.a, code="contact")
    form_flow.run(form, "publish", actor=w.manager)
    data = {"nom": "Awa Ndiaye", "email": "Awa@Example.org", "sujet": "Devis", "message": "x", "_consent": "1"}
    with django_capture_on_commit_callbacks(execute=True):
        a = fs.submit(form=form, data=data, ip="1.2.3.4")
    with django_capture_on_commit_callbacks(execute=True):
        b = fs.submit(form=form, data=data, ip="1.2.3.5")
    a.refresh_from_db()
    b.refresh_from_db()
    assert a.contact_id and a.contact_id == b.contact_id
    assert Contact.objects.filter(entity=w.a, email="awa@example.org").count() == 1
