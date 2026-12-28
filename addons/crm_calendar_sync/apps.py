from omni.apps import OmniModuleConfig


class CrmCalendarSyncConfig(OmniModuleConfig):
    default = True
    name = "addons.crm_calendar_sync"
    label = "omni_crm_calendar_sync"
    verbose_name = "CRM calendar sync"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from omni.events import bus

        from . import services

        bus.subscribe("calendar.event_updated", services.on_event_changed)
        bus.subscribe("calendar.event_cancelled", services.on_event_changed)
