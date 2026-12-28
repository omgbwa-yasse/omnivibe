from omni.sector import module_urls

from . import services as s
from .models import Case

urlpatterns = module_urls("omni_hr_disciplinary", "hr_disciplinary",
                          [(Case, "convene", s.convene), (Case, "decide", s.decide),
                           (Case, "close", s.close), (Case, "drop", s.drop)])
