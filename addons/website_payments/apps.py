from omni.apps import OmniModuleConfig


class WebsitePaymentsConfig(OmniModuleConfig):
    default = True
    name = "addons.website_payments"
    label = "omni_website_payments"
    verbose_name = "Paiement en ligne sur le site"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401
        from .services import register

        register()
