from omni.sector import module_urls

from . import services as s
from .models import Claim, Deposit, DepositItem

urlpatterns = module_urls("omni_laundry", "laundry", [
    (DepositItem, "advance", s.advance_item), (Deposit, "pickup", s.pickup), (Claim, "settle", s.settle_claim),
])
