from django.urls import path

from . import services as s

urlpatterns = [path("ai_a2a/delegations", s.delegations_view, name="ai_a2a_delegations"),
               path("ai_a2a/agents/<int:agent_id>/openness", s.openness_view, name="ai_a2a_openness")]
