from omni.sector import module_urls

from . import services as s
from .models import FoodOrder, TableBooking

urlpatterns = module_urls(
    "omni_website_restaurant",
    "website_restaurant",
    [
        (FoodOrder, "accept", s.accept),
        (FoodOrder, "refuse", s.refuse),
        (FoodOrder, "done", s.done),
        (TableBooking, "confirm", s.confirm_booking),
        (TableBooking, "decline", s.decline_booking),
        (TableBooking, "seat", s.seat),
        (TableBooking, "no_show", s.no_show),
    ],
)
