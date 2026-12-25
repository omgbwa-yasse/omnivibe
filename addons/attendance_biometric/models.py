"""Terminals, badge numbers of the employees, and every log received."""
from __future__ import annotations

import secrets

from django.db import models


def new_token() -> str:
    return secrets.token_urlsafe(24)


class Device(models.Model):
    BRANDS = [("zkteco", "ZKTeco (ADMS)"), ("hikvision", "Hikvision (ISAPI)"), ("file", "Fichier exporté")]

    entity_id = models.IntegerField(db_index=True)
    name = models.CharField(max_length=120)                  # « Entrée principale »
    brand = models.CharField(max_length=10, choices=BRANDS, default="zkteco")
    serial = models.CharField(max_length=60, blank=True)     # ZKTeco SN
    token = models.CharField(max_length=64, default=new_token, unique=True)
    location = models.CharField(max_length=120, blank=True)
    active = models.BooleanField(default=True)
    last_seen = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["serial"], condition=~models.Q(serial=""),
                                               name="attendance_biometric_serial_once")]

    def __str__(self) -> str:
        return self.name


class BadgeLink(models.Model):
    entity_id = models.IntegerField(db_index=True)
    pin = models.CharField(max_length=40)                    # badge / user number in the terminal
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.CASCADE, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity_id", "pin"], name="attendance_biometric_pin_once")]

    def __str__(self) -> str:
        return self.pin


class DeviceLog(models.Model):
    STATUSES = [("ok", "Pointage créé"), ("duplicate", "Doublon ignoré"), ("unknown", "Badge inconnu"),
                ("refused", "Refusé"), ("error", "En erreur")]

    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name="logs")
    entity_id = models.IntegerField(db_index=True)
    pin = models.CharField(max_length=40)
    at = models.DateTimeField()
    state = models.CharField(max_length=4, blank=True)       # terminal status code (0 in, 1 out…)
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.SET_NULL, null=True, related_name="+")
    punch = models.ForeignKey("omni_attendance.Punch", on_delete=models.SET_NULL, null=True, related_name="+")
    status = models.CharField(max_length=10, choices=STATUSES)
    detail = models.CharField(max_length=300, blank=True)
    received_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-at"]
        constraints = [models.UniqueConstraint(fields=["device", "pin", "at"], name="attendance_biometric_log_once")]

    def __str__(self) -> str:
        return f"{self.pin} {self.at:%Y-%m-%d %H:%M}"
