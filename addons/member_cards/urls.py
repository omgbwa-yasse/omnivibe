from django.http import JsonResponse
from django.urls import path
from django.views.decorators.http import require_GET

from omni.vertical import VResource

from . import services as s
from .models import Card, CardTemplate
from .workflows import card_flow

M = "member_cards"
B = ["id", "entity_id"]
TPL = ["code", "name", "order", "is_active", "source", "layout", "header", "footer", "back_text", "primary_color",
       "accent_color", "show_qr", "validity_months"]
R = [
    VResource(model=CardTemplate, endpoint=f"{M}/templates", module=M, label="Modèles de cartes", fields=B + TPL,
              writable=TPL, filters={"source"}, ordering="order", actions={"issue_batch": s.issue_batch}),
    VResource(model=Card, endpoint=f"{M}/cards", module=M, label="Cartes émises", group="Cartes de membre",
              workflow=card_flow, validate=s.validate_card,
              fields=B + ["number", "template_id", "source", "record_ref", "holder", "title", "organisation",
                          "member_number", "details", "issued_on", "valid_until", "status", "status_reason"],
              writable=["template_id", "record_ref"], filters={"number", "source", "record_ref", "template_id"},
              ordering="-issued_on", actions={"render": s.render, "renew": s.renew},
              action_states={"renew": ["issued"]}, extra={"state": s.state}),
]


@require_GET
def verify(request, token: str):
    """Public: what the QR code of a card says (no account needed, nothing personal beyond the name)."""
    return JsonResponse(s.verify(token))


urlpatterns = [path(f"{M}/verify/<str:token>", verify), *[u for r in R for u in r.urls()]]

from . import dashboard  # noqa: E402,F401
from omni.vertical import side_menu  # noqa: E402

side_menu(M, "cards")
