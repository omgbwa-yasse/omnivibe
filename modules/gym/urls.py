from omni.sector import module_urls

from . import services as s
from .models import AccessCard, ClassBooking

urlpatterns = module_urls("omni_gym", "gym", [
    (ClassBooking, "cancel", s.cancel_booking),
    (AccessCard, "check", lambda card, actor=None: s.check_access(entity=card.entity, card_code=card.code)),
])
