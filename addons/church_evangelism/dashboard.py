from omni.vertical import Kpi, dashboard, live

from .models import Campaign, FieldContact

M = "church_evangelism"

dashboard(
    M,
    Kpi("running", "Campagnes en cours", lambda e: live(Campaign, e, status="running").count()),
    Kpi("to_follow", "Personnes à relancer", lambda e: live(FieldContact, e, status="new").count(), tone="warn"),
    Kpi("visitors", "Venues à l'église", lambda e: live(FieldContact, e, status="visitor").count()),
)
