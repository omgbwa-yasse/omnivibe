from omni.sector import module_urls

from . import services as s
from .models import Subscription

urlpatterns = module_urls("omni_subscriptions", "subscriptions", [
    (Subscription, "renew", s.renew), (Subscription, "cancel", s.cancel),
])
