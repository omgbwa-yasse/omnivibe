from omni.apps import OmniModuleConfig


class DocumentsSignQualifiedConfig(OmniModuleConfig):
    default = True
    name = "addons.documents_sign_qualified"
    label = "omni_documents_sign_qualified"
    verbose_name = "Qualified signature and timestamping"

    def ready(self):
        super().ready()
        from .services import register
        register()
