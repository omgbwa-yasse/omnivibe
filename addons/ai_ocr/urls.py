from django.urls import path

from . import services as s

urlpatterns = [path("ai_ocr/read", s.read_view, name="ai_ocr_read")]
