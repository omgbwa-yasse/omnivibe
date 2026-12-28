from omni.sector import module_urls

from . import services as s
from .models import WebSeatBooking

urlpatterns = module_urls(
    "omni_website_cinema", "website_cinema", [(WebSeatBooking, "cash", s.cash), (WebSeatBooking, "cancel", s.cancel)]
)
