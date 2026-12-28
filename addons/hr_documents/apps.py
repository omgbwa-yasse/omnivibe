from omni.apps import OmniModuleConfig


class HrDocumentsConfig(OmniModuleConfig):
    default = True
    name = "addons.hr_documents"
    label = "omni_hr_documents"
    verbose_name = "HR certificates"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
