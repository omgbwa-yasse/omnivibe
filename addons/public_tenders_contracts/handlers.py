from django.db.models.signals import post_save
from django.dispatch import receiver

from modules.public_tenders.models import Amendment, Contract
from modules.public_tenders.urls import R as RESOURCES
from omni.core.activation import is_enabled

from . import services as s

for r in RESOURCES:
    if r.model is Contract:
        r.actions["register_contract"] = s.register_contract


@receiver(post_save, sender=Amendment, dispatch_uid="public_tenders_contracts_amendment")
def amended(instance, raw=False, **kw):
    if not raw and is_enabled(s.ADDON, instance.entity_id):
        s.copy_amendment(instance)
