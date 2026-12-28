from omni.sector import module_urls

from . import services as s
from .models import Vendor

urlpatterns = module_urls("omni_privacy_vendors", "privacy_vendors", [
    (Vendor, "approve", s.approve), (Vendor, "suspend", s.suspend), (Vendor, "end", s.end)])
