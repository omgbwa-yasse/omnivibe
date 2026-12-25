"""A flight search made for a travel file, and the orders placed in the GDS."""
from __future__ import annotations

from django.conf import settings
from django.db import models


class FlightSearch(models.Model):
    entity_id = models.IntegerField(db_index=True)
    file = models.ForeignKey("omni_travel_agency.TravelFile", on_delete=models.CASCADE, related_name="+")
    provider = models.CharField(max_length=10)
    params = models.JSONField(default=dict)          # origin, destination, departure, return, adults
    offers = models.JSONField(default=list)          # [{id, summary…, raw}]
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"


class FlightOrder(models.Model):
    STATUSES = [("booked", "Réservé"), ("cancelled", "Annulé")]

    entity_id = models.IntegerField(db_index=True)
    file = models.ForeignKey("omni_travel_agency.TravelFile", on_delete=models.CASCADE, related_name="+")
    booking = models.OneToOneField("omni_travel_agency.TravelBooking", on_delete=models.SET_NULL, null=True,
                                   blank=True, related_name="+")
    provider = models.CharField(max_length=10)
    order_id = models.CharField(max_length=120)
    pnr = models.CharField(max_length=12)
    summary = models.CharField(max_length=200)
    total = models.DecimalField(max_digits=16, decimal_places=2)
    currency = models.CharField(max_length=3)
    status = models.CharField(max_length=10, choices=STATUSES, default="booked")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.pnr
