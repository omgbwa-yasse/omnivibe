from omni.apps import OmniModuleConfig


class ContractsSignConfig(OmniModuleConfig):
    default = True
    name = "addons.contracts_sign"
    label = "omni_contracts_sign"
    verbose_name = "Electronic signature of contracts"

    def ready(self):
        super().ready()
        from addons.documents_sign.services import register_source
        from omni import record_links

        from . import services as s

        register_source("contracts.", s.on_done)
        record_links.register("contracts", "contracts", s.record_link)
