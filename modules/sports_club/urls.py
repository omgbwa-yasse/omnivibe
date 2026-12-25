from omni.sector import module_urls

from . import services as s
from .models import Competition, Match

urlpatterns = module_urls("omni_sports_club", "sports_club", [
    (Match, "result", s.record_result),
    (Competition, "standings", lambda c, actor=None: s.standings(c)),
])
