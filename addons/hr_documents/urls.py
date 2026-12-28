from omni.sector import module_urls

from . import services as s
from .models import Certificate

urlpatterns = module_urls("omni_hr_documents", "hr_documents",
                          [(Certificate, "issue", s.issue), (Certificate, "refuse", s.refuse)])
