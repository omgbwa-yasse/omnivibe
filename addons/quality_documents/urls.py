from omni.sector import module_urls

from . import services as s
from .models import Document, Version

urlpatterns = module_urls("omni_quality_documents", "quality_documents", [
    (Version, "check", s.check), (Version, "approve", s.approve), (Version, "reject", s.reject),
    (Version, "read", s.read), (Document, "reviewed", s.reviewed)])
