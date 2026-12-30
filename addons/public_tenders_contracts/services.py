"""Public contracts in the register of contracts. RG01: one entry per contract; RG02: each signed amendment, once."""
from __future__ import annotations

import datetime as dt

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.contracts import services as register
from modules.contracts.models import Contract as Entry
from modules.contracts.models import ContractType
from modules.public_tenders.models import Amendment, Contract
from omni.core.activation import is_enabled
from omni.core.permissions import PermissionDenied, has_perm
from omni.vertical import require

from .models import ContractLink

ADDON = "public_tenders_contracts"


@transaction.atomic
def register_contract(c: Contract, actor, data=None) -> dict:
    c = Contract.objects.select_for_update().get(pk=c.pk)
    require(is_enabled(ADDON, c.entity_id), "RG01", _("This application is not enabled."))
    if not has_perm(actor, "contracts.manage", entity_id=c.entity_id):
        raise PermissionDenied("contracts.manage")
    link = ContractLink.objects.filter(source=c).first()
    if link is None:
        require(c.buyer.contact is not None, "RG01", _("Give the buyer a contact first: it is the other party."))
        kind, _new = ContractType.objects.get_or_create(entity_id=c.entity_id, code="marche-public",
                                                        defaults={"name": "Marché public"})
        start = c.start_on or c.notified_on or c.signed_on or timezone.localdate()
        entry = Entry.objects.create(
            entity_id=c.entity_id, type=kind, party=c.buyer.contact, title=c.title[:200], start_date=start,
            end_date=c.end_on or start + dt.timedelta(days=c.duration_days or 365), amount=c.amount)
        if c.signed_on:
            register.sign(entry, actor=actor, signed_on=c.signed_on)
        link = ContractLink.objects.create(entity_id=c.entity_id, source=c, contract=entry, created_by=actor)
        for a in c.amendments.filter(signed_on__isnull=False):
            copy_amendment(a)
    return {"open": f"/apps/contracts/contracts/{link.contract_id}"}


@transaction.atomic
def copy_amendment(a: Amendment) -> None:
    """RG02: only on a contract signed in the register; the amounts are those computed by the public contract."""
    link = ContractLink.objects.select_for_update().filter(source_id=a.contract_id).first()
    if link is None or not a.signed_on or a.pk in link.amendments or link.contract.state != "active":
        return
    c = Contract.objects.get(pk=a.contract_id)
    register.amend(link.contract, description=a.title, new_amount=c.current_amount, new_end_date=c.end_on,
                   actor=a.updated_by or a.created_by)
    link.amendments = [*link.amendments, a.pk]
    link.save(update_fields=["amendments"])
