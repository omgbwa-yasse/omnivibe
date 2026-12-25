from omni.sector import module_urls

from . import services as s
from .models import Shift

urlpatterns = module_urls("omni_fuel_station", "fuel_station", [(Shift, "close", s.close_shift)])
