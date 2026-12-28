from django.urls import path

from omni.sector import module_urls

from . import services as s
from .models import Booking

urlpatterns = [path("calendar_rooms/availability", s.availability_view)] + module_urls(
    "omni_calendar_rooms", "calendar_rooms",
    [(Booking, "confirm", s.confirm), (Booking, "refuse", s.refuse), (Booking, "cancel", s.cancel)])
