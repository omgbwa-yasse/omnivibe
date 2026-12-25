"""Add-on workflows_sign: a signature step is signed electronically, then approved."""

import pytest

from addons.documents_sign.models import SignatureRequest
from addons.documents_sign.tests.test_documents_sign import sign_as
from modules.workflows.models import Signature
from modules.workflows.tests.test_workflows import circuit, request, task_of, w  # noqa: F401

pytestmark = pytest.mark.django_db


def test_signature_step(w, django_capture_on_commit_callbacks):  # noqa: F811
    w.boss.email = "dg@example.org"
    w.boss.save(update_fields=["email"])
    d = circuit(w, steps=(("sign", {"assignment": "user", "assignee_user": w.boss, "kind": "signature"}),))
    with django_capture_on_commit_callbacks(execute=True):
        i = request(w, d)
    t = task_of(i)
    req = SignatureRequest.objects.get(source_type="workflows.signature")
    assert req.signers.get().email == "dg@example.org"
    with django_capture_on_commit_callbacks(execute=True):
        sign_as(req.signers.get())
    assert Signature.objects.get(task=t).status == "signed"
    i.refresh_from_db()
    assert i.status == "approved"
