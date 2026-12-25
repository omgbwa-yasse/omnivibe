"""Models of module 134 (docs/06-classes.md). States change only through `services`."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy

from omni.core.models import OmniModel, OmniReferenceModel, Unit

MONEY = {"max_digits": 14, "decimal_places": 2}


class Priority(models.TextChoices):
    LOW = "low", _("Low")
    MEDIUM = "medium", _("Medium")
    HIGH = "high", _("High")
    CRITICAL = "critical", _("Critical")


class Level(models.TextChoices):
    LOW = "low", _("Low")
    MEDIUM = "medium", _("Medium")
    HIGH = "high", _("High")


# ── SD01 reference lists ──────────────────────────────────────────────────────────────────
class TicketCategory(OmniReferenceModel):
    team = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                             verbose_name=_("default team"))

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("ticket category")
        verbose_name_plural = _("ticket categories")

    def in_use(self) -> bool:
        return self.tickets.exists()


class SlaRule(OmniModel):
    """Response and resolution delays of a category × priority (category empty = general rule)."""
    category = models.ForeignKey(TicketCategory, null=True, blank=True, on_delete=models.CASCADE,
                                 related_name="sla_rules")
    priority = models.CharField(_("priority"), max_length=8, choices=Priority.choices)
    response_hours = models.PositiveIntegerField(_("response delay (hours)"))
    resolution_hours = models.PositiveIntegerField(_("resolution delay (hours)"))

    class Meta:
        verbose_name = _("SLA rule")
        constraints = [models.UniqueConstraint(fields=["entity", "category", "priority"], name="hd_sla_uniq"),
                       models.UniqueConstraint(fields=["entity", "priority"], condition=Q(category__isnull=True),
                                               name="hd_sla_general_uniq")]


class AssetType(OmniReferenceModel):
    """T1 — tag prefix; workstations are the computers people use."""
    prefix = models.CharField(_("tag prefix"), max_length=10)
    is_workstation = models.BooleanField(_("workstation"), default=False)

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("asset type")

    def in_use(self) -> bool:
        return self.assets.exists()


# ── SD03 inventory ────────────────────────────────────────────────────────────────────────
class Asset(OmniModel):
    class Status(models.TextChoices):
        IN_STOCK = "in_stock", _("In stock")
        ASSIGNED = "assigned", _("Assigned")
        IN_REPAIR = "in_repair", _("In repair")
        RETIRED = "retired", _("Retired")

    tag = models.CharField(_("inventory tag"), max_length=40, editable=False)
    name = models.CharField(_("name"), max_length=200)
    type = models.ForeignKey(AssetType, on_delete=models.PROTECT, related_name="assets", verbose_name=_("type"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.IN_STOCK,
                              editable=False)
    status_reason = models.CharField(max_length=300, blank=True, editable=False)
    serial_number = models.CharField(_("serial number"), max_length=120, blank=True)
    manufacturer = models.CharField(_("manufacturer"), max_length=120, blank=True)
    model_ref = models.CharField(_("model"), max_length=120, blank=True)
    hostname = models.CharField(_("host name"), max_length=120, blank=True)
    os = models.CharField(_("operating system"), max_length=120, blank=True)
    purchase_date = models.DateField(_("purchase date"), null=True, blank=True)
    purchase_cost = models.DecimalField(_("purchase cost"), null=True, blank=True, **MONEY)
    warranty_until = models.DateField(_("warranty until"), null=True, blank=True)
    holder = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                               related_name="helpdesk_assets", editable=False, verbose_name=_("holder"))
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("unit"))
    location = models.CharField(_("location"), max_length=200, blank=True)
    notes = models.TextField(_("notes"), blank=True)
    retired_on = models.DateField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("IT asset")
        ordering = ["tag"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "tag"], name="hd_asset_uniq_tag"),
            models.CheckConstraint(condition=~Q(status="assigned") | Q(holder__isnull=False),
                                   name="hd_asset_assigned_has_holder"),
        ]
        indexes = [models.Index(fields=["entity", "status"]), models.Index(fields=["entity", "holder"])]

    def __str__(self) -> str:
        return f"{self.tag} {self.name}"


class AssetAssignment(OmniModel):
    """T4 — who held the asset, when."""
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="assignments")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    assigned_on = models.DateField()
    returned_on = models.DateField(null=True, blank=True)
    note = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-assigned_on", "-created_at"]


# ── SD04 software and licences ────────────────────────────────────────────────────────────
class Software(OmniModel):
    name = models.CharField(_("name"), max_length=200)
    publisher = models.CharField(_("publisher"), max_length=200, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = _("software")
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["entity", "name", "publisher"], name="hd_software_uniq")]

    def __str__(self) -> str:
        return self.name


class License(OmniModel):
    class Kind(models.TextChoices):
        PER_USER = "per_user", _("Per user")
        PER_DEVICE = "per_device", _("Per device")
        SITE = "site", _("Site licence (unlimited)")

    software = models.ForeignKey(Software, on_delete=models.PROTECT, related_name="licenses")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.PER_USER)
    seats = models.PositiveIntegerField(_("seats"), default=1)
    license_key = models.TextField(_("licence key"), blank=True)          # sensitive
    cost = models.DecimalField(_("cost"), null=True, blank=True, **MONEY)
    starts_on = models.DateField(_("starts on"), null=True, blank=True)
    expires_on = models.DateField(_("expires on"), null=True, blank=True)
    vendor = models.CharField(_("vendor"), max_length=200, blank=True)
    notes = models.TextField(_("notes"), blank=True)

    class Meta:
        verbose_name = _("licence")
        ordering = ["expires_on"]

    def __str__(self) -> str:
        return f"{self.software} ({self.get_kind_display()})"

    @property
    def expired(self) -> bool:
        return bool(self.expires_on and self.expires_on < timezone.localdate())


class LicenseSeat(OmniModel):
    license = models.ForeignKey(License, on_delete=models.CASCADE, related_name="seat_assignments")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                             related_name="+")
    asset = models.ForeignKey(Asset, null=True, blank=True, on_delete=models.PROTECT, related_name="license_seats")
    assigned_on = models.DateField()
    released_on = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-assigned_on"]
        constraints = [models.CheckConstraint(condition=Q(user__isnull=False) | Q(asset__isnull=False),
                                              name="hd_seat_has_holder")]


# ── SD02 tickets ──────────────────────────────────────────────────────────────────────────
class Ticket(OmniModel):
    class Kind(models.TextChoices):
        INCIDENT = "incident", _("Incident")
        REQUEST = "request", _("Service request")

    class Status(models.TextChoices):
        NEW = "new", _("New")
        ASSIGNED = "assigned", _("Assigned")
        IN_PROGRESS = "in_progress", _("In progress")
        WAITING = "waiting", _("Waiting for the user")
        RESOLVED = "resolved", _("Resolved")
        CLOSED = "closed", _("Closed")
        CANCELLED = "cancelled", pgettext_lazy("ticket status", "Cancelled")

    OPEN = (Status.NEW, Status.ASSIGNED, Status.IN_PROGRESS, Status.WAITING)

    number = models.CharField(_("number"), max_length=40, editable=False)
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.INCIDENT)
    title = models.CharField(_("title"), max_length=200)
    description = models.TextField(_("description"), blank=True)
    category = models.ForeignKey(TicketCategory, null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="tickets", verbose_name=_("category"))
    impact = models.CharField(_("impact"), max_length=8, choices=Level.choices, default=Level.LOW)
    urgency = models.CharField(_("urgency"), max_length=8, choices=Level.choices, default=Level.LOW)
    priority = models.CharField(_("priority"), max_length=8, choices=Priority.choices, default=Priority.LOW,
                                editable=False)
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="helpdesk_tickets",
                                  editable=False, verbose_name=_("requester"))
    asset = models.ForeignKey(Asset, null=True, blank=True, on_delete=models.PROTECT, related_name="tickets",
                              verbose_name=_("asset"))
    team = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("team"))
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="helpdesk_assigned", editable=False, verbose_name=_("agent"))
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.NEW, editable=False)
    response_due = models.DateTimeField(null=True, blank=True, editable=False)
    resolution_due = models.DateTimeField(null=True, blank=True, editable=False)
    first_response_at = models.DateTimeField(null=True, blank=True, editable=False)
    waiting_since = models.DateTimeField(null=True, blank=True, editable=False)
    waited_minutes = models.PositiveIntegerField(default=0, editable=False)
    resolved_at = models.DateTimeField(null=True, blank=True, editable=False)
    closed_at = models.DateTimeField(null=True, blank=True, editable=False)
    resolution = models.TextField(_("resolution"), blank=True, editable=False)
    satisfaction = models.PositiveSmallIntegerField(null=True, blank=True, editable=False)
    satisfaction_comment = models.CharField(max_length=500, blank=True, editable=False)
    cancel_reason = models.TextField(blank=True, editable=False)
    reopen_count = models.PositiveIntegerField(default=0, editable=False)
    task_id = models.UUIDField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("ticket")
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], name="hd_ticket_uniq_number"),
            models.CheckConstraint(condition=~Q(status="cancelled") | ~Q(cancel_reason=""),
                                   name="hd_ticket_cancelled_has_reason"),
            models.CheckConstraint(condition=Q(satisfaction__isnull=True) | Q(satisfaction__gte=1, satisfaction__lte=5),
                                   name="hd_ticket_satisfaction_range"),
        ]
        indexes = [models.Index(fields=["entity", "status"]), models.Index(fields=["entity", "assignee", "status"]),
                   models.Index(fields=["entity", "requester"])]

    def __str__(self) -> str:
        return f"{self.number} {self.title}"

    @property
    def is_open(self) -> bool:
        return self.status in self.OPEN

    @property
    def breached(self) -> bool:
        """Resolution delay exceeded (open: now; resolved: at resolution)."""
        if not self.resolution_due or self.status == self.Status.CANCELLED:
            return False
        ref = self.resolved_at or (timezone.now() if self.is_open else None)
        return bool(ref and ref > self.resolution_due)


class TicketComment(OmniModel):
    """Append-only. `internal` comments are never shown to the requester (RG06)."""
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+")
    body = models.TextField()
    internal = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at"]
