from omni.apps import OmniModuleConfig


class ProductsVariantsConfig(OmniModuleConfig):
    default = True
    name = "addons.products_variants"
    label = "omni_products_variants"
    verbose_name = "Product variants"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from . import services  # noqa: F401 — signals
