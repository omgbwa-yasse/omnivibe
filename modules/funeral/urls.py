from omni.sector import module_urls

from . import services as s
from .models import DeceasedFile

urlpatterns = module_urls("omni_funeral", "funeral", [
    (DeceasedFile, "invoice", s.invoice), (DeceasedFile, "close", s.close),
])
