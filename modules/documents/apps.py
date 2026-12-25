from omni.apps import OmniModuleConfig


class DocumentsConfig(OmniModuleConfig):
    default = True
    name = "modules.documents"
    label = "omni_documents"
    verbose_name = "Document engine"

    def ready(self):
        super().ready()
        from . import settings  # noqa: F401 — configuration check C01
