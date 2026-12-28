from omni.sector import module_urls

from . import services as s
from .models import Publication

urlpatterns = module_urls("omni_marketing_social_publish", "marketing_social_publish",
                          [(Publication, "publish_now", s.publish_now), (Publication, "cancel", s.cancel)])
