import pytest

from modules.crm.models import Lead
from modules.forms import services as fs
from modules.forms.models import Form
from modules.forms.workflows import form_flow
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def test_crm_target_creates_lead(django_capture_on_commit_callbacks):
    w = world("forms", "crm")
    form = Form.objects.get(entity=w.a, code="devis")
    Form.objects.filter(pk=form.pk).update(target="crm")
    form.refresh_from_db()
    form_flow.run(form, "publish", actor=w.manager)
    with django_capture_on_commit_callbacks(execute=True):
        sub = fs.submit(
            form=form,
            data={
                "nom": "Paul",
                "societe": "SOCAM",
                "email": "paul@socam.cm",
                "telephone": "+237 690 00 00 00",
                "budget": "2500000",
                "besoin": "Un site",
                "_consent": "1",
            },
            ip="9.9.9.9",
        )
    sub.refresh_from_db()
    lead = Lead.objects.get(entity=w.a, email="paul@socam.cm")
    assert sub.linked_ref == f"crm/leads/{lead.pk}" and lead.company_name == "SOCAM"
    assert str(lead.expected_revenue).startswith("2500000")
