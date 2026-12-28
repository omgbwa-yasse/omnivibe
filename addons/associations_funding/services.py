from django.db.models import Sum


def refresh_campaign(campaign):
    total = Donation.objects.filter(campaign=campaign, status="recorded").aggregate(s=Sum("amount"))["s"] or 0
    type(campaign).objects.filter(pk=campaign.pk).update(collected=total)


from .models import Donation
