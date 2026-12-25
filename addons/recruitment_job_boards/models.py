"""A job board fed by the entity, and the applications that came through the careers page."""
from __future__ import annotations

import secrets

from django.db import models


def new_token() -> str:
    return secrets.token_urlsafe(24)


class JobBoard(models.Model):
    entity_id = models.IntegerField(db_index=True)
    name = models.CharField(max_length=120)                 # « Indeed », « Emploi.cm »
    code = models.SlugField(max_length=30)                  # in the apply link (?source=code)
    token = models.CharField(max_length=64, default=new_token, unique=True)
    active = models.BooleanField(default=True)
    pulls = models.PositiveIntegerField(default=0)
    last_pull = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["entity_id", "code"], name="recruitment_job_boards_code")]

    def __str__(self) -> str:
        return self.name


class WebApplication(models.Model):
    """Trace of an application received online (the application itself belongs to module 132)."""
    entity_id = models.IntegerField(db_index=True)
    application = models.ForeignKey("omni_recruitment.Application", on_delete=models.SET_NULL, null=True,
                                    related_name="+")
    board = models.ForeignKey(JobBoard, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    opening_number = models.CharField(max_length=40)
    channel = models.CharField(max_length=8, default="careers")     # careers | demo
    received_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-received_at"]

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"
