from omni.sector import module_urls

from . import services as s
from .models import EventQuote

urlpatterns = module_urls("omni_catering", "catering", [
    (EventQuote, "accept", s.accept), (EventQuote, "deliver", s.deliver),
    (EventQuote, "return-equipment", s.return_equipment),
    (EventQuote, "production-sheet", lambda q, actor=None: s.production_sheet(q)),
])
