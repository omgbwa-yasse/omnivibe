"""Reuse the Douala company of module 33 and add the OHS positions, a site and defaults."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from modules.attendance.tests.conftest import api_as, company, events  # noqa: F401 — fixtures reused
from modules.ohs import defaults
from modules.ohs import permissions as P
from modules.ohs.models import Site, Zone
from modules.tasks import permissions as T
from modules.training import defaults as trn_defaults
from omni.core.models import Assignment, Grant
from omni.testing import PositionFactory, holder


@pytest.fixture
def ohs(company):  # noqa: F811
    hq = company.hq
    defaults.install(hq.pk)
    trn_defaults.install(hq.pk)
    hse = holder(PositionFactory(unit=company.finance, title="Responsable HSE"), *P.DEFAULT_POSITIONS["hse_manager"],
                 *T.ALL)
    chief = holder(PositionFactory(unit=company.tech, title="Chef de site"), *P.DEFAULT_POSITIONS["site_manager"])
    admin = holder(PositionFactory(unit=company.finance, title="Administrateur SST"),
                   *P.DEFAULT_POSITIONS["ohs_admin"])
    for user in (company.alice_user, company.bob_user):
        pos = Assignment.objects.filter(user=user).first().position
        Grant.objects.create(position=pos, permission=P.DECLARE, scope=Grant.Scope.UNIT)
    site = Site.objects.create(entity=hq, code="USINE", name="Usine de Bonabéri", manager=chief)
    zone = Zone.objects.create(entity=hq, site=site, code="ATL", name="Atelier")
    return SimpleNamespace(**vars(company), hse=hse, chief=chief, ohs_admin=admin, site=site, zone=zone)
