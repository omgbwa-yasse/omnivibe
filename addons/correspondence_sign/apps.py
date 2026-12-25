from omni.apps import OmniModuleConfig


class CorrespondenceSignConfig(OmniModuleConfig):
    default = True
    name = "addons.correspondence_sign"
    label = "omni_correspondence_sign"
    verbose_name = "Electronic signature of replies"

    def ready(self):
        super().ready()
        from addons.documents_sign.services import register_source

        from . import services as s

        register_source("correspondence.", s.on_done)
