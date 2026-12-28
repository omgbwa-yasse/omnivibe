from omni.apps import OmniModuleConfig


class HrDisciplinaryConfig(OmniModuleConfig):
    default = True
    name = "addons.hr_disciplinary"
    label = "omni_hr_disciplinary"
    verbose_name = "Disciplinary procedures"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
