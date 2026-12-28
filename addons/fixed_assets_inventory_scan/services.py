"""Asset inventory by scan — a reading layer on the inventory of module fixed_assets (no counting of its own).

RG01 — a code is matched to an asset by inventory number, then serial number (case ignored).
RG02 — a matched asset of the inventory is counted through the module's own service (record_count: found, or
       damaged), with the location read; its rights and rules apply (open inventory, permission inventory).
RG03 — a code without asset is kept as "unknown"; an asset outside the inventory (other location, not in service)
       as "not expected": both are listed for the asset manager, nothing is created.
RG04 — closing, missing assets and location changes stay those of the module (close_inventory).
"""
from __future__ import annotations

from django.db.models import Q

from omni.sector import RuleError

from .models import Scan


def match(entity_id: int, code: str):
    from modules.fixed_assets.models import Asset
    code = code.strip()
    return Asset.objects.filter(entity_id=entity_id).filter(
        Q(number__iexact=code) | Q(serial_number__iexact=code)).first() if code else None


def read(*, actor, inventory, code: str, location: str = "", condition: str = "good") -> Scan:
    from modules.fixed_assets.models import Count, Inventory
    from modules.fixed_assets.services import record_count
    if inventory.state != Inventory.State.OPEN:
        raise RuleError("RG02", "This inventory is closed.")
    if not code.strip():
        raise RuleError("RG01", "No code read.", "code")
    asset = match(inventory.entity_id, code)
    scan = Scan(entity_id=inventory.entity_id, inventory=inventory, code=code.strip(), location=location.strip(),
                condition=condition if condition in Scan.Condition.values else "good", asset=asset,
                scanned_by=actor if getattr(actor, "pk", None) else None)
    count = Count.objects.filter(inventory=inventory, asset=asset).first() if asset else None
    if asset is None:
        scan.result = "unknown"
    elif count is None:
        scan.result = "not_expected"
    else:
        record_count(actor=actor, count=count, status="damaged" if scan.condition == "damaged" else "found",
                     location_seen=scan.location or asset.location)
        scan.result = "counted"
    scan.save()
    return scan


def anomalies(inventory) -> dict:
    qs = Scan.objects.filter(inventory=inventory).exclude(result="counted")
    return {"unknown": sorted({s.code for s in qs if s.result == "unknown"}),
            "not_expected": [{"code": s.code, "asset": s.asset.name, "location": s.location}
                             for s in qs.select_related("asset") if s.result == "not_expected"]}
