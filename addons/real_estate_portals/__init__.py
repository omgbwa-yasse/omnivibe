"""Add-on real_estate_portals — the published listings of module 69 go out to the property portals, and the
portals' contact requests come back as leads.

- Each portal (`Portal`) has a private feed address: Trovit-format XML (read by Trovit, Mitula, Nestoria and most
  aggregators) or JSON. Only listings marked « published » under an active mandate appear.
- A portal posts its contact requests to `/leads/<token>`: the contact is found (email, phone) or created, and a
  lead of module 69 opens with the type, city and budget of the listing.
"""
from omni.apps import OmniModuleConfig


class RealEstatePortalsConfig(OmniModuleConfig):
    default = True
    name = "addons.real_estate_portals"
    label = "omni_real_estate_portals"
    verbose_name = "Real estate portals"

    def ready(self):
        super().ready()
        from . import services
        services.register()
