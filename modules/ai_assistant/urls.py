# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path

from . import api

urlpatterns = [
    path("ai/conversations", api.conversations),
    path("ai/conversations/<int:pk>", api.conversation_detail),
    path("ai/conversations/<int:pk>/messages", api.send),
    path("ai/conversations/<int:pk>/close", api.close),
    path("ai/mentions", api.mention_suggestions),
    path("ai/memories", api.memories),
    path("ai/memories/<int:pk>", api.memory_detail),
    path("ai/tool-calls/<int:pk>/decide", api.decide),
    path("ai/run", api.run),
    path("ai/skills", api.skills_view),
    path("ai/skills/<int:pk>", api.skill_detail),
    path("ai/skills/<int:pk>/editors", api.skill_editors),
    path("ai/providers", api.providers),
    path("ai/providers/<int:pk>/test", api.provider_test),
    path("ai/providers/<int:pk>/models", api.provider_models),
    path("ai/profiles/<slug:code>", api.profile),
    path("ai/usage", api.usage),
]
