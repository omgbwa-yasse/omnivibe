from django.conf import settings
from django.db import models


class VapidKey(models.Model):
    """The server's key pair for Web Push (one for the installation), made on first use."""

    private_pem = models.TextField()
    public_key = models.CharField(max_length=200)  # base64url, given to the browsers
    created_at = models.DateTimeField(auto_now_add=True)


class Subscription(models.Model):
    """A browser or phone of a user that accepted the notifications."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="push_subscriptions")
    endpoint = models.URLField(max_length=600, unique=True)
    p256dh = models.CharField(max_length=200)
    auth = models.CharField(max_length=100)
    device = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_sent_at = models.DateTimeField(null=True, blank=True)
    failures = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = "appareil abonné"
        verbose_name_plural = "appareils abonnés"
