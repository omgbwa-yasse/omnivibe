from omni.apps import OmniModuleConfig


class HistoricalArchivesTransferConfig(OmniModuleConfig):
    default = True
    name = "addons.historical_archives_transfer"
    label = "omni_historical_archives_transfer"
    verbose_name = "Transfers from current archives"

    def ready(self):
        super().ready()
        from modules.historical_archives.services import register_fetcher
        from omni.events import bus

        from . import services

        register_fetcher("records", services.fetch)
        bus.subscribe("document.kept", services.on_document_kept)                          # module 14
        bus.subscribe("historical_archives.transfer.integrated", services.on_slip_closed)   # module 136
        bus.subscribe("historical_archives.transfer.refused", services.on_slip_closed)
