from omni.sector import module_urls

from . import services as s
from .models import Visit

urlpatterns = module_urls("omni_ohs_medical", "ohs_medical", [(Visit, "record", s.record), (Visit, "cancel", s.cancel)])
