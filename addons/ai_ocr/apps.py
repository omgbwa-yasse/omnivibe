from omni.apps import OmniModuleConfig


class AiOcrConfig(OmniModuleConfig):
    default = True
    name = "addons.ai_ocr"
    label = "omni_ai_ocr"
    verbose_name = "Reconnaissance de texte (OCR)"

    def ready(self):
        super().ready()
        from . import services
        services.register()
