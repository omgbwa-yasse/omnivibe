import datetime as dt

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from addons.associations_analytics.models import AssociationMetric
from addons.associations_commissions.models import Commission
from addons.associations_crm.models import MemberInteraction
from addons.associations_documents.models import AssociationDocument
from addons.associations_elections.models import OnlineBallot
from addons.associations_forum.models import ForumTopic
from addons.associations_funding.models import FundingCampaign
from addons.associations_mobile.models import MobileRegistration
from addons.associations_partners.models import Partner
from addons.associations_party.models import PartyMandate, PartyRepresentation
from addons.associations_party_forum.models import PartyForumTopic
from addons.associations_portal.models import PortalAccount
from addons.associations_portal.services import validate_account
from addons.associations_projects.models import AssociationProject
from addons.associations_rules.models import LocalRuleSet
from addons.associations_tasks.models import AssociationTask
from addons.associations_volunteers.models import Volunteer
from addons.member_cards.models import Card
from modules.associations.models import (
    AidKind,
    Association,
    AssociationType,
    Election,
    Member,
    MemberCategory,
    Organ,
    Section,
)
from omni.core.activation import is_enabled
from omni.testing import contact
from omni.vertical_testing import client, world


@pytest.fixture
def w(db):
    w = world(
        "associations",
        "associations_portal",
        extra=("associations_portal.add_portalaccount", "associations_portal.change_portalaccount"),
    )
    w.today = dt.date.today()
    w.association = Association.objects.create(
        entity=w.a,
        code="ASS-EXT",
        name="Association étendue",
        type=AssociationType.objects.get(entity=w.a, code="quartier"),
        legal_form="de_facto",
    )
    w.member = Member.objects.create(
        entity=w.a,
        association=w.association,
        contact=contact(w.a, "Adhérent étendu"),
        category=MemberCategory.objects.get(entity=w.a, code="actif"),
        applied_on=w.today,
    )
    w.organ = Organ.objects.create(
        entity=w.a,
        association=w.association,
        kind="board",
        name="Bureau test",
    )
    return w


@pytest.mark.django_db
def test_extended_addon_records_can_be_created(w):
    PortalAccount.objects.create(entity=w.a, member=w.member, email="demo@example.cm")
    election = Election.objects.create(
        entity=w.a,
        association=w.association,
        organ=w.organ,
        title="Élection test",
        date=w.today,
    )
    OnlineBallot.objects.create(
        entity=w.a,
        election=election,
        starts_at=timezone.now(),
        ends_at=timezone.now() + dt.timedelta(days=1),
    )
    ForumTopic.objects.create(
        entity=w.a,
        association=w.association,
        title="Sujet test",
        body="Message de démonstration",
    )
    Commission.objects.create(
        entity=w.a,
        association=w.association,
        name="Commission test",
        starts_on=w.today,
    )
    AssociationDocument.objects.create(
        entity=w.a,
        association=w.association,
        title="Statuts test",
        kind="statute",
    )
    campaign = FundingCampaign.objects.create(
        entity=w.a,
        association=w.association,
        title="Campagne test",
        goal=100000,
        starts_on=w.today,
    )
    MemberInteraction.objects.create(
        entity=w.a,
        member=w.member,
        kind="call",
        subject="Relance",
    )
    Volunteer.objects.create(entity=w.a, member=w.member)
    Partner.objects.create(
        entity=w.a,
        association=w.association,
        contact=contact(w.a, "Partenaire test"),
    )
    LocalRuleSet.objects.create(
        entity=w.a,
        country="CM",
        legal_reference="Loi 90/053",
    )
    AssociationMetric.objects.create(
        entity=w.a,
        association=w.association,
        period=w.today.strftime("%Y-%m"),
    )
    MobileRegistration.objects.create(
        entity=w.a,
        member=w.member,
        platform="android",
    )


@pytest.mark.django_db
def test_associations_demo_seed_covers_all_addons():
    w = world("associations", "projects", "tasks", "chat")
    today = timezone.localdate()
    association = Association.objects.create(
        entity=w.a,
        code="CDQ-BONAM",
        name="Cadre de quartier Bonamoussadi",
        type=AssociationType.objects.get(entity=w.a, code="quartier"),
        legal_form="de_facto",
    )
    section = Section.objects.create(
        entity=w.a, association=association, code="BLOC-A", name="Bloc A", level="local",
    )
    member = Member.objects.create(
        entity=w.a,
        association=association,
        section=section,
        contact=contact(w.a, "Nadia Mbarga"),
        category=MemberCategory.objects.get(entity=w.a, code="actif"),
        applied_on=today,
        admitted_on=today - dt.timedelta(days=180),
        status="active",
    )
    organ = Organ.objects.create(entity=w.a, association=association, kind="assembly", name="Assemblée générale")
    Election.objects.create(
        entity=w.a, association=association, organ=organ, title="Élection du bureau", date=today,
    )

    from omni.core.management.commands.seed_lot_demo import Command as SeedCommand

    seed = SeedCommand()
    w.manager.is_superuser = True
    seed.e, seed.u, seed.today = w.a, w.manager, today
    assert seed.associations_extensions() is True

    portal_account = PortalAccount.objects.get(entity=w.a, member=member)
    assert portal_account.user.username == "nadia.demo"
    assert portal_account.email == "nadia.mbarga@example.test"
    assert portal_account.status == PortalAccount.Status.ACTIVE
    assert portal_account.user.check_password("omni-demo")
    portal_response = client(portal_account.user).get("/api/v1/associations_portal/me")
    assert portal_response.status_code == 200
    portal_data = portal_response.json()["accounts"][0]
    assert portal_data["association"]["id"] == association.pk
    assert portal_data["activities"]
    assert portal_data["meetings"]
    assert portal_data["elections"]
    assert portal_data["dues"]
    assert portal_data["solidarity_requests"]
    assert portal_data["volunteer_missions"]
    assert portal_data["documents"]
    assert portal_data["cards"]
    assert "dues" in portal_data
    assert "solidarity_requests" in portal_data
    assert Card.objects.filter(
        entity=w.a, template__code="association", record_ref=str(member.pk), status=Card.Status.ISSUED,
    ).exists()
    assert OnlineBallot.objects.filter(entity=w.a).exists()
    assert ForumTopic.objects.filter(entity=w.a, association=association).exists()
    assert Commission.objects.filter(entity=w.a, association=association).exists()
    assert AssociationDocument.objects.filter(entity=w.a, association=association).exists()
    assert FundingCampaign.objects.filter(entity=w.a, association=association).exists()
    assert MemberInteraction.objects.filter(entity=w.a, member=member).exists()
    assert Volunteer.objects.filter(entity=w.a, member=member).exists()
    assert Partner.objects.filter(entity=w.a, association=association).exists()
    assert LocalRuleSet.objects.filter(entity=w.a).exists()
    assert AssociationMetric.objects.filter(entity=w.a, association=association).exists()
    assert MobileRegistration.objects.filter(entity=w.a, member=member).exists()
    assert PartyRepresentation.objects.filter(entity=w.a).count() >= 4
    assert PartyMandate.objects.filter(entity=w.a).exists()
    assert PartyForumTopic.objects.filter(entity=w.a).exists()
    assert AssociationProject.objects.filter(entity=w.a, association=association).exists()
    assert AssociationTask.objects.filter(entity=w.a, association=association).exists()
    assert seed.associations_extensions() is False

    w.a.enabled_modules = ["associations"]
    w.a.save(update_fields=["enabled_modules"])
    w.manager.is_superuser = True
    w.manager.save(update_fields=["is_superuser"])
    seed.handle(entity=w.a.pk, associations_only=True)
    assert all(
        is_enabled(module, w.a.pk)
        for module in (
            "member_cards",
            "associations_projects",
            "associations_tasks",
            "associations_party",
            "associations_party_forum",
            "associations_portal",
            "associations_elections",
            "associations_forum",
            "associations_commissions",
            "associations_documents",
            "associations_funding",
            "associations_crm",
            "associations_volunteers",
            "associations_partners",
            "associations_rules",
            "associations_analytics",
            "associations_mobile",
        )
    )


@pytest.mark.django_db
def test_association_context_filters_indirect_addon_records():
    w = world("associations", "associations_crm")
    w.manager.is_superuser = True
    w.manager.save(update_fields=["is_superuser"])
    w.api.force_authenticate(user=w.manager)
    association_type = AssociationType.objects.get(entity=w.a, code="quartier")
    selected = Association.objects.create(
        entity=w.a, code="CTX-ONE", name="Association sélectionnée", type=association_type,
    )
    other = Association.objects.create(
        entity=w.a, code="CTX-TWO", name="Autre association", type=association_type,
    )
    category = MemberCategory.objects.get(entity=w.a, code="actif")
    members = []
    for association, name in ((selected, "Membre sélectionné"), (other, "Autre membre")):
        members.append(Member.objects.create(
            entity=w.a,
            association=association,
            contact=contact(w.a, name),
            category=category,
            applied_on=timezone.localdate(),
            status="active",
        ))
    for member in members:
        MemberInteraction.objects.create(
            entity=w.a, member=member, kind="call", subject="Suivi de démonstration",
        )

    schema = w.api.get("/api/v1/associations_crm/_schema").json()
    assert schema["resources"][0]["association_filter"] == "member__association_id"
    response = w.api.get(
        f"/api/v1/associations_crm/interactions?entity={w.a.pk}&member__association_id={selected.pk}"
    )
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["data"][0]["member_id"] == members[0].pk

    association_schema = w.api.get("/api/v1/associations/_schema").json()
    association_list = next(
        resource for resource in association_schema["resources"] if resource["slug"] == "associations"
    )
    assert association_list["association_filter"] == "id"
    direct_response = w.api.get(
        f"/api/v1/associations/associations?entity={w.a.pk}&id={selected.pk}"
    )
    assert direct_response.status_code == 200
    assert direct_response.json()["total"] == 1


@pytest.mark.django_db
def test_member_portal_requires_explicit_link_and_returns_only_own_associations(w):
    user_model = get_user_model()
    linked_user = user_model.objects.create_user(
        username="member-portal",
        password="test-password",
        email="member@example.test",
    )
    w.member.contact.email = linked_user.email
    w.member.contact.save(update_fields=["email"])
    other_user = user_model.objects.create_user(
        username="other-member",
        password="test-password",
        email="other@example.test",
    )
    portal_account = PortalAccount.objects.create(
        entity=w.a,
        member=w.member,
        user=linked_user,
        email="old@example.test",
        status=PortalAccount.Status.INVITED,
    )
    validate_account(portal_account)
    portal_account.save()
    other_association = Association.objects.create(
        entity=w.a,
        code="ASS-PORTAL-OTHER",
        name="Autre association",
        type=w.association.type,
    )
    other_member = Member.objects.create(
        entity=w.a,
        association=other_association,
        contact=contact(w.a, "Autre adhérent"),
        category=w.member.category,
        applied_on=w.today,
    )
    PortalAccount.objects.create(
        entity=w.a,
        member=other_member,
        user=other_user,
        email=other_user.email,
        status=PortalAccount.Status.ACTIVE,
    )

    eligible_response = w.api.get(f"/api/v1/associations_portal/users?entity={w.a.pk}")
    forbidden_response = w.api_nobody.get(f"/api/v1/associations_portal/users?entity={w.a.pk}")
    response = client(linked_user).get("/api/v1/associations_portal/me")

    assert eligible_response.status_code == 200
    assert {user["id"] for user in eligible_response.json()["data"]} == {linked_user.pk, other_user.pk}
    assert forbidden_response.status_code == 403
    assert response.status_code == 200
    data = response.json()["accounts"]
    assert len(data) == 1
    assert data[0]["association"]["id"] == w.association.pk
    assert data[0]["membership"]["number"] == w.member.number
    assert portal_account.status == PortalAccount.Status.ACTIVE
    assert portal_account.email == linked_user.email


@pytest.mark.django_db
def test_member_portal_actions_are_scoped_to_the_linked_member(w):
    w.member.status = "active"
    w.member.admitted_on = w.today - dt.timedelta(days=180)
    w.member.save(update_fields=["status", "admitted_on"])
    linked_user = get_user_model().objects.create_user(
        username="portal-actions",
        password="test-password",
        email="portal-actions@example.test",
    )
    PortalAccount.objects.create(
        entity=w.a,
        member=w.member,
        user=linked_user,
        email=linked_user.email,
        status=PortalAccount.Status.ACTIVE,
    )
    api = client(linked_user)
    topic_response = api.post(
        "/api/v1/associations_portal/forum-topics",
        {"member_id": w.member.pk, "title": "Prochaine rencontre", "body": "Proposons une date."},
        format="json",
    )
    aid_response = api.post(
        "/api/v1/associations_portal/aids",
        {
            "member_id": w.member.pk,
            "kind_id": AidKind.objects.get(entity=w.a, code="maladie").pk,
            "event_date": (w.today - dt.timedelta(days=120)).isoformat(),
            "beneficiary": "Adhérent étendu",
            "description": "Demande déposée depuis le portail.",
        },
        format="json",
    )
    outsider = get_user_model().objects.create_user(username="portal-outsider", password="test-password")
    denied_response = client(outsider).post(
        "/api/v1/associations_portal/forum-topics",
        {"member_id": w.member.pk, "title": "Accès indu", "body": ""},
        format="json",
    )

    assert topic_response.status_code == 201
    assert aid_response.status_code == 201
    assert denied_response.status_code == 404
    assert ForumTopic.objects.filter(pk=topic_response.json()["id"], association=w.association).exists()
    assert w.member.aids.filter(pk=aid_response.json()["id"]).exists()
    assert not ForumTopic.objects.filter(title="Accès indu").exists()
