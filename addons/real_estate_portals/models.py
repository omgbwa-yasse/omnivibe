"""A property portal fed by the agency, and the contact requests it sent."""
from __future__ import annotations

import secrets

from django.db import models


def new_token() -> str:
    return secrets.token_urlsafe(24)


class Portal(models.Model):
    FORMATS = [("trovit", "XML (format Trovit)"), ("json", "JSON")]

    entity_id = models.IntegerField(db_index=True)
    name = models.CharField(max_length=120)
    format = models.CharField(max_length=8, choices=FORMATS, default="trovit")
    kinds = models.CharField(max_length=12, default="sale,rental")      # which mandates go out
    token = models.CharField(max_length=64, default=new_token, unique=True)
    active = models.BooleanField(default=True)
    pulls = models.PositiveIntegerField(default=0)
    last_pull = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class PortalLead(models.Model):
    portal = models.ForeignKey(Portal, on_delete=models.CASCADE, related_name="leads")
    entity_id = models.IntegerField(db_index=True)
    external_id = models.CharField(max_length=80, blank=True)
    listing = models.ForeignKey("omni_real_estate_agency.Listing", on_delete=models.SET_NULL, null=True,
                                related_name="+")
    lead = models.ForeignKey("omni_real_estate_agency.Lead", on_delete=models.SET_NULL, null=True, related_name="+")
    name = models.CharField(max_length=200)
    email = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=40, blank=True)
    message = models.TextField(blank=True)
    received_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-received_at"]
        constraints = [models.UniqueConstraint(fields=["portal", "external_id"], condition=~models.Q(external_id=""),
                                               name="real_estate_portals_lead_once")]

    def __str__(self) -> str:
        return self.name
