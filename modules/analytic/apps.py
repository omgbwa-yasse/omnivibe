from omni.apps import OmniModuleConfig


class AnalyticConfig(OmniModuleConfig):
    default = True
    name = "modules.analytic"
    label = "omni_analytic"
    verbose_name = "Analytic accounting"

    def ready(self):
        super().ready()
        from django.db.models.signals import post_save

        from omni.core.models import Entity
        from omni.events import bus

        from . import (
            handlers,
            settings,  # noqa: F401 — configuration checks
        )

        bus.subscribe("journal_entry.posted", handlers.on_entry_posted)        # module 25
        bus.subscribe("journal_entry.reversed", handlers.on_entry_reversed)
        post_save.connect(_install_defaults, sender=Entity, dispatch_uid="analytic_default_axes")


def _install_defaults(sender, instance, created, **kwargs):
    if created:
        from .defaults import install

        install(instance.pk)
