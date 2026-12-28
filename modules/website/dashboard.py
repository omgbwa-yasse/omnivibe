"""R01 — indicators of /apps/website."""

import datetime as dt

from django.db.models import Sum
from django.utils import timezone

from omni.vertical import Kpi, dashboard, live

from .models import Page, PageView, Post, Site

M = "website"


def _views(e, days):
    since = timezone.localdate() - dt.timedelta(days=days)
    return live(PageView, e, day__gte=since).aggregate(v=Sum("views"))["v"] or 0


dashboard(
    M,
    Kpi("sites", "Sites en ligne", lambda e: live(Site, e, status="online").count()),
    Kpi("views7", "Visites (7 jours)", lambda e: _views(e, 7)),
    Kpi("views30", "Visites (30 jours)", lambda e: _views(e, 30)),
    Kpi("drafts", "Pages en brouillon", lambda e: live(Page, e, status="draft").count()),
    Kpi("posts", "Articles publiés", lambda e: live(Post, e, status="published").count()),
)
