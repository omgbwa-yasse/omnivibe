from django.urls import path

from omni.sector import module_urls

from . import services as s

urlpatterns = module_urls("omni_contacts_consent", "contacts_consent", []) + [
    path("contacts_consent/check", s.check_view, name="contacts_consent_check")]
