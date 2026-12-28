from omni.vertical import Kpi, dashboard, live

from .models import Child, Presence, Session

M = "church_sunday_school"


def _last(e):
    s = live(Session, e).order_by("-date").first()
    return s.presences.count() if s else 0


dashboard(
    M,
    Kpi("children", "Enfants inscrits", lambda e: live(Child, e, is_active=True).count()),
    Kpi("last", "Présents au dernier culte", _last),
    Kpi("alerts", "Enfants avec allergie", lambda e: live(Child, e, is_active=True).exclude(allergies="").count(),
        tone="warn"),
    Kpi("waiting", "Enfants pas encore récupérés",
        lambda e: live(Presence, e, picked_up_at__isnull=True, session__status="open").count(), tone="warn"),
)
