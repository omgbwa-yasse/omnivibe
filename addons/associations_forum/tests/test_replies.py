"""Replies of the members in the forum of their association."""
import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from addons.associations_forum.models import ForumMessage, ForumTopic
from addons.associations_portal.models import MemberRight, PortalAccount, PortalProfile
from modules.associations.models import Association, AssociationType, Member, MemberCategory
from omni.testing import contact
from omni.vertical_testing import client, world


@pytest.fixture
def w(db):
    w = world("associations", "associations_portal", "associations_forum")

    def association(code):
        return Association.objects.create(entity=w.a, code=code, name=code, legal_form="de_facto",
                                          type=AssociationType.objects.get(entity=w.a, code="amicale"))

    def person(name, assoc):
        member = Member.objects.create(entity=w.a, association=assoc, contact=contact(w.a, name, "person"),
                                       category=MemberCategory.objects.get(entity=w.a, code="actif"),
                                       applied_on=timezone.localdate(), status="active")
        user = get_user_model().objects.create_user(username=name, password="x", email=f"{name}@example.test")
        PortalAccount.objects.create(entity=w.a, member=member, user=user, email=user.email, status="active")
        member.api = client(user)
        return member

    w.one, w.two = association("UN"), association("DEUX")
    w.awa, w.paul, w.other = person("Awa", w.one), person("Paul", w.one), person("Autre", w.two)
    w.topic = ForumTopic.objects.create(entity=w.a, association=w.one, title="Salubrité")
    w.url = f"/api/v1/associations_forum/topics/{w.topic.pk}/replies"
    return w


def test_a_reply_is_kept_and_seen_by_the_other_members(w):
    r = w.awa.api.post(w.url, {"body": "  Samedi matin ?  "}, format="json")
    assert r.status_code == 201, r.content
    assert ForumMessage.objects.get().body == "Samedi matin ?"
    data = w.paul.api.get(w.url).json()
    assert data["open"] and [(m["author"], m["mine"]) for m in data["data"]] == [("Awa", False)]
    assert w.awa.api.get(w.url).json()["data"][0]["mine"] is True


def test_only_active_members_of_the_association(w):
    for api in (w.other.api, w.api):
        assert api.get(w.url).status_code == 404
        assert api.post(w.url, {"body": "x"}, format="json").status_code == 404
    Member.objects.filter(pk=w.paul.pk).update(status="suspended")
    assert w.paul.api.post(w.url, {"body": "x"}, format="json").status_code == 404
    assert not ForumMessage.objects.exists()


def test_empty_messages_and_closed_topics_are_refused(w):
    assert w.awa.api.post(w.url, {"body": "   "}, format="json").status_code == 422
    ForumTopic.objects.filter(pk=w.topic.pk).update(status="closed")
    assert w.awa.api.post(w.url, {"body": "x"}, format="json").status_code == 409
    assert w.awa.api.get(w.url).json()["open"] is False
    assert not ForumMessage.objects.exists()


def test_the_manager_sees_the_messages_and_archived_ones_leave_the_discussion(w):
    MemberRight.objects.create(entity=w.a, member=w.awa,
                               profile=PortalProfile.objects.get(entity=w.a, code="gestionnaire"))
    w.paul.api.post(w.url, {"body": "Hors sujet"}, format="json")
    base = f"/api/v1/associations_portal/manage/{w.one.pk}"
    assert w.awa.api.get(f"{base}/messages").json()["total"] == 1
    assert w.paul.api.get(f"{base}/messages").status_code == 403
    ForumMessage.objects.update(archived_at=timezone.now())
    assert w.paul.api.get(w.url).json()["data"] == []
