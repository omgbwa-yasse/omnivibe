"""helpdesk_discovery: match, update through the module, create, unlicensed software."""
import pytest

from addons.helpdesk_discovery import services as s
from addons.helpdesk_discovery.models import Agent, Discovery
from modules.helpdesk.models import Asset, Software
from modules.helpdesk.services import inventory
from modules.helpdesk.tests.conftest import office  # noqa: F401
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


def test_report(office):  # noqa: F811
    known = inventory.create_asset(actor=office.keeper, entity_id=office.ent.id, name="PC compta",
                                   type_id=office.laptop.id, serial_number="SN1", os="Windows 10")
    Software.objects.create(entity=office.ent, name="Sage 100")
    agent = Agent.objects.create(entity=office.ent, name="Réseau siège", owner=office.keeper, asset_type=office.laptop)
    token = s.rotate(agent)["token"]
    r = APIClient().post("/api/v1/helpdesk_discovery/report", {"machines": [
        {"hostname": "PC-COMPTA", "serial_number": "sn1", "os": "Windows 11", "software": [{"name": "Sage 100"}]},
        {"hostname": "PC-NEUF", "serial_number": "SN9"}]}, format="json", HTTP_X_AGENT_TOKEN=token)
    assert r.status_code == 201 and r.json()["results"] == ["updated", "created"]
    known.refresh_from_db()
    assert known.os == "Windows 11" and Asset.objects.filter(entity=office.ent, serial_number="SN9").exists()
    d = Discovery.objects.get(serial_number="sn1")
    assert d.changes["os"] == ["Windows 10", "Windows 11"] and d.unlicensed == ["Sage 100"]
