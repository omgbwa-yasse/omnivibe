"""Add-on public_tenders_projects: one project per contract (RG01)."""
import pytest

from addons.public_tenders_projects import services as pp
from modules.projects.models import Project
from modules.public_tenders.models import Buyer, RuleSet
from modules.public_tenders.tests.test_public_tenders import contract
from omni.core.permissions import PermissionDenied
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def test_rg01_one_project_per_contract():
    x = world("public_tenders", "public_tenders_projects", extra=("projects.add_project", "projects.view_project"))
    x.buyer = Buyer.objects.create(entity=x.a, name="Commune")
    x.rules = RuleSet.objects.get(entity=x.a, code="CM")
    c = contract(x)
    with pytest.raises(PermissionDenied):
        pp.create_project(c, x.nobody)
    r = pp.create_project(c, x.manager)
    p = Project.objects.get(name="Réseau")
    assert r == {"open": f"/projects/{p.pk}"} and pp.create_project(c, x.manager) == r
    assert (p.end_date - p.start_date).days == 60 and p.budget_amount == c.amount
