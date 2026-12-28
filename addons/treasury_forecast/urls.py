from omni.sector import module_urls

from . import services as s
from .models import Forecast

urlpatterns = module_urls("omni_treasury_forecast", "treasury_forecast", [(Forecast, "compute", s.compute)])
