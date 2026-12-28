import pytest
from django.utils import timezone

from addons.associations_projects.models import AssociationProject
from modules.associations.models import Association, AssociationType
from modules.projects.models import Project
from omni.core.models import Unit
from omni.vertical_testing import world


@pytest.fixture
def w(db):
    w = world("associations")
    w.today = timezone.localdate()
    w.association = Association.objects.create(
        entity=w.a,
        code="ASS-PROJ",
        name="Association projets",
        type=AssociationType.objects.get(entity=w.a, code="quartier"),
        legal_form="de_facto",
    )
    w.project = Project.objects.create(
        entity=w.a,
        code="PROJ-DEMO",
        name="Projet communautaire",
        start_date=w.today,
        end_date=w.today,
        budget_amount=100000,
        currency="XAF",
        manager=w.manager,
    )
    return w


@pytest.mark.django_db
def test_project_link_is_unique_and_isolated(w):
    link = AssociationProject.objects.create(
        entity=w.a,
        association=w.association,
        project=w.project,
        role="Porteur",
    )
    assert link.pk
    with pytest.raises(Exception):
        AssociationProject.objects.create(
            entity=w.a,
            association=w.association,
            project=w.project,
        )
