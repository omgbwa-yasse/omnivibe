from omni.sector import module_urls

from . import services as s
from .models import Appointment

urlpatterns = module_urls("omni_appointments", "appointments", [
    (Appointment, "confirm", s.confirm), (Appointment, "complete", s.complete),
    (Appointment, "no-show", s.no_show), (Appointment, "cancel", s.cancel),
])
