from omni.apps import OmniModuleConfig


class ComplianceAmlConfig(OmniModuleConfig):
    default = True
    name = "country_packs.compliance_aml"
    label = "pack_compliance_aml"
    verbose_name = "Anti-money-laundering compliance pack"

    def ready(self):
        super().ready()
        from omni.sector import register_admin
        register_admin(self.label)
        from django.db.models.signals import post_save

        from omni.core.models import Entity

        from . import settings  # noqa: F401 — configuration checks
        from .services import install_defaults

        def _install(sender, instance, created, raw=False, **kw):
            if created and not raw:
                install_defaults(instance)
        post_save.connect(_install, sender=Entity, weak=False, dispatch_uid="compliance_aml.defaults")
