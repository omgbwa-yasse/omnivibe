from omni.apps import OmniModuleConfig


class CalendarConfig(OmniModuleConfig):
    default = True
    name = "modules.calendar"
    label = "omni_calendar"
    verbose_name = "Calendar"

    def ready(self):
        super().ready()
        from .ai_tools import register_tools
        register_tools()  # AI tools (module 8)
        from omni.search import register

        from .search import provider
        register("calendar", provider)  # global search (module 122)
        from django.db.models.signals import post_save

        from omni.core.models import Entity

        from . import settings  # noqa: F401 — configuration checks C01–C04
        post_save.connect(_install_categories, sender=Entity, dispatch_uid="calendar_default_categories")


def _install_categories(sender, instance, created, **kwargs):
    """3.2 — every new entity receives the delivered event categories."""
    if created:
        from .services.calendar import install_default_categories
        install_default_categories(instance.pk)
