"""Add-on contracts_sign: a draft contract signed electronically becomes active."""

import datetime as dt

import pytest
from django.core.exceptions import PermissionDenied

from addons.contracts_sign import services as s
from addons.documents_sign.tests.test_documents_sign import sign_as
from modules.contracts.models import Contract, ContractType
from omni.sector_testing import shop_world
from omni.testing import UserFactory

pytestmark = pytest.mark.django_db


def test_contract_signed(django_capture_on_commit_callbacks):
    w = shop_world()
    t = ContractType.objects.create(entity=w.entity, code="bail", name="Bail", default_months=12)
    c = Contract.objects.create(
        entity=w.entity, type=t, party=w.contact(), title="Bail du dépôt", amount=900000, start_date=dt.date(2026, 1, 1)
    )
    with pytest.raises(PermissionDenied):
        s.start(actor=w.user, contract=c)
    boss = UserFactory(is_superuser=True, email="dg@example.org")
    with django_capture_on_commit_callbacks(execute=True):
        req = s.start(actor=boss, contract=c, signers=[{"name": "Client", "email": "client@example.org"}])
    assert "Bail du dépôt" in s.body(c)
    with django_capture_on_commit_callbacks(execute=True):
        sign_as(req.signers.get())
    c.refresh_from_db()
    assert c.state == Contract.State.ACTIVE and c.number
    assert s.status(boss, c)["contract"][0]["status"] == "signed"
