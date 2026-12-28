from omni.apps import OmniModuleConfig


class DocumentsHtmlPdfConfig(OmniModuleConfig):
    default = True
    name = "addons.documents_html_pdf"
    label = "omni_documents_html_pdf"
    verbose_name = "Rendu HTML en PDF"

    def ready(self):
        super().ready()
        from . import services
        services.register()
