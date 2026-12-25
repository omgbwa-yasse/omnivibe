"""Assets and licences: F10–F13, RG10–RG13."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from modules.helpdesk.models import Asset, License
from modules.helpdesk.services import inventory as inv
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied


def laptop(office, name="Portable Dell"):
    return inv.create_asset(actor=office.keeper, entity_id=office.ent.id, name=name, type_id=office.laptop.id,
                            serial_number="SN-1")


def test_f10_tag_from_type_prefix(office):
    assert laptop(office).tag == "PC-00001"
    assert laptop(office).tag == "PC-00002"


def test_f10_needs_right(office):
    with pytest.raises(PermissionDenied):
        inv.create_asset(actor=office.agent, entity_id=office.ent.id, name="X", type_id=office.laptop.id)


def test_f11_rg13_reassign_closes_previous(office):
    a = inv.assign_asset(actor=office.keeper, asset=laptop(office), user_id=office.alice.pk)
    a = inv.assign_asset(actor=office.keeper, asset=a, user_id=office.bob.pk)
    assert (a.status, a.holder) == (Asset.Status.ASSIGNED, office.bob)
    assert a.assignments.filter(returned_on__isnull=True).count() == 1


def test_f11_repair_keeps_holder_and_returns_to_him(office):
    a = inv.assign_asset(actor=office.keeper, asset=laptop(office), user_id=office.alice.pk)
    a = inv.set_asset_status(actor=office.keeper, asset=a, status="in_repair", reason="Écran cassé")
    with pytest.raises(InvalidTransition):
        inv.assign_asset(actor=office.keeper, asset=a, user_id=office.bob.pk)
    a = inv.set_asset_status(actor=office.keeper, asset=a, status="in_stock")
    assert (a.status, a.holder) == (Asset.Status.ASSIGNED, office.alice)


def test_f11_return(office):
    a = inv.return_asset(actor=office.keeper, asset=inv.assign_asset(actor=office.keeper, asset=laptop(office),
                                                                       user_id=office.alice.pk))
    assert (a.status, a.holder) == (Asset.Status.IN_STOCK, None)
    assert a.assignments.get().returned_on == timezone.localdate()


def test_f11_rg10_retire_refused_with_licence(office):
    a = laptop(office)
    sw = inv.create_software(actor=office.keeper, entity_id=office.ent.id, name="AutoCAD", publisher="Autodesk")
    lic = inv.create_license(actor=office.keeper, software=sw, kind="per_device", seats=1)
    seat = inv.assign_seat(actor=office.keeper, license=lic, asset=a)
    with pytest.raises(ValidationError):
        inv.retire_asset(actor=office.keeper, asset=a, reason="Obsolète")
    inv.release_seat(actor=office.keeper, seat=seat)
    a = inv.retire_asset(actor=office.keeper, asset=a, reason="Obsolète")
    assert a.status == Asset.Status.RETIRED and a.retired_on
    with pytest.raises(InvalidTransition):
        inv.update_asset(actor=office.keeper, asset=a, changes={"name": "x"})


def test_f12_rg11_rg12_seats(office):
    sw = inv.create_software(actor=office.keeper, entity_id=office.ent.id, name="Office", publisher="Microsoft")
    lic = inv.create_license(actor=office.keeper, software=sw, kind="per_user", seats=1, license_key="XXXX")
    with pytest.raises(ValidationError):
        inv.assign_seat(actor=office.keeper, license=lic, asset=laptop(office))          # RG11
    inv.assign_seat(actor=office.keeper, license=lic, user_id=office.alice.pk)
    with pytest.raises(ValidationError):
        inv.assign_seat(actor=office.keeper, license=lic, user_id=office.bob.pk)        # RG12


def test_f12_site_licence_unlimited(office):
    sw = inv.create_software(actor=office.keeper, entity_id=office.ent.id, name="Antivirus")
    lic = inv.create_license(actor=office.keeper, software=sw, kind="site", seats=1)
    inv.assign_seat(actor=office.keeper, license=lic, user_id=office.alice.pk)
    inv.assign_seat(actor=office.keeper, license=lic, user_id=office.bob.pk)


def test_f12_end_before_start_refused(office):
    sw = inv.create_software(actor=office.keeper, entity_id=office.ent.id, name="X")
    with pytest.raises(ValidationError):
        inv.create_license(actor=office.keeper, software=sw, starts_on=dt.date(2026, 5, 1),
                           expires_on=dt.date(2026, 1, 1))


def test_f13_expiry_alert_on_window_day(office):
    sw = inv.create_software(actor=office.keeper, entity_id=office.ent.id, name="Adobe")
    today = timezone.localdate()
    inv.create_license(actor=office.keeper, software=sw, expires_on=today + dt.timedelta(days=30))
    inv.create_license(actor=office.keeper, software=sw, expires_on=today + dt.timedelta(days=20))
    assert len(inv.expiring_licenses(today=today)) == 1
    assert License.objects.count() == 2
