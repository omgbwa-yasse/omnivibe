from omni.sector import module_urls

from . import services as s
from .models import WebOrder

urlpatterns = module_urls(
    "omni_website_shop",
    "website_shop",
    [
        (WebOrder, "confirm", s.confirm),
        (WebOrder, "ship", s.ship),
        (WebOrder, "deliver", s.deliver),
        (WebOrder, "cancel", s.cancel),
    ],
)
