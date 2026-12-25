# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path

from . import api

urlpatterns = [
    path("chat_workplaces/conversations", api.conversations),
    path("chat_workplaces/conversations/<int:pk>/messages", api.conversation_messages),
]
