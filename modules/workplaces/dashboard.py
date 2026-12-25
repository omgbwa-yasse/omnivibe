"""R — indicators of the module dashboard (/apps/workplaces)."""

from django.db.models import Sum

from omni.vertical import Kpi, dashboard, link_kpis, live

from .models import Document, Invitation, Member, MembershipRequest, Message, Workplace

M = "workplaces"


def _storage_mb(e: int) -> int:
    return int((live(Workplace, e).aggregate(n=Sum("storage_used"))["n"] or 0) / 1024 / 1024)


dashboard(
    M,
    Kpi("active", "Espaces actifs", lambda e: live(Workplace, e, status="active").count()),
    Kpi("members", "Membres", lambda e: Member.objects.filter(entity_id=e, is_active=True).count()),
    Kpi("documents", "Documents", lambda e: live(Document, e, is_current=True).count()),
    Kpi("storage", "Stockage utilisé (Mo)", _storage_mb),
    Kpi("messages", "Messages", lambda e: live(Message, e).count()),
    Kpi("pending", "Invitations et demandes en attente",
        lambda e: live(Invitation, e, status="pending").count() + live(MembershipRequest, e, status="pending").count(),
        tone="warn"),
)

link_kpis(M, {"active": "workplaces?state=active", "members": "members", "documents": "documents",
              "messages": "messages", "pending": "invitations?state=pending"})
