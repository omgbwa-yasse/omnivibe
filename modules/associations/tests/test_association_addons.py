"""Add-ons switched on or off per association: records, writes, actions, portal and rights follow the switch."""
import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils import timezone

from addons.associations_commissions.models import Commission
from addons.associations_crm.models import MemberInteraction
from addons.associations_portal.models import PortalAccount
from modules.associations import addons
from modules.associations.models import Association, AssociationType, Member, MemberCategory
from omni.testing import contact
from omni.vertical_testing import client, world

API = "/api/v1"


@pytest.fixture
def w(db):
    w = world("associations", "associations_crm", "associations_commissions")
    kind = AssociationType.objects.get(entity=w.a, code="quartier")
    w.one, w.two = (Association.objects.create(entity=w.a, code=c, name=f"Association {c}", type=kind,
                                               legal_form="de_facto") for c in ("A1", "A2"))
    w.party = Association.objects.create(entity=w.a, code="P1", name="Parti", legal_form="party",
                                         type=AssociationType.objects.get(entity=w.a, code="parti"))
    category = MemberCategory.objects.get(entity=w.a, code="actif")
    w.m1, w.m2 = (Member.objects.create(entity=w.a, association=a, contact=contact(w.a, f"Adhérent {a.code}"),
                                        category=category, applied_on=timezone.localdate(), status="active")
                  for a in (w.one, w.two))
    w.i1, w.i2 = (MemberInteraction.objects.create(entity=w.a, member=m, kind="call", subject="Appel")
                  for m in (w.m1, w.m2))
    return w


def switch(w, association, name, enabled, api=None):
    return (api or w.api).post(f"{API}/associations/associations/{association.pk}/addons",
                               {"addon": f"associations_{name}", "enabled": enabled}, format="json")


def test_switch_only_changes_the_chosen_association(w):
    response = switch(w, w.one, "crm", False)
    assert response.status_code == 200, response.content
    states = {a["name"]: a["enabled"] for a in response.json()["addons"]}
    assert states["associations_crm"] is False and states["associations_commissions"] is True
    w.one.refresh_from_db()
    w.two.refresh_from_db()
    assert not addons.addon_on("associations_crm", w.one)
    assert addons.addon_on("associations_crm", w.two) and w.two.enabled_addons is None


def test_records_of_an_association_without_the_addon_are_closed(w):
    switch(w, w.one, "crm", False)
    base = f"{API}/associations_crm/interactions"
    rows = w.api.get(f"{base}?entity={w.a.pk}").json()["data"]
    assert [r["id"] for r in rows] == [w.i2.pk] and rows[0]["_association_id"] == w.two.pk
    assert w.api.get(f"{base}/{w.i1.pk}").status_code == 404
    assert w.api.get(f"{base}/{w.i1.pk}/history").status_code == 404
    assert w.api.patch(f"{base}/{w.i1.pk}", {"subject": "X"}, format="json").status_code == 404
    assert w.api.post(f"{base}/{w.i1.pk}/archive", {}, format="json").status_code == 404
    new = {"entity_id": w.a.pk, "kind": "call", "subject": "Nouveau"}
    assert w.api.post(base, {**new, "member_id": w.m1.pk}, format="json").status_code == 422
    assert w.api.post(base, {**new, "member_id": w.m2.pk}, format="json").status_code == 201
    # A record cannot be moved to an association that does not have the add-on either.
    assert w.api.patch(f"{base}/{w.i2.pk}", {"member_id": w.m1.pk}, format="json").status_code == 422
    # Nothing was deleted: the records come back with the add-on.
    switch(w, w.one, "crm", True)
    assert w.api.get(f"{base}/{w.i1.pk}").status_code == 200


def test_direct_link_is_closed_too(w):
    row = Commission.objects.create(entity=w.a, association=w.one, name="Fêtes", starts_on=timezone.localdate())
    switch(w, w.one, "commissions", False)
    assert w.api.get(f"{API}/associations_commissions/commissions/{row.pk}").status_code == 404


def test_political_addons_are_reserved_for_parties_and_follow_their_dependency(w):
    assert not addons.addon_on("associations_party", w.one)
    assert addons.addon_on("associations_party_forum", w.party)
    assert switch(w, w.one, "party", True).status_code in (400, 422)
    assert switch(w, w.party, "party", False).status_code in (400, 422)       # the forum needs it
    assert switch(w, w.party, "party_forum", False).status_code == 200
    assert switch(w, w.party, "party", False).status_code == 200
    assert switch(w, w.party, "party_forum", True).status_code == 200         # brings its dependency back
    w.party.refresh_from_db()
    assert addons.addon_on("associations_party", w.party)


def test_entity_switch_wins(w):
    w.a.enabled_modules = ["associations", "contacts", "associations_commissions"]
    w.a.save(update_fields=["enabled_modules"])
    from omni.core.activation import forget
    forget()
    try:
        assert not addons.addon_on("associations_crm", w.two)
        with pytest.raises(ValidationError):
            addons.set_addon(w.two, "associations_crm", True, actor=w.manager)
    finally:
        forget()


def test_rights(w):
    assert switch(w, w.one, "crm", False, api=w.api_nobody).status_code in (403, 404)
    assert switch(w, w.one, "crm", False, api=w.api_b).status_code == 404
    assert switch(w, w.one, "unknown", True).status_code in (400, 422)
    w.one.refresh_from_db()
    assert w.one.enabled_addons is None


def test_portal_follows_the_switch(w):
    user = get_user_model().objects.create_user(username="adherent", password="x")
    PortalAccount.objects.create(entity=w.a, member=w.m1, user=user, email="a@example.test", status="active")
    api = client(user)
    topic = {"member_id": w.m1.pk, "title": "Sujet", "body": ""}
    assert api.post(f"{API}/associations_portal/forum-topics", topic, format="json").status_code == 201
    switch(w, w.one, "forum", False)
    assert api.post(f"{API}/associations_portal/forum-topics", topic, format="json").status_code == 404
    account = api.get(f"{API}/associations_portal/me").json()["accounts"][0]
    assert account["forum_enabled"] is False and account["forum_topics"] == []
    switch(w, w.one, "portal", False)
    assert api.get(f"{API}/associations_portal/me").json()["accounts"] == []
