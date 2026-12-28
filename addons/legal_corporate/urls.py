from omni.sector import module_urls

from . import services as s
from .models import Meeting

urlpatterns = module_urls("omni_legal_corporate", "legal_corporate", [
    (Meeting, "hold", s.hold), (Meeting, "sign_minutes", s.sign_minutes), (Meeting, "cancel", s.cancel)])
