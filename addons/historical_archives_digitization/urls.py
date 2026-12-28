from django.urls import path

from omni.sector import module_urls

from . import services as s
from .models import Campaign, Job

urlpatterns = [path("historical_archives_digitization/jobs/<int:pk>/images", s.images_view, name="ha_digit_images")] + \
    module_urls("omni_historical_archives_digitization", "historical_archives_digitization", [
        (Campaign, "start", s.start), (Campaign, "close", s.close),
        (Job, "scanned", s.scanned), (Job, "approve", s.approve), (Job, "reject", s.reject)])
