from omni.sector import module_urls

from . import services as s
from .models import Report

urlpatterns = module_urls("omni_quality_8d", "quality_8d", [(Report, "advance", s.advance)])
