from omni.sector import module_urls

from . import services as s
from .models import Attraction, ParkTicket

urlpatterns = module_urls("omni_leisure_park", "leisure_park", [
    (ParkTicket, "enter", lambda t, actor=None: s.enter(entity=t.entity, code=t.code, actor=actor)),
    (Attraction, "call", lambda a, actor=None: s.call_due(a)),
])
