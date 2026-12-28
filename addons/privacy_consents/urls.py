from django.urls import path

from omni.sector import module_urls

from . import services as s
from .models import Consent

urlpatterns = module_urls("omni_privacy_consents", "privacy_consents", [(Consent, "withdraw", s.withdraw)]) + [
    path("privacy_consents/check", s.check_view, name="privacy_consents_check")]
