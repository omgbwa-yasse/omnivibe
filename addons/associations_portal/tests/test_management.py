"""Management of an association by its members: scope, profiles, delegations."""
import datetime as dt

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from addons.associations_portal.defaults import install
from addons.associations_portal.models import Delegation, MemberRight, PortalAccount, PortalProfile
from modules.associations.models import (
    Association,
    AssociationType,
    Meeting,
    Member,
    MemberCategory,
    Organ,
    Payment,
    Section,
)
from omni.core.models import AuditLog
from omni.core.permissions import accessible_entities, has_perm, lend
from omni.testing import contact
from omni.vertical_testing import client, world


def url(association, rest=""):
    return f"/api/v1/associations_portal/manage/{association.pk}/{rest}"


@pytest.fixture
def w(db):
    w = world("associations", "associations_portal")
    w.today = timezone.localdate()
    w.category = MemberCategory.objects.get(entity=w.a, code="actif")

    def association(code):
        return Association.objects.create(entity=w.a, code=code, name=f"Association {code}", legal_form="de_facto",
                                          type=AssociationType.objects.get(entity=w.a, code="amicale"))

    def person(name, assoc):
        member = Member.objects.create(entity=w.a, association=assoc, contact=contact(w.a, name, "person"),
                                       category=w.category, applied_on=w.today, status="active")
        user = get_user_model().objects.create_user(username=name, password="x", email=f"{name}@example.test")
        PortalAccount.objects.create(entity=w.a, member=member, user=user, email=user.email, status="active")
        member.user, member.api = user, client(user)
        return member

    def give(member, code):
        return MemberRight.objects.create(entity=w.a, member=member,
                                          profile=PortalProfile.objects.get(entity=w.a, code=code))
    w.give = give
    w.one, w.two = association("UN"), association("DEUX")
    w.boss, w.simple, w.stranger = person("chef", w.one), person("simple", w.one), person("autre", w.two)
    give(w.boss, "gestionnaire")
    return w


def test_defaults_are_idempotent(w):
    assert install(w.a) == 0


def test_ordinary_member_manages_nothing(w):
    for api in (w.simple.api, w.stranger.api, w.api):
        assert api.get(url(w.one, "_schema")).status_code == 403
        assert api.get(url(w.one, "members")).status_code == 403
        assert api.get(url(w.one, "delegations")).status_code == 403
    assert w.simple.api.get("/api/v1/associations_portal/me").json()["accounts"][0]["management"] == {
        "areas": [], "can_delegate": False}


def test_manager_sees_only_the_records_of_the_association(w):
    data = w.boss.api.get(url(w.one, "members")).json()
    assert {r["id"] for r in data["data"]} == {w.boss.pk, w.simple.pk}
    # the caller cannot widen the scope with a filter, an entity or an id
    data = w.boss.api.get(url(w.one, "members"), {"association_id": w.two.pk, "entity": w.b.pk}).json()
    assert {r["id"] for r in data["data"]} == {w.boss.pk, w.simple.pk}
    assert w.boss.api.get(url(w.one, "members"), {"contact__email__startswith": "a"}).status_code == 400
    assert w.boss.api.get(url(w.one, f"members/{w.stranger.pk}")).status_code == 404
    assert w.boss.api.post(url(w.one, f"members/{w.stranger.pk}/suspend"), {"reason": "x"},
                           format="json").status_code == 404
    assert w.boss.api.get(url(w.two, "members")).status_code == 403
    # and the ordinary screens of the administrator stay closed
    assert w.boss.api.get("/api/v1/associations/members").json()["total"] == 0
    assert w.boss.api.get("/api/v1/associations/_schema").status_code == 403


def test_manager_admits_a_new_member(w):
    r = w.boss.api.post(url(w.one, "members"), {
        "person_name": "Awa Ndiaye", "person_phone": "699000000", "category_id": w.category.pk,
        "applied_on": w.today.isoformat(), "association_id": w.two.pk}, format="json")
    assert r.status_code == 201, r.content
    member = Member.objects.get(pk=r.json()["id"])
    assert (member.association, member.contact.name, member.status) == (w.one, "Awa Ndiaye", "applicant")
    r = w.boss.api.post(url(w.one, f"members/{member.pk}/admit"), {}, format="json")
    assert r.status_code == 200, r.content
    member.refresh_from_db()
    assert member.status == "active" and member.number
    assert AuditLog.objects.filter(actor=w.boss.user, action="admit").exists()
    assert w.boss.api.get(url(w.one, "members"), {"q": "ndiaye"}).json()["total"] == 1   # found by name


def test_refused_member_leaves_no_contact_behind(w):
    from modules.contacts.models import Contact
    r = w.boss.api.post(url(w.one, "members"), {"person_name": "Sans catégorie"}, format="json")
    assert r.status_code == 422
    assert not Contact.objects.filter(name="Sans catégorie").exists()
    r = w.boss.api.post(url(w.one, "members"), {"category_id": w.category.pk}, format="json")
    assert "person_name" in r.json()["errors"]


def test_links_to_another_association_are_rolled_back(w):
    section = Section.objects.create(entity=w.a, association=w.two, code="S", name="Section étrangère")
    r = w.boss.api.patch(url(w.one, f"members/{w.simple.pk}"), {"section_id": section.pk}, format="json")
    assert r.status_code in (403, 422)
    w.simple.refresh_from_db()
    assert w.simple.section_id is None
    organ = Organ.objects.create(entity=w.a, association=w.two, kind="board", name="Bureau étranger")
    r = w.boss.api.post(url(w.one, "meetings"), {"organ_id": organ.pk, "title": "X", "agenda": "Y",
                                                 "starts_at": timezone.now().isoformat()}, format="json")
    assert r.status_code in (403, 422)
    assert not Meeting.objects.exists()
    # moving a record to the other association is ignored
    r = w.boss.api.patch(url(w.one, f"members/{w.simple.pk}"), {"association_id": w.two.pk, "profession": "Maçon"},
                         format="json")
    assert r.status_code == 200
    w.simple.refresh_from_db()
    assert (w.simple.association, w.simple.profession) == (w.one, "Maçon")


def test_a_profile_opens_only_its_areas(w):
    w.give(w.simple, "tresorier")
    schema = w.simple.api.get(url(w.one, "_schema")).json()
    assert schema["areas"] == ["finances"] and schema["can_delegate"] is False
    r = w.simple.api.post(url(w.one, "payments"), {"member_id": w.boss.pk, "date": w.today.isoformat(),
                                                   "kind": "donation", "amount": "5000"}, format="json")
    assert r.status_code == 201, r.content
    assert Payment.objects.get().association == w.one and r.json()["member_label"] == "chef"
    assert w.simple.api.get(url(w.one, "meetings")).json()["data"] == []      # lookup only
    assert w.simple.api.post(url(w.one, "meetings"), {}, format="json").status_code == 403
    row = w.simple.api.get(url(w.one, "members")).json()["data"][0]           # names for the payment form only
    assert set(row) == {"id", "_label"}
    assert w.simple.api.get(url(w.one, f"members/{w.boss.pk}")).status_code == 403
    assert w.simple.api.get(url(w.one, "aids")).status_code == 403


def test_every_screen_of_the_manager_opens(w):
    schema = w.boss.api.get(url(w.one, "_schema")).json()
    keys = {r["slug"] for r in schema["resources"]}
    assert {"members", "payments", "meetings", "activities", "aids", "documents", "partners"} <= keys
    assert "investitures" not in keys                                         # political parties only
    for r in schema["resources"]:
        assert "association_id" not in {f["name"] for f in r["fields"]}
        assert all(f["related"] for f in r["fields"] if f["type"] == "relation" and f["writable"])
        assert w.boss.api.get(f"/api/v1/{r['endpoint']}").status_code == 200, r["slug"]


def test_delegation_lasts_as_long_as_the_right_of_the_grantor(w):
    r = w.boss.api.post(url(w.one, "delegations"), {"member_id": w.simple.pk, "area": "finances"}, format="json")
    assert r.status_code == 201, r.content
    assert w.simple.api.get(url(w.one, "payments")).status_code == 200
    assert w.simple.api.get(url(w.one, "aids")).status_code == 403
    # what was lent cannot be lent again
    assert w.simple.api.post(url(w.one, "delegations"), {"member_id": w.boss.pk, "area": "finances"},
                             format="json").status_code == 403
    right = MemberRight.objects.get(member=w.boss)
    right.archived_at = timezone.now()
    right.save()
    assert w.simple.api.get(url(w.one, "payments")).status_code == 403
    assert w.boss.api.get(url(w.one, "_schema")).status_code == 403


def test_delegation_can_be_revoked_and_expires(w):
    pk = w.boss.api.post(url(w.one, "delegations"), {"member_id": w.simple.pk, "area": "life"},
                         format="json").json()["id"]
    assert w.simple.api.post(url(w.one, f"delegations/{pk}/revoke")).status_code == 403
    assert w.boss.api.post(url(w.one, f"delegations/{pk}/revoke")).status_code == 200
    assert w.simple.api.get(url(w.one, "partners")).status_code == 403
    Delegation.objects.create(entity=w.a, grantor=w.boss, member=w.simple, area="life",
                              valid_until=w.today - dt.timedelta(days=1))
    assert w.simple.api.get(url(w.one, "_schema")).status_code == 403


def test_delegation_stays_in_the_association(w):
    for body in ({"member_id": w.stranger.pk, "area": "life"}, {"member_id": w.boss.pk, "area": "life"},
                 {"member_id": "abc", "area": "life"},
                 {"member_id": w.simple.pk, "area": "life", "valid_until": "2000-01-01"}):
        assert w.boss.api.post(url(w.one, "delegations"), body, format="json").status_code == 422, body
    assert w.boss.api.post(url(w.one, "delegations"), {"member_id": w.simple.pk, "area": "nope"},
                           format="json").status_code == 403


def test_suspended_member_loses_everything(w):
    Member.objects.filter(pk=w.boss.pk).update(status="suspended")
    assert w.boss.api.get(url(w.one, "_schema")).status_code == 403


def test_lent_rights_end_with_the_block(w):
    user = w.simple.user
    with lend(user, ["associations.view_member"], entity_id=w.a.pk):
        assert has_perm(user, "associations.view_member", entity_id=w.a.pk)
        assert not has_perm(user, "associations.add_member", entity_id=w.a.pk)
        assert not has_perm(user, "associations.view_member", entity_id=w.b.pk)
        assert not has_perm(w.stranger.user, "associations.view_member", entity_id=w.a.pk)
        assert accessible_entities(user).filter(pk=w.a.pk).exists()
    assert not has_perm(user, "associations.view_member", entity_id=w.a.pk)
    assert not accessible_entities(user).exists()
