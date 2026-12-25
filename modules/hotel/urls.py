from omni.sector import module_urls

from . import services as s
from .models import HousekeepingTask, Reservation

urlpatterns = module_urls("omni_hotel", "hotel", [
    (Reservation, "check-in", s.check_in), (Reservation, "check-out", s.check_out),
    (Reservation, "cancel", s.cancel), (Reservation, "charge", s.add_charge),
    (HousekeepingTask, "done", s.mark_clean),
])
