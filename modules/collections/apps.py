from omni.apps import OmniModuleConfig


class CollectionsConfig(OmniModuleConfig):
    default = True
    name = "modules.collections"
    label = "omni_collections"
    verbose_name = "Debt collection"

    def ready(self):
        super().ready()
        from django.db.models.signals import post_save

        from omni.core.models import Entity

        from . import settings  # noqa: F401 — configuration checks

        post_save.connect(_install_defaults, sender=Entity, dispatch_uid="collections_default_scenario")


def _install_defaults(sender, instance, created, **kwargs):
    if created:
        from .defaults import install

        install(instance.pk)
