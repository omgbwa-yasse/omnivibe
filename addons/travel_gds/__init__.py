"""Add-on travel_gds — flights searched and booked in Amadeus from the travel file of module 60.

- Search: origin, destination, dates and travellers of the file; the offers are kept with the search.
- Booking: the offer is priced again, then ordered; the PNR becomes a « flight » booking of the file (supplier
  cost from Amadeus, selling price with the agency markup), so the module's rules (PNR before confirmation,
  margin, supplier order) apply unchanged.
- Cancellation: the order is cancelled in Amadeus and the booking leaves the file, only while it is a quote.
"""
from omni.apps import OmniModuleConfig


class TravelGdsConfig(OmniModuleConfig):
    default = True
    name = "addons.travel_gds"
    label = "omni_travel_gds"
    verbose_name = "Travel GDS (Amadeus)"

    def ready(self):
        super().ready()
        from . import services
        services.register()
