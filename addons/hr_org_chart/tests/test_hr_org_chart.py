"""Add-on hr_org_chart: RG01–RG05 and access."""

import pytest

from addons.hr_org_chart import services as s
from modules.tasks.tests.conftest import office  # noqa: F401 — two units, holders
from omni.core.models import Position, Unit
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


def test_tree_heads_vacant_and_search(office):  # noqa: F811
    office.tech.parent = office.sg
    office.tech.save()
    Position.objects.create(unit=office.tech, title="Électricien")  # vacant
    data = s.chart(office.hall.pk, q=office.agent.get_full_name() or office.agent.get_username())
    root = data["roots"][0]
    assert root["name"] == "Secrétariat général" and root["children"][0]["name"] == "Service technique"
    tech = root["children"][0]
    assert tech["positions"][0]["title"] == "Chef du service technique" and tech["positions"][0]["head"]
    assert data["vacant"] == 1 and data["headcount"] == 3 and tech["match"]
    assert (
        not Unit.objects.filter(entity=office.other, name="Secrétariat")
        .get()
        .positions.filter(title="Électricien")
        .exists()
    )


def test_access(office):  # noqa: F811
    assert client(office.agent).get(f"/api/v1/hr_org_chart/chart?entity={office.hall.pk}").status_code == 200
    assert client(office.outsider).get(f"/api/v1/hr_org_chart/chart?entity={office.hall.pk}").status_code == 403
