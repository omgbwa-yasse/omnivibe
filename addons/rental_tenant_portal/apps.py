from omni.apps import OmniModuleConfig


class RentalTenantPortalConfig(OmniModuleConfig):
    default = True
    name = "addons.rental_tenant_portal"
    label = "omni_rental_tenant_portal"
    verbose_name = "Tenant portal"

    def ready(self):
        super().ready()
        from addons.portal import services as portal

        from . import services
        services.register()
        if services.section not in portal.SECTIONS:
            portal.SECTIONS.append(services.section)
        portal.HIDDEN_KINDS.update({"omni_property_rental.lease"})
