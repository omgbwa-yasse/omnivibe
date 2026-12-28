import pytest
from django.core.exceptions import ValidationError

from addons.portal.forms import submit
from addons.projects_client_portal import services as s
from addons.projects_client_portal.models import Access, Deliverable
from modules.contacts.models.contact import Contact
from modules.projects.tests.conftest import office  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_client_follows_and_approves(office, monkeypatch):  # noqa: F811
    monkeypatch.setattr(s, "is_enabled", lambda *a: True)
    p = office.make()
    client = Contact.objects.create(entity=office.hall, kind="person", name="M. Client")
    Access.objects.create(project=p, contact=client)
    p.status = "active"
    p.save(update_fields=["status"])
    d = Deliverable.objects.create(project=p, title="Plans")
    with pytest.raises(RuleError):
        s.submit(d)
    d.link = "https://example.org/plans.pdf"
    s.submit(d)
    sec = s.section(client)
    assert sec and any("Plans" in r["title"] for r in sec[0]["rows"])
    with pytest.raises(ValidationError):
        submit(s.FORM, client, {"deliverable": str(d.pk), "decision": "changes"})
    submit(s.FORM, client, {"deliverable": str(d.pk), "decision": "changes", "comment": "Ajouter les cotes"})
    d.refresh_from_db()
    assert d.state == "changes"
    s.submit(d)
    assert d.version == 2
    submit(s.FORM, client, {"deliverable": str(d.pk), "decision": "approve"})
    d.refresh_from_db()
    assert d.state == "approved" and d.answered_by == "M. Client"
