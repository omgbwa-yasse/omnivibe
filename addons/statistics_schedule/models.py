from django.conf import settings
from django.db import models


class Schedule(models.Model):
    class Frequency(models.TextChoices):
        DAILY = "daily", "Chaque jour"
        WEEKLY = "weekly", "Chaque semaine (lundi)"
        MONTHLY = "monthly", "Chaque mois (le 1er)"

    entity = models.ForeignKey("omni_core.Entity", on_delete=models.CASCADE, related_name="+")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    name = models.CharField(max_length=120)
    module = models.CharField(max_length=60)
    resource = models.CharField(max_length=80)
    params = models.JSONField(default=dict, blank=True)  # group, measure, filters… as on /statistics
    fmt = models.CharField(max_length=4, default="xlsx")
    frequency = models.CharField(max_length=8, choices=Frequency.choices, default=Frequency.WEEKLY)
    hour = models.PositiveSmallIntegerField(default=7)
    recipients = models.TextField()
    is_active = models.BooleanField(default=True)
    next_run_at = models.DateTimeField(null=True, blank=True, db_index=True)
    last_sent_at = models.DateTimeField(null=True, blank=True)
    last_error = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name
