from django.conf import settings
from django.db import models


class Article(models.Model):
    entity = models.ForeignKey("omni_core.Entity", on_delete=models.CASCADE, related_name="+")
    category = models.ForeignKey(
        "omni_helpdesk.TicketCategory", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=80)
    body = models.TextField()
    is_public = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    views = models.PositiveIntegerField(default=0)
    helpful = models.PositiveIntegerField(default=0)
    not_helpful = models.PositiveIntegerField(default=0)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title"]
        constraints = [models.UniqueConstraint(fields=["entity", "slug"], name="helpdesk_kb_slug")]

    def __str__(self) -> str:
        return self.title
