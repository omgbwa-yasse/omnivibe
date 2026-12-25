"""Add-on budgets_purchases: RG01–RG03."""

from decimal import Decimal

import pytest

from addons.budgets_purchases import services as s
from modules.budgets.models import Commitment
from modules.budgets.tests.conftest import b, in_force  # noqa: F401 — fixture reused
from modules.purchases import services as po_svc
from omni.core.settings import set_setting
from omni.sector import RuleError
from omni.testing import UserFactory, contact
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(b):  # noqa: F811
    in_force(b)
    b.supplier = contact(b.entity, "Papeterie du Littoral", kind="organization")
    b.root = UserFactory(is_superuser=True)
    return b


def order(w, amount, confirm=True):
    return po_svc.create_order(
        entity=w.entity,
        supplier=w.supplier,
        confirm=confirm,
        lines=[{"label": "Ramettes A4", "quantity": 1, "unit_price": amount}],
    )


def test_rg01_confirm_commits(w):
    po = order(w, "200000")
    c = Commitment.objects.get(source="purchases")
    assert c.line == w.supplies and c.amount == Decimal("200000") and c.state == "open" and not c.over_budget
    assert Decimal(s.check(po)[0]["available"]) == 300000


def test_rg02_block_and_warn(w):
    set_setting("budgets", "control.mode", "block", actor=w.root, target_id=w.entity.pk)
    with pytest.raises(RuleError, match="Budget insuffisant"):
        order(w, "600000")
    assert not Commitment.objects.exists()
    set_setting("budgets", "control.mode", "warn", actor=w.root, target_id=w.entity.pk)
    order(w, "600000")
    assert Commitment.objects.get().over_budget


def test_rg03_receive_consumes_cancel_releases(w):
    a = order(w, "100000")
    po_svc.receive(a)
    assert s.commitments(a).get().state == "consumed"
    b2 = order(w, "50000")
    po_svc.cancel_order(b2)
    assert s.commitments(b2).get().state == "released"


def test_api(w):
    po = order(w, "100000")
    api = client(w.officer)
    assert api.get(f"/api/v1/budgets_purchases/commitments?entity={w.entity.pk}").json()["items"][0]["amount"]
    assert api.get(f"/api/v1/budgets_purchases/orders/{po.pk}/check").status_code == 200
    assert client(w.outsider).get(f"/api/v1/budgets_purchases/orders/{po.pk}/check").status_code == 404
