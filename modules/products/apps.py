from omni.apps import OmniModuleConfig


class ProductsConfig(OmniModuleConfig):
    default = True
    name = "modules.products"
    label = "omni_products"
    verbose_name = "Products and services"

    def ready(self):
        super().ready()
        from django.db.models.signals import post_save

        from omni.core.models import Entity
        from omni.imports import register as register_import
        from omni.search import register

        from . import settings  # noqa: F401 — usage lock and configuration checks
        from .importer import IMPORTER
        from .search import provider
        register("products", provider)            # global search (module 122)
        register_import(IMPORTER)                 # import assistant (module 123)
        post_save.connect(_install_defaults, sender=Entity, dispatch_uid="products_default_references")


def _install_defaults(sender, instance, created, **kwargs):
    """Every new entity receives the delivered units of measure and categories."""
    if created:
        from .defaults import install_defaults
        install_defaults(instance.pk)
