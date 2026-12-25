"""Signals of module 142: duplicate pairs and amounts follow the saved rows (RG05, RG16)."""

from django.db.models.signals import post_save
from django.dispatch import receiver

from . import services as s
from .models import Activity, Lead, OpportunityLine


@receiver(post_save, sender=Lead, dispatch_uid="crm.lead.saved")
def _lead_saved(sender, instance, created, raw=False, **kw):
    if not raw and not getattr(instance, "_crm_direct", False):
        s.after_lead_saved(instance, created)


@receiver(post_save, sender=OpportunityLine, dispatch_uid="crm.line.saved")
def _line_saved(sender, instance, created, raw=False, **kw):
    if not raw:
        s.refresh_amount(instance.opportunity_id)


@receiver(post_save, sender=Activity, dispatch_uid="crm.activity.saved")
def _activity_saved(sender, instance, created, raw=False, **kw):
    if not raw and instance.opportunity_id:
        s.refresh_next_activity(instance.opportunity_id)
