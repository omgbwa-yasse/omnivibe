from omni.sector import module_urls

from . import services as s
from .models import TradeIn, VehicleSale

urlpatterns = module_urls("omni_car_dealer", "car_dealer", [
    (TradeIn, "accept", s.accept_trade_in), (VehicleSale, "deliver", s.deliver), (VehicleSale, "cancel", s.cancel),
])
