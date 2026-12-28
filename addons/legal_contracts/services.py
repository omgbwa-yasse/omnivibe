"""Contracts in matters.

RG01 — a matter and a contract of the same entity; a confidential matter is linked only by someone who sees it
       (rights of module legal, checked by the API of the matter).
RG02 — a contract with an open matter "in dispute" is flagged: `disputed(contract)` is True and the event
       legal_contracts.disputed is raised at the link.
"""
from __future__ import annotations

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from omni.sector import RuleError, emit

from .models import Link



@receiver(pre_save, sender=Link)
def _check(sender, instance: Link, **_):
    if instance.matter.entity_id != instance.contract.entity_id:
        raise RuleError("RG01", "The matter and the contract belong to the same entity.", "contract")


@receiver(post_save, sender=Link)
def _flag(sender, instance: Link, created, **_):
    if created and instance.role == Link.Role.DISPUTED:
        emit("legal_contracts.disputed", instance, contract=str(instance.contract_id), matter=instance.matter.number)


def disputed(contract) -> bool:
    return Link.objects.filter(contract=contract, role=Link.Role.DISPUTED).exclude(
        matter__status__in=("closed", "cancelled")).exists()
