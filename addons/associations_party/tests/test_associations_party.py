import pytest
from django.utils import timezone

from addons.associations_party.models import PartyMandate, PartyRepresentation, RepresentationLevel
from addons.associations_party.services import validate_representation
from modules.associations.models import Association, AssociationType, Member, MemberCategory
from omni.testing import contact
from omni.vertical_testing import world


@pytest.fixture
def w(db):
    w = world("associations")
    w.today = timezone.localdate()
    w.party = Association.objects.create(
        entity=w.a,
        code="PARTI-DEMO",
        name="Parti pour l'action",
        type=AssociationType.objects.get(entity=w.a, code="parti"),
        legal_form="party",
    )
    w.national = RepresentationLevel.objects.create(entity=w.a, code="national", name="National")
    w.base = RepresentationLevel.objects.create(entity=w.a, code="base", name="Comité de base")
    w.national_rep = PartyRepresentation.objects.create(
        entity=w.a, association=w.party, level=w.national, code="NAT", name="Comité national",
    )
    w.member = Member.objects.create(
        entity=w.a,
        association=w.party,
        contact=contact(w.a, "Militant test"),
        category=MemberCategory.objects.get(entity=w.a, code="militant"),
        applied_on=w.today,
    )
    return w


@pytest.mark.django_db
def test_hierarchy_and_mandate(w):
    base = PartyRepresentation.objects.create(
        entity=w.a,
        association=w.party,
        parent=w.national_rep,
        level=w.base,
        code="BASE-1",
        name="Cellule centrale",
    )
    validate_representation(base)
    mandate = PartyMandate.objects.create(
        entity=w.a,
        representation=base,
        member=w.member,
        role="Coordinateur",
        start=w.today,
    )
    assert mandate.member.association == w.party
