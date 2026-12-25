from omni.sector import module_urls

from . import services as s
from .models import RepairTicket

urlpatterns = module_urls("omni_repair_shop", "repair_shop", [
    (RepairTicket, "approve", s.approve), (RepairTicket, "refuse", s.refuse), (RepairTicket, "repair", s.repair),
    (RepairTicket, "deliver", s.deliver),
    (RepairTicket, "quote", lambda t, actor=None: str(s.quote_total(t))),
])
