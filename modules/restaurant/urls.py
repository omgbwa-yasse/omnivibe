from omni.sector import module_urls

from . import services as s
from .models import MenuItem, OrderLine, RestaurantOrder

urlpatterns = module_urls("omni_restaurant", "restaurant", [
    (RestaurantOrder, "send", s.send_to_kitchen),
    (OrderLine, "ready", lambda ln, actor=None: s.mark_line(ln, to="ready", actor=actor)),
    (OrderLine, "served", lambda ln, actor=None: s.mark_line(ln, to="served", actor=actor)),
    (OrderLine, "cancel", s.cancel_line),
    (MenuItem, "food-cost", lambda i, actor=None: {k: str(v) for k, v in s.food_cost(i).items()}),
])
