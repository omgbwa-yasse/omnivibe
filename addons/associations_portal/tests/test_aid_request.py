"""Aid request sent from the portal, without the transaction pytest usually opens around a test."""
import datetime as dt

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from addons.associations_portal.models import PortalAccount
from modules.associations.models import AidKind, Association, AssociationType, Member, MemberCategory
from omni.testing import contact
from omni.vertical_testing import client, world


@pytest.mark.django_db(transaction=True)
def test_an_aid_request_is_numbered_and_saved():
    w = world("associations", "associations_portal")
    today = timezone.localdate()
    association = Association.objects.create(entity=w.a, code="UN", name="Un", legal_form="de_facto",
                                             type=AssociationType.objects.get(entity=w.a, code="amicale"))
    member = Member.objects.create(entity=w.a, association=association, contact=contact(w.a, "Awa", "person"),
                                   category=MemberCategory.objects.get(entity=w.a, code="actif"),
                                   applied_on=today, admitted_on=today - dt.timedelta(days=400), status="active")
    user = get_user_model().objects.create_user(username="awa", password="x", email="awa@example.test")
    PortalAccount.objects.create(entity=w.a, member=member, user=user, email=user.email, status="active")
    data = {"member_id": member.pk, "kind_id": AidKind.objects.get(entity=w.a, code="maladie").pk,
            "event_date": today.isoformat()}
    r = client(user).post("/api/v1/associations_portal/aids", data, format="json")
    assert r.status_code == 201, r.content
    assert member.aids.get().number == r.json()["number"] != ""
    # a refused request leaves nothing behind
    data["event_date"] = (today + dt.timedelta(days=5)).isoformat()
    assert client(user).post("/api/v1/associations_portal/aids", data, format="json").status_code == 422
    assert member.aids.count() == 1
