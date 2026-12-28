import pytest

from modules.forms import services as fs
from modules.forms.models import Form
from modules.forms.workflows import form_flow
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def test_no_circuit_never_breaks_the_answer(django_capture_on_commit_callbacks):
    w = world("forms")
    form = Form.objects.get(entity=w.a, code="contact")
    Form.objects.filter(pk=form.pk).update(target="workflows", target_ref="inconnu")
    form.refresh_from_db()
    form_flow.run(form, "publish", actor=w.manager)
    with django_capture_on_commit_callbacks(execute=True):
        sub = fs.submit(
            form=form,
            data={"nom": "A", "email": "a@b.cd", "sujet": "Devis", "message": "x", "_consent": "1"},
            ip="3.3.3.3",
        )
    sub.refresh_from_db()
    assert sub.status == "received" and not sub.linked_ref.startswith("workflows")
