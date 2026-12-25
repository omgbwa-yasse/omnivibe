from omni.apps import OmniModuleConfig


class CalendarSyncConfig(OmniModuleConfig):
    default = True
    name = "addons.calendar_sync"
    label = "omni_calendar_sync"
    verbose_name = "Calendar sync (Google, Outlook)"

    def ready(self):
        super().ready()
        from .services import register
        register()
