from omni.sector import module_urls

from . import services as s
from .models import TravelFile

urlpatterns = module_urls("omni_travel_agency", "travel_agency", [
    (TravelFile, "confirm", s.confirm), (TravelFile, "cancel", s.cancel),
    (TravelFile, "totals", lambda f, actor=None: {k: str(v) for k, v in s.totals(f).items()}),
])
