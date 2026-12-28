from omni.sector import module_urls

from . import services as s
from .models import Run

urlpatterns = module_urls("omni_shifts_auto", "shifts_auto", [(Run, "fill", s.fill)])
