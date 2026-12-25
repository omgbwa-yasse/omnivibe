"""R — indicators of the module dashboard (/apps/chat)."""

import datetime as dt

from django.utils import timezone

from omni.vertical import Kpi, dashboard, link_kpis

from .models import Channel, Message, ModerationLog, Presence

M = "chat"


def _since(days):
    return timezone.now() - dt.timedelta(days=days)


dashboard(
    M,
    Kpi("channels", "Canaux actifs", lambda e: Channel.objects.filter(
        entity_id=e, status="active", kind__in=["public", "private", "announce", "unit"]).count()),
    Kpi("messages_7d", "Messages sur 7 jours", lambda e: Message.objects.filter(
        entity_id=e, created_at__gte=_since(7)).count()),
    Kpi("discussions", "Discussions directes et de groupe", lambda e: Channel.objects.filter(
        entity_id=e, kind__in=["direct", "group"]).count()),
    Kpi("active_people", "Personnes actives aujourd'hui", lambda e: Presence.objects.filter(
        entity_id=e, last_seen_at__gte=_since(1)).count()),
    Kpi("hidden", "Messages masqués (30 jours)", lambda e: ModerationLog.objects.filter(
        entity_id=e, action="hide", at__gte=_since(30)).count(), tone="warn"),
)

link_kpis(M, {"channels": "channels?state=active", "messages_7d": "messages", "hidden": "moderation"})
