from omni.sector import module_urls

from . import services as s
from .models import Contract

urlpatterns = module_urls("omni_contracts", "contracts", [
    (Contract, "sign", s.sign), (Contract, "renew", s.renew), (Contract, "terminate", s.terminate),
    (Contract, "amend", s.amend),
])
