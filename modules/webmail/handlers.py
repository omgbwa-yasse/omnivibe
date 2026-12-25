"""A new e-mail account receives its standard folders."""

from django.db.models.signals import post_save

from . import services as s
from .models import EmailAccount


def _created(sender, instance, created, **kw):
    if created and not kw.get("raw"):
        s.on_account_created(instance)


post_save.connect(_created, sender=EmailAccount, weak=False, dispatch_uid="webmail.account_created")
