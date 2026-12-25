"""R — indicators of the module dashboard (/apps/webmail)."""

from omni.vertical import Kpi, dashboard, link_kpis, live

from .models import Duplicate, EmailAccount, EmailMessage

M = "webmail"

dashboard(
    M,
    Kpi("accounts", "Comptes actifs", lambda e: live(EmailAccount, e, status="active").count()),
    Kpi("unread", "Non lus", lambda e: live(EmailMessage, e, incoming=True, is_read=False).count()),
    Kpi("queued", "En attente d'envoi", lambda e: live(EmailMessage, e, status="queued").count()),
    Kpi("failed", "Envois en échec", lambda e: live(EmailMessage, e, status="failed").count(), tone="warn"),
    Kpi("duplicates", "Doublons à trancher", lambda e: live(Duplicate, e, status="pending").count(), tone="warn"),
    Kpi("errors", "Comptes en erreur", lambda e: live(EmailAccount, e, status="error").count(), tone="warn"),
)

link_kpis(M, {"accounts": "accounts?state=active", "unread": "messages?is_read=false&incoming=true",
              "queued": "messages?state=queued", "failed": "messages?state=failed",
              "duplicates": "duplicates?state=pending", "errors": "accounts?state=error"})
