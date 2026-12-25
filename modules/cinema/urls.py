from omni.sector import module_urls

from . import services as s
from .models import Screening

urlpatterns = module_urls("omni_cinema", "cinema", [
    (Screening, "free-seats", lambda sc, actor=None: s.free_seats(sc)),
    (Screening, "fill-rate", lambda sc, actor=None: s.fill_rate(sc)),
])
