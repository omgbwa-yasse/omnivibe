from omni.apps import OmniModuleConfig


class ComplianceFinanceConfig(OmniModuleConfig):
    default = True
    name = "country_packs.compliance_finance"
    label = "pack_compliance_finance"
    verbose_name = "Financial compliance pack (microfinance)"

    def ready(self):
        super().ready()
        from django.db.models.signals import post_save

        from omni.core.models import Entity
        from omni.sector import register_admin

        from .services import install_defaults
        register_admin(self.label)
        from . import settings  # noqa: F401

        def _install(sender, instance, created, raw=False, **kw):
            if created and not raw:
                install_defaults(instance)
        post_save.connect(_install, sender=Entity, weak=False, dispatch_uid="compliance_finance.defaults")
