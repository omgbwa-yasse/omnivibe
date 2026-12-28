"""Sunday school add-on of Church (145): classes by age, monitors, children with their health alerts, people
allowed to collect each child, lessons and the secure check-in / check-out of every session."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, unique_code


class SchoolClass(VModel):
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=120)
    min_age = models.PositiveIntegerField(_("from age"), default=3)
    max_age = models.PositiveIntegerField(_("to age"), default=5)
    room = models.CharField(_("room"), max_length=80, blank=True)
    capacity = models.PositiveIntegerField(_("capacity"), default=25)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["min_age"]
        constraints = [unique_code("sunday_class")]

    def __str__(self) -> str:
        return self.name


class Monitor(VModel):
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="monitors")
    member = models.ForeignKey("omni_church.Member", on_delete=models.PROTECT, related_name="+")
    lead = models.BooleanField(_("head monitor"), default=False)
    trained_on = models.DateField(_("trained on"), null=True, blank=True)
    background_check = models.BooleanField(_("background check done"), default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["school_class", "member"], name="sunday_monitor_once")]


class Child(VModel):
    name = models.CharField(_("name"), max_length=150)
    birth_date = models.DateField(_("birth date"))
    sex = models.CharField(_("sex"), max_length=1, choices=[("f", _("Girl")), ("m", _("Boy"))], blank=True)
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, related_name="children")
    parent = models.ForeignKey("omni_church.Member", null=True, blank=True, on_delete=models.PROTECT,
                               related_name="+", verbose_name=_("parent (member)"))
    parent_name = models.CharField(_("parent (not a member)"), max_length=150, blank=True)
    parent_phone = models.CharField(_("parent's phone"), max_length=40)
    allergies = models.CharField(_("allergies"), max_length=255, blank=True)
    medical_notes = models.TextField(_("medical notes"), blank=True)
    photo_consent = models.BooleanField(_("photos allowed"), default=False)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Pickup(VModel):
    """A person allowed to collect the child (with a code given to the parents)."""

    child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name="pickups")
    name = models.CharField(_("name"), max_length=150)
    relationship = models.CharField(_("relationship"), max_length=60)
    phone = models.CharField(_("phone"), max_length=40, blank=True)
    code = models.CharField(_("pickup code"), max_length=8, editable=False)
    is_active = models.BooleanField(_("active"), default=True)


class Session(VModel):
    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, related_name="sessions")
    date = models.DateField(_("date"))
    lesson = models.CharField(_("lesson"), max_length=200)
    scripture = models.CharField(_("bible text"), max_length=120, blank=True)
    memory_verse = models.CharField(_("memory verse"), max_length=255, blank=True)
    monitor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", verbose_name=_("monitor on duty"))
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.OPEN, editable=False)

    class Meta:
        ordering = ["-date"]
        constraints = [models.UniqueConstraint(fields=["school_class", "date"], name="sunday_session_once")]

    def __str__(self) -> str:
        return f"{self.school_class} {self.date:%d/%m/%Y}"


class Presence(VModel):
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="presences")
    child = models.ForeignKey(Child, on_delete=models.PROTECT, related_name="presences")
    checked_in_at = models.DateTimeField(_("arrived at"), editable=False)
    picked_up_by = models.ForeignKey(Pickup, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                     editable=False)
    picked_up_at = models.DateTimeField(_("collected at"), null=True, blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["session", "child"], name="sunday_presence_once")]
