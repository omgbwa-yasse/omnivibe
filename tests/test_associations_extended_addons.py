import datetime as dt

import pytest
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
from addons.associations_portal.models import PortalAccount
from addons.associations_rules.models import LocalRuleSet
from addons.associations_volunteers.models import Volunteer
from modules.associations.models import Association, AssociationType, Election, Member, MemberCategory, Organ
from omni.testing import contact
from omni.vertical_testing import world


@pytest.fixture
def w(db):
    w = world("associations")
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
