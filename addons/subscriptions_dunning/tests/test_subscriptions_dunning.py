"""Add-on subscriptions_dunning: RG01–RG04."""

import datetime as dt
from decimal import Decimal

import pytest
from django.core import mail
from django.utils import timezone

from addons.subscriptions_dunning import services as s
from addons.subscriptions_dunning.models import Step
from modules.sales import services as sales
from modules.subscriptions import services as subs
from modules.subscriptions.models import Plan, Subscription
from omni.sector_testing import shop_world
from omni.testing import UserFactory
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


@pytest.fixture
def w():
    w = shop_world()
    w.plan = Plan.objects.create(
        entity=w.entity, name="Salle de sport mensuel", price=Decimal("15000"), period_months=1
    )
    c = w.contact("Aïcha Bello")
    c.email = "aicha@example.cm"
    c.save()
    w.sub = subs.subscribe(contact=c, plan=w.plan)
    w.inv = w.sub.last_invoice
    w.today = timezone.localdate()
    return w


def test_rg01_reminders_once_per_level(w):
    assert s.run(w.entity.pk, on=w.today + dt.timedelta(days=1)) == {"reminders": 0, "suspended": 0}
    assert s.run(w.entity.pk, on=w.today + dt.timedelta(days=4))["reminders"] == 1
    assert s.run(w.entity.pk, on=w.today + dt.timedelta(days=5))["reminders"] == 0
    assert s.run(w.entity.pk, on=w.today + dt.timedelta(days=11))["reminders"] == 1
    assert len(mail.outbox) == 2 and "15 000" in mail.outbox[0].body
    assert list(Step.objects.values_list("level", flat=True).order_by("level")) == [1, 2]


def test_rg02_rg03_suspend_then_reactivate_on_payment(w, django_capture_on_commit_callbacks):
    assert s.run(w.entity.pk, on=w.today + dt.timedelta(days=16))["suspended"] == 1
    assert Subscription.objects.get(pk=w.sub.pk).state == "suspended"
    with django_capture_on_commit_callbacks(execute=True):
        sales.register_payment(w.inv, amount=w.inv.balance, method="cash")
    assert Subscription.objects.get(pk=w.sub.pk).state == "active"
    assert Step.objects.filter(kind="reactivation").count() == 1


def test_rg04_no_address(w):
    c = w.sub.contact
    c.email = ""
    c.save()
    s.run(w.entity.pk, on=w.today + dt.timedelta(days=4))
    st = Step.objects.get()
    assert not st.ok and "e-mail" in st.error
    assert s.run(w.entity.pk, on=w.today + dt.timedelta(days=4))["reminders"] == 0


def test_api(w):
    root = UserFactory(is_superuser=True)
    r = client(root).get(f"/api/v1/subscriptions_dunning/unpaid?entity={w.entity.pk}")
    assert r.status_code == 200 and r.json()["items"][0]["invoice"] == w.inv.number
    assert client(w.user).get(f"/api/v1/subscriptions_dunning/unpaid?entity={w.entity.pk}").status_code == 403
    assert (
        client(root).post("/api/v1/subscriptions_dunning/run", {"entity": w.entity.pk}, format="json").status_code
        == 200
    )
