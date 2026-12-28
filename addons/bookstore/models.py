"""Bookstore and stationery add-on (on top of Retail sales): the book catalogue (ISBN, authors, publishers,
collections, genres, school levels) and the school supply lists, sold as a kit in one go."""

from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, unique_code


class Genre(VReference):
    class Meta(VReference.Meta):
        constraints = [unique_code("bookstore_genre")]


class SchoolLevel(VReference):
    """Class of the national school system (SIL, CP… Terminale; Form 1… Upper Sixth)."""

    class Meta(VReference.Meta):
        constraints = [unique_code("bookstore_level")]


class Publisher(VModel):
    name = models.CharField(_("name"), max_length=150)
    country = models.CharField(_("country"), max_length=2, blank=True)
    isbn_prefix = models.CharField(_("ISBN publisher prefix"), max_length=20, blank=True)
    supplier = models.ForeignKey(
        "omni_contacts.Contact",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("distributor / supplier"),
    )

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Author(VModel):
    name = models.CharField(_("name"), max_length=150)
    country = models.CharField(_("country"), max_length=2, blank=True)
    notes = models.TextField(_("biography"), blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Book(VModel):
    """Bibliographic record of a catalogue item: the price, stock and sales stay on the product (module 120)."""

    product = models.OneToOneField("omni_products.Product", on_delete=models.CASCADE, related_name="+")
    isbn = models.CharField(_("ISBN"), max_length=17, blank=True)
    title = models.CharField(_("title"), max_length=255)
    subtitle = models.CharField(_("subtitle"), max_length=255, blank=True)
    publisher = models.ForeignKey(Publisher, null=True, blank=True, on_delete=models.PROTECT, related_name="books")
    collection = models.CharField(_("collection"), max_length=120, blank=True)
    year = models.PositiveSmallIntegerField(_("publication year"), null=True, blank=True)
    edition = models.CharField(_("edition"), max_length=40, blank=True)
    language = models.CharField(_("language"), max_length=2, default="fr")
    pages = models.PositiveIntegerField(_("pages"), null=True, blank=True)
    genre = models.ForeignKey(Genre, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    level = models.ForeignKey(
        SchoolLevel, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("school level")
    )
    on_consignment = models.BooleanField(_("on sale or return (dépôt)"), default=False)

    class Meta:
        ordering = ["title"]
        constraints = [models.UniqueConstraint(fields=["entity", "isbn"], condition=~Q(isbn=""), name="bookstore_isbn")]

    def __str__(self) -> str:
        return self.title


class BookAuthor(VModel):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="authors")
    author = models.ForeignKey(Author, on_delete=models.PROTECT, related_name="books")
    role = models.CharField(
        _("role"),
        max_length=12,
        default="author",
        choices=[
            ("author", _("Author")),
            ("editor", _("Editor")),
            ("translator", _("Translator")),
            ("illustrator", _("Illustrator")),
        ],
    )

    class Meta:
        constraints = [models.UniqueConstraint(fields=["book", "author", "role"], name="bookstore_book_author")]


class SchoolList(VModel):
    """Supply list of a school and a class for a school year."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PUBLISHED = "published", _("Published")
        ARCHIVED = "archived", _("Archived")

    FINAL = ("archived",)
    school = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    level = models.ForeignKey(SchoolLevel, on_delete=models.PROTECT, related_name="+")
    school_year = models.CharField(_("school year"), max_length=9, help_text="2026-2027")
    notes = models.TextField(_("notes"), blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT, editable=False)

    class Meta:
        ordering = ["-school_year", "level__order"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "school", "level", "school_year"], name="bookstore_school_list")
        ]

    def __str__(self) -> str:
        return f"{self.school} — {self.level} ({self.school_year})"


class SchoolListItem(VModel):
    list = models.ForeignKey(SchoolList, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("omni_products.Product", on_delete=models.PROTECT, related_name="+")
    packaging = models.ForeignKey(
        "omni_sales_retail.Packaging", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    quantity = models.DecimalField(_("quantity"), max_digits=10, decimal_places=2, default=Decimal("1"))
    optional = models.BooleanField(_("optional"), default=False)
    note = models.CharField(_("note"), max_length=150, blank=True)

    class Meta:
        ordering = ["id"]
