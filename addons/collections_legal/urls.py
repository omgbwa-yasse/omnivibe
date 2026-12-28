from omni.sector import module_urls

from . import services as s
from .models import LegalCase

urlpatterns = module_urls("omni_collections_legal", "collections_legal",
                          [(LegalCase, "advance", s.advance), (LegalCase, "record", s.record)])
