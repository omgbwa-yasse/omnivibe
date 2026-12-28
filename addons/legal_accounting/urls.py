from omni.sector import module_urls

from . import services as s
from .models import Posting

urlpatterns = module_urls("omni_legal_accounting", "legal_accounting", [(Posting, "retry", s.retry)])
