"""Add-on dashboards_share: secret link, read-only, limited in time, revocable."""

import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.test import Client
from django.utils import timezone

from addons.dashboards_share import services as s
from addons.dashboards_share.models import Link
from modules.dashboards.services import boards
from modules.dashboards.tests.conftest import org, test_indicators  # noqa: F401
from omni.core.permissions import PermissionDenied

pytestmark = pytest.mark.django_db


def test_link_lifecycle(org):  # noqa: F811
    d = boards.create_dashboard(actor=org.manager, entity_id=org.ent.pk, name="Ventes")
    boards.add_widget(actor=org.manager, dashboard=d, indicator="test.sales")
    with pytest.raises(PermissionDenied):
        s.create(user=org.employee, dashboard=d)
    with pytest.raises(ValidationError):
        s.create(user=org.manager, dashboard=d, days=400)
    link, token = s.create(user=org.manager, dashboard=d, days=7, label="Conseil")
    assert link.token_hash != token and len(token) > 30
    r = Client().get(f"/api/v1/dashboards_share/public/{token}")
    assert r.status_code == 200 and r.json()["name"] == "Ventes" and len(r.json()["widgets"]) == 1
    assert Link.objects.get().views == 1
    assert Client().get("/api/v1/dashboards_share/public/faux").status_code == 404
    Link.objects.update(expires_at=timezone.now() - dt.timedelta(minutes=1))
    assert Client().get(f"/api/v1/dashboards_share/public/{token}").status_code == 404
    Link.objects.update(expires_at=timezone.now() + dt.timedelta(days=1))
    s.revoke(user=org.manager, link=Link.objects.get())
    assert Client().get(f"/api/v1/dashboards_share/public/{token}").status_code == 404
    assert s.row(Link.objects.get())["state"] == "revoked"
