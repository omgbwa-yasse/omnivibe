from omni.apps import OmniModuleConfig


class CalendarRecurrenceConfig(OmniModuleConfig):
    default = True
    name = "addons.calendar_recurrence"
    label = "omni_calendar_recurrence"
    verbose_name = "Recurring events"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from . import services  # noqa: F401 — signals
