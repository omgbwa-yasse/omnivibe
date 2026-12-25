"""R — indicators of the module dashboard (/apps/ai_shell)."""

import datetime as dt

from django.db.models import Avg
from django.utils import timezone

from omni.vertical import Kpi, dashboard, link_kpis

from .models import AccessToken, CommandLog, PendingCommand

M = "ai_shell"


def _day():
    return timezone.now() - dt.timedelta(days=1)


dashboard(
    M,
    Kpi("commands", "Commandes (24 h)", lambda e: CommandLog.objects.filter(entity_id=e, created_at__gte=_day())
        .count()),
    Kpi("writes", "Écritures exécutées (24 h)", lambda e: CommandLog.objects.filter(
        entity_id=e, created_at__gte=_day(), verb__in=["new", "set", "do"], status="ok").count()),
    Kpi("errors", "Refus et erreurs (24 h)", lambda e: CommandLog.objects.filter(
        entity_id=e, created_at__gte=_day(), status="error").count(), tone="warn"),
    Kpi("avg_chars", "Taille moyenne d'une réponse (car.)", lambda e: int(CommandLog.objects.filter(
        entity_id=e, created_at__gte=_day()).aggregate(a=Avg("output_chars"))["a"] or 0)),
    Kpi("pending", "Commandes à confirmer", lambda e: PendingCommand.objects.filter(
        entity_id=e, status="pending", expires_at__gt=timezone.now()).count()),
    Kpi("tokens", "Jetons MCP actifs", lambda e: AccessToken.objects.filter(
        entity_id=e, revoked_at__isnull=True, expires_at__gt=timezone.now()).count()),
)

link_kpis(M, {"commands": "journal", "errors": "journal?status=error", "pending": "pending?state=pending",
              "tokens": "tokens"})
