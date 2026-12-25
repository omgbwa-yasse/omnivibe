"""Add-on hr_self_service: RG01–RG04."""
import pytest
from django.core.exceptions import ValidationError

from addons.hr_self_service import services as s
from addons.hr_self_service.models import ChangeRequest as CR
from modules.attendance.tests.conftest import company  # noqa: F401 — fixture
from omni.core.permissions import PermissionDenied
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


def test_rg01_own_file_only_bank_masked(company):  # noqa: F811
    c = company
    c.alice.bank_account = "CM21 10005 00001 12345678901 23"
    c.alice.save(update_fields=["bank_account"])
    data = s.file_of(s.me(c.alice_user, c.hq.pk))
    assert data["employee"]["name"] == c.alice.full_name and data["contract"]["status"]
    bank = next(f for f in data["fields"] if f["field"] == "bank_account")
    assert bank["value"].endswith(" 23") and "12345678901" not in bank["value"]
    with pytest.raises(PermissionDenied):
        s.me(c.manager, c.hq.pk)                                         # no employee file linked


def test_rg02_rg03_phone_applies_at_once_bank_waits(company):  # noqa: F811
    c = company
    r = s.ask(user=c.alice_user, entity_id=c.hq.pk, field="phone", value="+237 699 00 11 22")
    c.alice.refresh_from_db()
    assert r.state == "approved" and c.alice.phone == "+237 699 00 11 22"
    r2 = s.ask(user=c.alice_user, entity_id=c.hq.pk, field="bank_account", value="CM21 99999 00001 11111111111 11")
    c.alice.refresh_from_db()
    assert r2.state == "pending" and c.alice.bank_account == ""
    with pytest.raises(ValidationError):                                 # one pending request per field
        s.ask(user=c.alice_user, entity_id=c.hq.pk, field="bank_account", value="autre")
    with pytest.raises(ValidationError):                                 # not in P01
        s.ask(user=c.alice_user, entity_id=c.hq.pk, field="last_name", value="X")


def test_rg03_rg04_hr_decides_never_own_request(company):  # noqa: F811
    c = company
    r = s.ask(user=c.alice_user, entity_id=c.hq.pk, field="address", value="Rue 1.234, Akwa")
    with pytest.raises(PermissionDenied):
        s.decide(actor=c.bob_user, request=r, approve=True)               # no HR right
    with pytest.raises(ValidationError):
        s.decide(actor=c.manager, request=r, approve=False)              # reason required
    s.decide(actor=c.manager, request=r, approve=True)
    c.alice.refresh_from_db()
    assert c.alice.address == "Rue 1.234, Akwa"
    with pytest.raises(ValidationError):
        s.decide(actor=c.manager, request=r, approve=True)               # already decided
    c.carol.user = c.manager
    c.carol.save(update_fields=["user"])
    own = s.ask(user=c.manager, entity_id=c.hq.pk, field="address", value="Bonapriso")
    with pytest.raises(PermissionDenied):
        s.decide(actor=c.manager, request=own, approve=True)


def test_api(company):  # noqa: F811
    c = company
    me = client(c.alice_user)
    assert me.get(f"/api/v1/hr_self_service/me?entity={c.hq.pk}").json()["employee"]["number"] == c.alice.number
    r = me.post("/api/v1/hr_self_service/requests", {"entity": c.hq.pk, "field": "mobile_money",
                                                     "value": "677112233"}, format="json")
    assert r.status_code == 201 and r.json()["state"] == "pending"
    assert me.get(f"/api/v1/hr_self_service/requests?entity={c.hq.pk}").status_code == 403
    hr = client(c.manager)
    items = hr.get(f"/api/v1/hr_self_service/requests?entity={c.hq.pk}").json()["items"]
    assert items[0]["new_value"] == "677112233"                           # HR with view_sensitive sees it
    r = hr.post(f"/api/v1/hr_self_service/requests/{items[0]['id']}/decide", {"decision": "reject",
                                                                              "reason": "Numéro d'un tiers"},
                format="json")
    assert r.json()["state"] == "rejected" and CR.objects.get().reason == "Numéro d'un tiers"
