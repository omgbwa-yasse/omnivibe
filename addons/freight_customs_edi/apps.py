from omni.apps import OmniModuleConfig


class FreightCustomsEdiConfig(OmniModuleConfig):
    default = True
    name = "addons.freight_customs_edi"
    label = "omni_freight_customs_edi"
    verbose_name = "Customs EDI (Sydonia / GUCE)"

    def ready(self):
        super().ready()
        from .services import register
        register()
