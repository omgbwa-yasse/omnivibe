from omni.vertical import T, Workflow

from .models import Card

M = "member_cards"

card_flow = Workflow(
    Card, M, {"revoke": T(("issued",), "revoked", "revoke_card", "member_cards.card.revoked", reason=True)},
)
