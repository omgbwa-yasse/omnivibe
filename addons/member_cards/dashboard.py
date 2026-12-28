from django.utils import timezone

from omni.vertical import Kpi, dashboard, live

from .models import Card

M = "member_cards"

dashboard(
    M,
    Kpi("valid", "Cartes valides", lambda e: live(Card, e, status="issued").count()),
    Kpi("expired", "Cartes expirées à renouveler",
        lambda e: live(Card, e, status="issued", valid_until__lt=timezone.localdate()).count(), tone="warn"),
)
