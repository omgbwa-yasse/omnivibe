from omni.apps import OmniModuleConfig


class TreasuryConfig(OmniModuleConfig):
    default = True
    name = "modules.treasury"
    label = "omni_treasury"
    verbose_name = "Treasury"

    def ready(self):
        super().ready()
        from django.db.models.signals import post_save

        from omni.core.models import Entity

        from . import settings  # noqa: F401 — configuration checks
        post_save.connect(_install_defaults, sender=Entity, dispatch_uid="treasury_default_categories")


def _install_defaults(sender, instance, created, **kwargs):
    if created:
        from .defaults import install_defaults
        install_defaults(instance.pk)
