"""Museum (module 72) — collections management after the Spectrum 5.1 primary procedures: object entry,
acquisition and accession (inventory number), location and movement, inventory, cataloguing, object
exit, loans in and out, condition checking, conservation, valuation and insurance, deaccession;
plus exhibitions. Export follows LIDO 1.1 (core elements)."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money, unique_code


class Location(VModel):
    """Storage or display location: building → room → unit (cabinet, shelf, showcase)."""
    code = models.CharField(_("code"), max_length=40)
    name = models.CharField(_("name"), max_length=150)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    kind = models.CharField(max_length=10, default="storage",
                            choices=[("storage", _("Storage")), ("display", _("Display")),
                                     ("external", _("Outside the museum"))])
    climate_controlled = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="mus_location_code")]


class ObjectName(VReference):
    """Object name / typology thesaurus (mask, sculpture, textile, manuscript…)."""
    class Meta(VReference.Meta):
        constraints = [unique_code("mus_objectname")]


class Entry(VModel):
    """Spectrum « Object entry »: anything that enters (gift offer, purchase, loan, enquiry, field collection)."""
    number = models.CharField(_("entry number"), max_length=40, blank=True, editable=False)
    depositor = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    date = models.DateField(_("entry date"))
    reason = models.CharField(_("reason"), max_length=12,
                              choices=[("acquisition", _("Proposed acquisition")), ("loan", _("Loan in")),
                                       ("enquiry", _("Enquiry / identification")), ("field", _("Field collection"))])
    description = models.TextField(_("summary description"))
    return_by = models.DateField(_("to return by"), null=True, blank=True)


class MuseumObject(VModel):
    class Status(models.TextChoices):
        ENTERED = "entered", _("Entered, not accessioned")
        ACCESSIONED = "accessioned", _("In the collection")
        ON_LOAN_OUT = "loaned_out", _("Lent out")
        BORROWED = "borrowed", _("Borrowed (loan in)")
        RETURNED = "returned", _("Returned to owner")
        DEACCESSIONED = "deaccessioned", _("Deaccessioned")

    FINAL = ("returned", "deaccessioned")
    inventory_number = models.CharField(_("inventory number"), max_length=40, blank=True, editable=False)
    entry = models.ForeignKey(Entry, null=True, blank=True, on_delete=models.PROTECT, related_name="entered_objects")
    object_name = models.ForeignKey(ObjectName, on_delete=models.PROTECT, related_name="+")
    title = models.CharField(_("title"), max_length=255)
    description = models.TextField(_("description"), blank=True)
    maker = models.CharField(_("maker / culture"), max_length=255, blank=True)
    production_date = models.CharField(_("date of production"), max_length=80, blank=True)
    production_place = models.CharField(_("place of production"), max_length=150, blank=True)
    materials = models.CharField(_("materials and techniques"), max_length=255, blank=True)
    dimensions = models.CharField(_("dimensions"), max_length=150, blank=True)
    acquisition_method = models.CharField(_("acquisition method"), max_length=12, blank=True,
                                          choices=[("gift", _("Gift")), ("purchase", _("Purchase")),
                                                   ("bequest", _("Bequest")), ("field", _("Field collection")),
                                                   ("transfer", _("Transfer")), ("restitution", _("Restitution"))])
    acquired_on = models.DateField(null=True, blank=True)
    acquisition_price = money("acquisition price")
    provenance = models.TextField(_("provenance (history of ownership)"), blank=True)
    legal_title_checked = models.BooleanField(_("legal title and export papers checked"), default=False)
    sensitive = models.BooleanField(_("sacred or sensitive object (restricted display)"), default=False)
    location = models.ForeignKey(Location, null=True, blank=True, on_delete=models.PROTECT, related_name="located_objects",
                                 editable=False)
    insured_value = money("insurance value")
    published = models.BooleanField(_("in the online catalogue"), default=False)
    status = models.CharField(max_length=14, choices=Status.choices, default=Status.ENTERED, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class Movement(VModel):
    """Spectrum « Location and movement control»: every change of place, with who and why."""
    obj = models.ForeignKey(MuseumObject, on_delete=models.CASCADE, related_name="movements")
    from_location = models.ForeignKey(Location, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    to_location = models.ForeignKey(Location, on_delete=models.PROTECT, related_name="+")
    moved_at = models.DateTimeField()
    reason = models.CharField(_("reason"), max_length=150)


class ConditionCheck(VModel):
    obj = models.ForeignKey(MuseumObject, on_delete=models.CASCADE, related_name="conditions")
    date = models.DateField()
    condition = models.CharField(max_length=10, choices=[("good", _("Good")), ("fair", _("Fair")),
                                                         ("poor", _("Poor")), ("critical", _("Critical"))])
    notes = models.TextField(blank=True)
    treatment_needed = models.BooleanField(default=False)


class Treatment(VModel):
    """Conservation treatment."""
    obj = models.ForeignKey(MuseumObject, on_delete=models.CASCADE, related_name="treatments")
    conservator = models.CharField(max_length=150)
    start = models.DateField()
    end = models.DateField(null=True, blank=True)
    description = models.TextField()
    cost = money("cost")


class Loan(VModel):
    """Loan out (to another institution) or loan in, with agreement, insurance and condition reports."""
    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        APPROVED = "approved", _("Approved")
        ACTIVE = "active", _("Objects travelling / on loan")
        RETURNED = "returned", _("Returned")
        REFUSED = "refused", _("Refused")

    FINAL = ("returned", "refused")
    number = models.CharField(max_length=40, blank=True, editable=False)
    direction = models.CharField(max_length=3, choices=[("out", _("Loan out")), ("in", _("Loan in"))])
    partner = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    purpose = models.CharField(_("purpose / exhibition"), max_length=255)
    start = models.DateField()
    end = models.DateField()
    objects_list = models.ManyToManyField(MuseumObject, related_name="loans")
    insurance_reference = models.CharField(_("insurance (nail to nail)"), max_length=100, blank=True)
    agreement_signed = models.BooleanField(default=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.REQUESTED, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class Exhibition(VModel):
    title = models.CharField(max_length=255)
    start = models.DateField()
    end = models.DateField()
    location = models.ForeignKey(Location, on_delete=models.PROTECT, related_name="+")
    objects_list = models.ManyToManyField(MuseumObject, blank=True, related_name="exhibitions")
    curator = models.CharField(max_length=150, blank=True)
