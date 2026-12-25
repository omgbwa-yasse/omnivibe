"""R — indicators of the Marketing home (/apps/marketing). Labels shown in French."""

import datetime as dt

from django.utils import timezone

from omni.vertical import Kpi, dashboard, link_kpis, live, ratio, total

from .models import Campaign, CampaignRecipient, ContentItem, Subscription, Suppression

M = "marketing"


def _since(days=30):
    return timezone.now() - dt.timedelta(days=days)


def _recs(e):
    return CampaignRecipient.objects.filter(entity_id=e, state="sent", sent_at__gte=_since())


def _roi(e):
    sent = live(Campaign, e, status="sent", sent_at__gte=_since(90))
    cost = total(sent, "cost")
    return ratio(total(sent, "revenue") - cost, cost)


dashboard(
    M,
    Kpi("subscribers", "Abonnés", lambda e: live(Subscription, e, status="subscribed").values("email", "phone")
        .distinct().count()),
    Kpi("to_approve", "Campagnes à valider", lambda e: live(Campaign, e, status="to_approve").count(), tone="warn"),
    Kpi("scheduled", "Campagnes programmées", lambda e: live(Campaign, e, status="scheduled").count()),
    Kpi("sent_30", "Messages envoyés (30 j)", lambda e: _recs(e).count()),
    Kpi("open_rate", "Taux d'ouverture (30 j)", lambda e: ratio(_recs(e).exclude(opened_at=None).count(),
                                                               _recs(e).count()), "percent"),
    Kpi("click_rate", "Taux de clic (30 j)", lambda e: ratio(_recs(e).exclude(clicked_at=None).count(),
                                                             _recs(e).count()), "percent"),
    Kpi("leads_90", "Pistes générées (90 j)", lambda e: sum(live(Campaign, e, sent_at__gte=_since(90))
                                                           .values_list("leads_count", flat=True)), tone="good"),
    Kpi("revenue_90", "Ventes attribuées (90 j)", lambda e: total(live(Campaign, e, sent_at__gte=_since(90)),
                                                                 "revenue"), "money", "Affaires gagnées du CRM avec le "
        "code de la campagne", "good"),
    Kpi("roi_90", "Retour sur investissement (90 j)", _roi, "percent", "(ventes − coûts) / coûts"),
    Kpi("contents_week", "Publications prévues sous 7 j", lambda e: live(
        ContentItem, e, status__in=["idea", "draft", "in_review", "approved"], publish_on__gte=timezone.localdate(),
        publish_on__lte=timezone.localdate() + dt.timedelta(days=7)).count()),
    Kpi("contents_review", "Contenus à relire", lambda e: live(ContentItem, e, status="in_review").count(),
        tone="warn"),
    Kpi("suppressed", "Adresses exclues", lambda e: Suppression.objects.filter(entity_id=e).count()),
)

link_kpis(M, {"to_approve": "campaigns?status=to_approve", "scheduled": "campaigns?status=scheduled",
              "contents_review": "contents?status=in_review", "subscribers": "subscriptions?status=subscribed",
              "suppressed": "suppressions"})
