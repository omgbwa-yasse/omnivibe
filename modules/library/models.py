"""Library (module 71): bibliographic records stored as MARC (MARC 21 or UNIMARC) with derived access
points, items (exemplaires) with barcode and shelf mark, patron categories with loan rules, patrons, loans,
renewals, holds, fines, OPAC and MARCXML import/export (Koha, PMB)."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money, unique_code


class Record(VModel):
    """Notice bibliographique. `marc` holds the full record: {"leader": str, "fields": [{"tag", "ind1", "ind2",
    "subfields": [[code, value], ...]} | {"tag", "value"}]}; the columns below are derived access points."""
    format = models.CharField(_("MARC format"), max_length=8, default="marc21",
                              choices=[("marc21", "MARC 21"), ("unimarc", "UNIMARC")])
    marc = models.JSONField(default=dict)
    title = models.CharField(_("title"), max_length=500, editable=False, db_index=True)
    author = models.CharField(_("main author"), max_length=255, blank=True, editable=False, db_index=True)
    isbn = models.CharField(max_length=20, blank=True, editable=False, db_index=True)
    publisher = models.CharField(max_length=255, blank=True, editable=False)
    year = models.CharField(max_length=10, blank=True, editable=False)
    subjects = models.CharField(max_length=1000, blank=True, editable=False)
    language = models.CharField(max_length=3, blank=True, editable=False)
    doc_type = models.CharField(_("document type"), max_length=20, default="book",
                                choices=[("book", _("Book")), ("serial", _("Serial")), ("av", _("Audiovisual")),
                                         ("map", _("Map")), ("thesis", _("Thesis")), ("ebook", _("E-book"))])
    source_id = models.CharField(_("identifier in the source system (001)"), max_length=60, blank=True)
    published = models.BooleanField(_("visible in the OPAC"), default=True)


class ItemType(VReference):
    loanable = models.BooleanField(default=True)
    loan_days = models.PositiveSmallIntegerField(_("loan period (days)"), default=21)

    class Meta(VReference.Meta):
        constraints = [unique_code("lib_itemtype")]


class Item(VModel):
    class Status(models.TextChoices):
        AVAILABLE = "available", _("On shelf")
        ON_LOAN = "on_loan", _("On loan")
        ON_HOLD = "on_hold", _("Held for a patron")
        REPAIR = "repair", _("In repair")
        LOST = "lost", _("Lost")
        WITHDRAWN = "withdrawn", _("Withdrawn (weeded)")

    FINAL = ("withdrawn",)
    record = models.ForeignKey(Record, on_delete=models.PROTECT, related_name="items")
    barcode = models.CharField(_("barcode"), max_length=40)
    call_number = models.CharField(_("shelf mark (cote)"), max_length=80, blank=True)
    item_type = models.ForeignKey(ItemType, on_delete=models.PROTECT, related_name="+")
    location = models.CharField(_("location / branch"), max_length=80, blank=True)
    price = money("price")
    acquired_on = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.AVAILABLE, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "barcode"], name="lib_item_barcode")]


class PatronCategory(VReference):
    max_loans = models.PositiveSmallIntegerField(_("maximum loans"), default=5)
    max_renewals = models.PositiveSmallIntegerField(_("renewals"), default=1)
    fine_per_day = money("fine per day late")
    max_fines = money("borrowing blocked above fines of")
    annual_fee = money("annual fee")

    class Meta(VReference.Meta):
        constraints = [unique_code("lib_patroncat")]


class Patron(VModel):
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    card_number = models.CharField(_("card number"), max_length=40)
    category = models.ForeignKey(PatronCategory, on_delete=models.PROTECT, related_name="+")
    expires_on = models.DateField(_("membership expires"))
    blocked = models.BooleanField(_("blocked"), default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "card_number"], name="lib_card")]


class Loan(VModel):
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="loans")
    patron = models.ForeignKey(Patron, on_delete=models.PROTECT, related_name="loans")
    issued_on = models.DateField()
    due_on = models.DateField()
    returned_on = models.DateField(null=True, blank=True)
    renewals = models.PositiveSmallIntegerField(default=0)
    fine = money("fine")


class Hold(VModel):
    class Status(models.TextChoices):
        WAITING = "waiting", _("Waiting")
        READY = "ready", _("Ready for pickup")
        FULFILLED = "fulfilled", _("Fulfilled")
        CANCELLED = "cancelled", _("Cancelled / expired")

    FINAL = ("fulfilled", "cancelled")
    record = models.ForeignKey(Record, on_delete=models.CASCADE, related_name="holds")
    patron = models.ForeignKey(Patron, on_delete=models.CASCADE, related_name="holds")
    item = models.ForeignKey(Item, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                             editable=False)
    ready_until = models.DateField(null=True, blank=True, editable=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.WAITING, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class Fine(VModel):
    patron = models.ForeignKey(Patron, on_delete=models.PROTECT, related_name="fines")
    loan = models.ForeignKey(Loan, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    reason = models.CharField(max_length=20, choices=[("late", _("Late return")), ("lost", _("Lost item")),
                                                      ("damage", _("Damage")), ("fee", _("Membership fee"))])
    amount = money("amount")
    paid = money("paid")
