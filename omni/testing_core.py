"""Shared fixture of the core module tests: a town hall, an HR head with every core right, an agent,
another entity, and an installation administrator."""
from __future__ import annotations

from types import SimpleNamespace

from rest_framework.test import APIClient

from omni.testing import EntityFactory, PositionFactory, UnitFactory, UserFactory, holder

CORE_PERMS = ["organizations.view_structure", "organizations.manage_structure", "organizations.manage_assignments",
              "users.view_users", "users.manage_accounts", "users.manage_grants",
              "audit.view_log", "audit.view_logins", "audit.admin"]


def build_hall() -> SimpleNamespace:
    hall = EntityFactory(name="Mairie de Douala 1er")
    other = EntityFactory(name="Mairie de Yaoundé 2e")
    sg = UnitFactory(entity=hall, name="Secrétariat général")
    hr = UnitFactory(entity=hall, name="Ressources humaines", parent=sg)
    other_unit = UnitFactory(entity=other, name="Secrétariat")
    hr_head_pos = PositionFactory(unit=hr, title="Chef RH")
    hr_head = holder(hr_head_pos, *CORE_PERMS)
    agent_pos = PositionFactory(unit=sg, title="Agent")
    agent = holder(agent_pos)
    outsider = holder(PositionFactory(unit=other_unit, title="Chef RH Yaoundé"), *CORE_PERMS)
    root = UserFactory(username="root", is_superuser=True, is_staff=True)
    return SimpleNamespace(hall=hall, other=other, sg=sg, hr=hr, other_unit=other_unit, hr_head_pos=hr_head_pos,
                           hr_head=hr_head, agent_pos=agent_pos, agent=agent, outsider=outsider, root=root)


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client
