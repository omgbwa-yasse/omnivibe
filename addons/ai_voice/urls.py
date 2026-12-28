from django.urls import path

from . import services as s

urlpatterns = [path("ai/voice", s.config_view, name="ai_voice_config")]
