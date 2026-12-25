from omni.apps import OmniModuleConfig


class PortalConfig(OmniModuleConfig):
    default = True
    name = "addons.portal"
    label = "omni_portal"
    verbose_name = "Customer portal"

    def ready(self):
        super().ready()
        from omni.events import bus

        from .billing import on_payment_confirmed
        bus.subscribe("payments.payment.confirmed", on_payment_confirmed)
        from .shop import register
        register()
        from django.apps import apps
        if apps.is_installed("addons.payments_mobile_money"):
            from addons.payments_mobile_money import services as mm

            from .billing import return_url
            if return_url not in mm.RETURN_URLS:
                mm.RETURN_URLS.append(return_url)
