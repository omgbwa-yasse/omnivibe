"""Add-on correspondence_sign: an outgoing mail signed electronically."""

import pytest
from django.core.exceptions import PermissionDenied, ValidationError

from addons.correspondence_sign import services as s
from addons.documents_sign.tests.test_documents_sign import sign_as
from modules.correspondence.models import Mail
from modules.correspondence.tests.conftest import TODAY, register, svc, town  # noqa: F401

pytestmark = pytest.mark.django_db


def test_reply_signed(town, register, django_capture_on_commit_callbacks):  # noqa: F811
    incoming = register()
    with pytest.raises(ValidationError):
        s.start(actor=town.chief, mail=incoming)
    out = svc.register_mail(
        actor=town.clerk,
        entity_id=town.hall.id,
        direction="out",
        correspondent_id=town.ministry.id,
        subject="Réponse budget",
        date=TODAY,
    )
    with pytest.raises(PermissionDenied):
        s.start(actor=town.director, mail=out)
    with django_capture_on_commit_callbacks(execute=True):
        req = s.start(actor=town.chief, mail=out, signers=[{"name": "SG", "email": "sg@example.org"}])
    assert req.source_type == "correspondence.mail" and "Réponse budget" in s.body(out)
    with django_capture_on_commit_callbacks(execute=True):
        sign_as(req.signers.get())
    assert Mail.objects.get(pk=out.pk).has_digital_copy
    assert s.status(out)[0]["status"] == "signed"
