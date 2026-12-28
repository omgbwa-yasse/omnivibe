from omni.sector import module_urls

from . import services as s
from .models import Series

urlpatterns = module_urls("omni_calendar_recurrence", "calendar_recurrence",
                          [(Series, "generate", s.generate), (Series, "end_series", s.end_series)])
