"""R01 — indicators of the module dashboard: volumes only, never the content of anyone's documents."""
import datetime as dt

from django.db.models import Sum
from django.utils import timezone

from omni.vertical import Kpi, dashboard, live

from .models import Comment, Document, Share, Version

M = "office"


def _docs(e: int):
    return live(Document, e, trashed_at__isnull=True)


dashboard(
    M,
    Kpi("documents", "Documents", lambda e: _docs(e).count()),
    Kpi("active", "Modifiés depuis 7 jours",
        lambda e: _docs(e).filter(edited_at__gte=timezone.now() - dt.timedelta(days=7)).count()),
    Kpi("shared", "Documents partagés", lambda e: live(Share, e).exclude(document=None).values("document").distinct()
        .count()),
    Kpi("open", "Commentaires ouverts", lambda e: live(Comment, e, status="open", parent__isnull=True).count(),
        tone="warn"),
    Kpi("versions", "Versions gardées", lambda e: Version.objects.filter(entity_id=e).count()),
    Kpi("storage", "Fichiers (Mo)", lambda e: int((Document.objects.filter(entity_id=e).aggregate(n=Sum("size"))["n"]
                                                   or 0) / 1024 / 1024)),
)
