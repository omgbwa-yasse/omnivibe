"""Room types mapped at the channel manager, and the bookings received from the sites."""
from __future__ import annotations

from decimal import Decimal

from django.db import models

CHANNELS = [("booking", "Booking.com"), ("expedia", "Expedia"), ("other", "Autre site")]


class ChannelMapping(models.Model):
    entity_id = models.IntegerField(db_index=True)
    room_type = models.OneToOneField("omni_hotel.RoomType", on_delete=models.CASCADE, related_name="+")
    external_room = models.CharField(max_length=80)           # room type id at the channel manager
    external_rate = models.CharField(max_length=80, blank=True)  # rate plan id
    markup = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0"))   # % added online
    active = models.BooleanField(default=True)
    dirty = models.BooleanField(default=True)                 # to be pushed again
    pushed_at = models.DateTimeField(null=True, blank=True)
    push_error = models.CharField(max_length=300, blank=True)

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"


class ChannelBooking(models.Model):
    STATUSES = [("queued", "Reçue, à traiter"), ("created", "Réservation créée"), ("modified", "Modifiée"),
                ("cancelled", "Annulée"), ("refused", "Refusée (plus de chambre)"), ("error", "En erreur")]

    entity_id = models.IntegerField(db_index=True)
    channel = models.CharField(max_length=10, choices=CHANNELS)
    external_id = models.CharField(max_length=80)
    reservation = models.ForeignKey("omni_hotel.Reservation", null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="+")
    status = models.CharField(max_length=10, choices=STATUSES, default="queued", db_index=True)
    guest_name = models.CharField(max_length=200, blank=True)
    arrival = models.DateField(null=True)
    departure = models.DateField(null=True)
    total = models.DecimalField(max_digits=14, decimal_places=2, null=True)
    payload = models.JSONField(default=dict)                  # the booking as given by the provider
    error = models.CharField(max_length=300, blank=True)
    received_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-received_at"]
        constraints = [models.UniqueConstraint(fields=["entity_id", "channel", "external_id"],
                                               name="uniq_channel_booking")]

    def __str__(self) -> str:
        return f"{type(self).__name__} {self.pk}"
