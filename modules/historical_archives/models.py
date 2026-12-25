"""Historical archives (module 136): definitive archives on paper, film, optical, magnetic, electronic or
born-digital media — description (ISAD(G)), creators (ISAAR(CPF)), accessions and transfer slips, stores and
containers, carriers and digital objects, preservation, reading room, exhibition loans, carts and weeding
(docs/06-classes.md). Sub-domains SD01–SD14 of docs/01b-referentiel.md."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money

CONTACT = "omni_contacts.Contact"
MEASURE = {"max_digits": 10, "decimal_places": 2, "null": True, "blank": True}


def _user(verbose: str) -> models.ForeignKey:
    return models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                             related_name="+", verbose_name=_(verbose), editable=False)


def _code(name: str) -> list[models.UniqueConstraint]:
    return [models.UniqueConstraint(fields=["entity", "code"], name=f"ha_{name}_code")]


class Condition(models.TextChoices):
    GOOD = "good", _("Good")
    FAIR = "fair", _("Fair")
    POOR = "poor", _("Poor")
    CRITICAL = "critical", _("Critical")


# ── SD01 Reference lists ──────────────────────────────────────────────────────────────────────


class DescriptionLevel(VReference):
    """ISAD(G) 3.1.4 level of description: fonds, sub-fonds, series, sub-series, file, item."""

    rank = models.PositiveSmallIntegerField(_("rank"), default=1, help_text=_("1 = fonds; a child has a higher rank"))

    class Meta(VReference.Meta):
        constraints = _code("level")


class MediumType(VReference):
    """Carrier type (T1): paper, parchment, microfilm, CD, DVD, VHS, LTO, floppy, USB key, vinyl, file…"""

    class Family(models.TextChoices):
        PAPER = "paper", _("Paper and textile")
        PHOTO = "photo", _("Photographic and microforms")
        OPTICAL = "optical", _("Optical disc")
        MAGNETIC = "magnetic", _("Magnetic tape or disk")
        ELECTRONIC = "electronic", _("Electronic memory")
        MECHANICAL = "mechanical", _("Mechanical sound carrier")
        BORN_DIGITAL = "digital", _("Born-digital file")
        OBJECT = "object", _("Object")

    class Risk(models.TextChoices):
        LOW = "low", _("Low")
        MEDIUM = "medium", _("Medium")
        HIGH = "high", _("High")

    family = models.CharField(_("family"), max_length=10, choices=Family.choices, default=Family.PAPER)
    holds_data = models.BooleanField(_("holds data to extract"), default=False,
                                     help_text=_("CD, tape, floppy…: the content must be copied to digital storage"))
    lifespan_years = models.PositiveSmallIntegerField(_("estimated lifespan (years)"), null=True, blank=True)
    temperature_min = models.DecimalField(_("min temperature (°C)"), max_digits=4, decimal_places=1, null=True,
                                          blank=True)
    temperature_max = models.DecimalField(_("max temperature (°C)"), max_digits=4, decimal_places=1, null=True,
                                          blank=True)
    humidity_min = models.PositiveSmallIntegerField(_("min relative humidity (%)"), null=True, blank=True)
    humidity_max = models.PositiveSmallIntegerField(_("max relative humidity (%)"), null=True, blank=True)
    reader_required = models.CharField(_("playback equipment"), max_length=150, blank=True)
    reader_available = models.BooleanField(_("playback equipment available"), default=True)
    obsolescence_risk = models.CharField(_("obsolescence risk"), max_length=6, choices=Risk.choices,
                                         default=Risk.LOW)
    migration_target = models.CharField(_("migration target"), max_length=150, blank=True,
                                        help_text=_("Format or carrier the content is migrated to"))

    class Meta(VReference.Meta):
        constraints = _code("medium")


class AccessRule(VReference):
    """Access (communicability) period, from the national archives law (ISAD(G) 3.4.1)."""

    class Basis(models.TextChoices):
        END_DATE = "end", _("End date of the unit")
        BIRTH = "birth", _("Birth of the person concerned")
        DEATH = "death", _("Death of the person concerned")
        NONE = "none", _("Open at once")

    delay_years = models.PositiveSmallIntegerField(_("delay (years)"), default=0)
    basis = models.CharField(_("counted from"), max_length=5, choices=Basis.choices, default=Basis.END_DATE)
    legal_reference = models.CharField(_("legal reference"), max_length=200, blank=True)

    class Meta(VReference.Meta):
        constraints = _code("access")


class IndexTerm(VReference):
    """Thesaurus concept (ISO 25964 / SKOS): subject, place, person, corporate body, function, genre."""

    class Kind(models.TextChoices):
        SUBJECT = "subject", _("Subject")
        PLACE = "place", _("Place")
        PERSON = "person", _("Person")
        CORPORATE = "corporate", _("Corporate body")
        FUNCTION = "function", _("Function")
        GENRE = "genre", _("Genre / form")

    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.SUBJECT)
    broader = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="narrower",
                                verbose_name=_("broader term"))
    alt_labels = models.CharField(_("alternative labels"), max_length=300, blank=True,
                                  help_text=_("Separated by ;"))
    scope_note = models.TextField(_("scope note"), blank=True)
    uri = models.URLField(_("URI"), blank=True)

    class Meta(VReference.Meta):
        constraints = _code("term")


class ContainerType(VReference):
    """Box, folder, map drawer, CD case, tape can…: dimensions and shelf length it takes."""

    width_cm = models.DecimalField(_("width (cm)"), **MEASURE)
    depth_cm = models.DecimalField(_("depth (cm)"), **MEASURE)
    height_cm = models.DecimalField(_("height (cm)"), **MEASURE)
    linear_m = models.DecimalField(_("shelf length taken (m)"), max_digits=6, decimal_places=3, default=0.1)

    class Meta(VReference.Meta):
        constraints = _code("ctype")


class FileFormat(VReference):
    """File format registry (PRONOM PUID): preservation risk and preferred format."""

    puid = models.CharField(_("PRONOM identifier"), max_length=30, blank=True)
    mime_type = models.CharField(_("MIME type"), max_length=100, blank=True)
    extensions = models.CharField(_("extensions"), max_length=100, blank=True, help_text=_("Separated by ,"))
    preservation_risk = models.CharField(_("preservation risk"), max_length=6, choices=MediumType.Risk.choices,
                                         default=MediumType.Risk.LOW)
    is_preferred = models.BooleanField(_("preferred for preservation"), default=False)
    migrate_to = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                   verbose_name=_("migrate to"))

    class Meta(VReference.Meta):
        constraints = _code("format")


class ReaderCategory(VReference):
    """Researcher, student, genealogist, administration…: daily limit of requests."""

    daily_limit = models.PositiveSmallIntegerField(_("requests per day"), default=10)
    may_reproduce = models.BooleanField(_("may order reproductions"), default=True)

    class Meta(VReference.Meta):
        constraints = _code("readercat")


class TreatmentType(VReference):
    """Conservation treatment: dusting, deacidification, repair, rehousing, freezing, tape baking…"""

    class Meta(VReference.Meta):
        constraints = _code("treatment")


class ReproductionType(VReference):
    """Photocopy, scan, photograph, transcript, certified copy, digital file copy."""

    unit_price = money("unit price")

    class Meta(VReference.Meta):
        constraints = _code("repro")


# ── SD02 Creators (ISAAR(CPF)) ────────────────────────────────────────────────────────────────


class Creator(VModel):
    """Authority record of a creator of archives (ISAAR(CPF) 5.1–5.4)."""

    class Kind(models.TextChoices):
        CORPORATE = "corporate", _("Corporate body")
        PERSON = "person", _("Person")
        FAMILY = "family", _("Family")

    identifier = models.CharField(_("identifier"), max_length=40)
    kind = models.CharField(_("type of entity"), max_length=10, choices=Kind.choices, default=Kind.CORPORATE)
    name = models.CharField(_("authorized form of name"), max_length=255)
    other_names = models.CharField(_("other forms of name"), max_length=500, blank=True)
    dates_of_existence = models.CharField(_("dates of existence"), max_length=100, blank=True)
    history = models.TextField(_("history"), blank=True)
    places = models.CharField(_("places"), max_length=300, blank=True)
    legal_status = models.CharField(_("legal status"), max_length=150, blank=True)
    functions = models.TextField(_("functions, occupations and activities"), blank=True)
    mandates = models.TextField(_("mandates / sources of authority"), blank=True)
    internal_structure = models.TextField(_("internal structures / genealogy"), blank=True)
    contact = models.ForeignKey(CONTACT, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("contact"))
    sources = models.TextField(_("sources"), blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "identifier"], name="ha_creator_ident")]
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class CreatorRelation(VModel):
    """ISAAR(CPF) 5.3 relation between two creators."""

    class Kind(models.TextChoices):
        HIERARCHICAL = "hierarchical", _("Hierarchical")
        TEMPORAL = "temporal", _("Temporal (predecessor / successor)")
        FAMILY = "family", _("Family")
        ASSOCIATIVE = "associative", _("Associative")

    creator = models.ForeignKey(Creator, on_delete=models.CASCADE, related_name="relations",
                                verbose_name=_("creator"))
    related = models.ForeignKey(Creator, on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("related creator"))
    kind = models.CharField(_("category of relationship"), max_length=12, choices=Kind.choices)
    description = models.CharField(_("description"), max_length=255, blank=True)
    dates = models.CharField(_("dates of the relationship"), max_length=100, blank=True)


# ── SD03 Stores and containers (T3) ───────────────────────────────────────────────────────────


class Building(VReference):
    address = models.CharField(_("address"), max_length=255, blank=True)

    class Meta(VReference.Meta):
        constraints = _code("building")


class Room(VReference):
    class Kind(models.TextChoices):
        STORE = "store", _("Storage room")
        READING = "reading", _("Reading room")
        WORKSHOP = "workshop", _("Conservation workshop")
        QUARANTINE = "quarantine", _("Quarantine")
        DIGITAL = "digital", _("Server / digital vault")

    building = models.ForeignKey(Building, on_delete=models.PROTECT, related_name="rooms",
                                 verbose_name=_("building"))
    floor = models.CharField(_("floor"), max_length=20, blank=True)
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.STORE)
    temperature_target = models.DecimalField(_("target temperature (°C)"), max_digits=4, decimal_places=1,
                                             null=True, blank=True)
    humidity_target = models.PositiveSmallIntegerField(_("target relative humidity (%)"), null=True, blank=True)

    class Meta(VReference.Meta):
        constraints = _code("room")


class Shelf(VReference):
    """Shelving unit (range / bay / shelf), with its length in linear metres."""

    room = models.ForeignKey(Room, on_delete=models.PROTECT, related_name="shelves", verbose_name=_("room"))
    bays = models.PositiveSmallIntegerField(_("bays"), default=1)
    shelves_per_bay = models.PositiveSmallIntegerField(_("shelves per bay"), default=5)
    length_m = models.DecimalField(_("length (linear m)"), max_digits=8, decimal_places=2, default=0)

    class Meta(VReference.Meta):
        constraints = _code("shelf")


class Container(VModel):
    """Box, folder, map drawer or media case on a shelf; its code is the barcode label."""

    class Status(models.TextChoices):
        IN_PLACE = "in_place", _("In place")
        OUT = "out", _("Out (reading room, loan, workshop)")
        EMPTY = "empty", _("Empty")

    code = models.CharField(_("code"), max_length=40)
    barcode = models.CharField(_("barcode"), max_length=60, blank=True)
    container_type = models.ForeignKey(ContainerType, on_delete=models.PROTECT, related_name="+",
                                       verbose_name=_("container type"))
    shelf = models.ForeignKey(Shelf, null=True, blank=True, on_delete=models.PROTECT, related_name="containers",
                              verbose_name=_("shelf"))
    bay = models.PositiveSmallIntegerField(_("bay"), null=True, blank=True)
    level = models.PositiveSmallIntegerField(_("shelf level"), null=True, blank=True)
    position = models.PositiveSmallIntegerField(_("position"), null=True, blank=True)
    accession = models.ForeignKey("Accession", null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="containers", verbose_name=_("accession"))
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.IN_PLACE,
                              editable=False)

    class Meta:
        constraints = _code("container")
        ordering = ["code"]

    def __str__(self) -> str:
        return self.code


class EnvironmentReading(VModel):
    """Temperature and humidity reading of a room (data logger or manual)."""

    room = models.ForeignKey(Room, on_delete=models.PROTECT, related_name="readings", verbose_name=_("room"))
    measured_at = models.DateTimeField(_("measured at"))
    temperature = models.DecimalField(_("temperature (°C)"), max_digits=4, decimal_places=1)
    humidity = models.PositiveSmallIntegerField(_("relative humidity (%)"))
    out_of_range = models.BooleanField(_("out of range"), default=False, editable=False)

    class Meta:
        ordering = ["-measured_at"]


# ── SD04 Accessions and transfers (T4) ────────────────────────────────────────────────────────


class Accession(VModel):
    """Accession register entry: transfer, donation, deposit, purchase, bequest, exchange."""

    class Method(models.TextChoices):
        TRANSFER = "transfer", _("Transfer (versement)")
        DONATION = "donation", _("Donation")
        DEPOSIT = "deposit", _("Deposit (dépôt révocable)")
        PURCHASE = "purchase", _("Purchase")
        BEQUEST = "bequest", _("Bequest")
        EXCHANGE = "exchange", _("Exchange")
        RECOVERY = "recovery", _("Recovery (revendication)")

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        RECEIVED = "received", _("Received")
        PROCESSED = "processed", _("Processed")
        REFUSED = "refused", _("Refused")

    FINAL = ("processed", "refused")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    method = models.CharField(_("method of acquisition"), max_length=9, choices=Method.choices,
                              default=Method.TRANSFER)
    date = models.DateField(_("date of entry"))
    source = models.ForeignKey(CONTACT, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                               verbose_name=_("source (donor, depositor, service)"))
    creator = models.ForeignKey(Creator, null=True, blank=True, on_delete=models.PROTECT, related_name="accessions",
                                verbose_name=_("creator"))
    title = models.CharField(_("title"), max_length=255)
    description = models.TextField(_("summary of contents"), blank=True)
    date_range = models.CharField(_("dates"), max_length=60, blank=True)
    extent_linear_m = models.DecimalField(_("extent (linear m)"), max_digits=8, decimal_places=2, default=0)
    extent_items = models.PositiveIntegerField(_("extent (items)"), default=0)
    extent_mb = models.DecimalField(_("digital extent (MB)"), max_digits=14, decimal_places=2, default=0)
    agreement_signed = models.BooleanField(_("agreement / deed signed"), default=False)
    conditions = models.TextField(_("conditions set by the source"), blank=True)
    deposit_until = models.DateField(_("deposit until"), null=True, blank=True)
    price = money("price")
    status = models.CharField(_("status"), max_length=9, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)
    received_at = models.DateTimeField(_("received at"), null=True, blank=True, editable=False)
    processed_at = models.DateTimeField(_("processed at"), null=True, blank=True, editable=False)

    class Meta:
        ordering = ["-date", "-id"]


class TransferSlip(VModel):
    """Transfer slip (bordereau de versement): proposed by a service, received, checked, accepted, integrated."""

    class Source(models.TextChoices):
        MANUAL = "manual", _("Entered by hand")
        RECORDS = "records", _("Current archives (module 14)")
        IMPORT = "import", _("Imported file")

    class Status(models.TextChoices):
        PROPOSED = "proposed", _("Proposed")
        RECEIVED = "received", _("Received")
        CHECKED = "checked", _("Checked")
        ACCEPTED = "accepted", _("Accepted")
        INTEGRATED = "integrated", _("Integrated")
        REFUSED = "refused", _("Refused")

    FINAL = ("integrated", "refused")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    source = models.CharField(_("origin"), max_length=8, choices=Source.choices, default=Source.MANUAL)
    service = models.CharField(_("transferring service"), max_length=150)
    creator = models.ForeignKey(Creator, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("creator"))
    accession = models.ForeignKey(Accession, null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="slips", verbose_name=_("accession"))
    parent_unit = models.ForeignKey("DescriptionUnit", null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="+", verbose_name=_("integrate under"))
    proposed_on = models.DateField(_("proposed on"))
    notes = models.TextField(_("notes"), blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PROPOSED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)
    received_at = models.DateTimeField(_("received at"), null=True, blank=True, editable=False)
    received_by = _user("received by")
    checked_at = models.DateTimeField(_("checked at"), null=True, blank=True, editable=False)
    checked_by = _user("checked by")
    accepted_at = models.DateTimeField(_("accepted at"), null=True, blank=True, editable=False)
    accepted_by = _user("accepted by")
    integrated_at = models.DateTimeField(_("integrated at"), null=True, blank=True, editable=False)
    integrated_by = _user("integrated by")

    class Meta:
        ordering = ["-proposed_on", "-id"]


class TransferLine(VModel):
    """One line of a transfer slip: a file or a box, physical or digital, with its fixity proof."""

    class Check(models.TextChoices):
        PENDING = "pending", _("To check")
        OK = "ok", _("Conform")
        MISMATCH = "mismatch", _("Checksum differs")
        MISSING = "missing", _("Missing")

    slip = models.ForeignKey(TransferSlip, on_delete=models.CASCADE, related_name="lines", verbose_name=_("slip"))
    title = models.CharField(_("title"), max_length=255)
    date_range = models.CharField(_("dates"), max_length=60, blank=True)
    date_end = models.DateField(_("end date"), null=True, blank=True)
    medium_type = models.ForeignKey(MediumType, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                    verbose_name=_("carrier"))
    quantity = models.PositiveIntegerField(_("quantity"), default=1)
    box_ref = models.CharField(_("box reference"), max_length=60, blank=True)
    source_document = models.CharField(_("record in module 14"), max_length=64, blank=True, editable=False)
    filename = models.CharField(_("file name"), max_length=255, blank=True, editable=False)
    mime_type = models.CharField(_("MIME type"), max_length=100, blank=True, editable=False)
    size = models.PositiveBigIntegerField(_("size (bytes)"), null=True, blank=True, editable=False)
    expected_sha256 = models.CharField(_("expected SHA-256"), max_length=64, blank=True, editable=False)
    received_sha256 = models.CharField(_("received SHA-256"), max_length=64, blank=True, editable=False)
    storage_ref = models.CharField(max_length=500, blank=True, editable=False)
    provider = models.CharField(max_length=30, blank=True, editable=False)
    fixity = models.CharField(_("fixity check"), max_length=8, choices=Check.choices, default=Check.PENDING,
                              editable=False)
    unit = models.ForeignKey("DescriptionUnit", null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                             editable=False, verbose_name=_("unit created"))


# ── SD05 Description (ISAD(G)) ────────────────────────────────────────────────────────────────


class DescriptionUnit(VModel):
    """Unit of description, any level (fonds → item); the 26 ISAD(G) elements (docs/01b §1)."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        VALIDATED = "validated", _("Validated")
        PUBLISHED = "published", _("Published")
        WITHDRAWN = "withdrawn", _("Withdrawn")

    # 3.1 Identity
    reference_code = models.CharField(_("reference code"), max_length=80)
    title = models.CharField(_("title"), max_length=500)
    date_text = models.CharField(_("dates"), max_length=100, blank=True)
    date_start = models.DateField(_("start date"), null=True, blank=True)
    date_end = models.DateField(_("end date"), null=True, blank=True)
    level = models.ForeignKey(DescriptionLevel, on_delete=models.PROTECT, related_name="+",
                              verbose_name=_("level of description"))
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children",
                               verbose_name=_("parent unit"))
    extent = models.CharField(_("extent and medium"), max_length=255, blank=True)
    extent_linear_m = models.DecimalField(_("extent (linear m)"), max_digits=8, decimal_places=2, default=0)
    # 3.2 Context
    creator = models.ForeignKey(Creator, null=True, blank=True, on_delete=models.PROTECT, related_name="units",
                                verbose_name=_("name of creator"))
    admin_history = models.TextField(_("administrative / biographical history"), blank=True)
    archival_history = models.TextField(_("archival history"), blank=True)
    accession = models.ForeignKey(Accession, null=True, blank=True, on_delete=models.PROTECT, related_name="units",
                                  verbose_name=_("immediate source of acquisition"))
    # 3.3 Content and structure
    scope_content = models.TextField(_("scope and content"), blank=True)
    appraisal = models.TextField(_("appraisal, destruction and scheduling"), blank=True)
    accruals = models.TextField(_("accruals"), blank=True)
    arrangement = models.TextField(_("system of arrangement"), blank=True)
    # 3.4 Conditions of access and use
    access_rule = models.ForeignKey(AccessRule, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                    verbose_name=_("conditions governing access"))
    access_note = models.TextField(_("access note"), blank=True)
    open_on = models.DateField(_("open to the public on"), null=True, blank=True, editable=False)
    reference_date = models.DateField(_("birth or death date for the access delay"), null=True, blank=True)
    reproduction_conditions = models.TextField(_("conditions governing reproduction"), blank=True)
    language = models.CharField(_("language / scripts"), max_length=100, blank=True)
    physical_characteristics = models.TextField(_("physical characteristics and technical requirements"),
                                                blank=True)
    finding_aids = models.TextField(_("finding aids"), blank=True)
    # 3.5 Allied materials
    originals_location = models.TextField(_("existence and location of originals"), blank=True)
    copies_location = models.TextField(_("existence and location of copies"), blank=True)
    related_units = models.TextField(_("related units of description"), blank=True)
    publication_note = models.TextField(_("publication note"), blank=True)
    # 3.6 / 3.7 Notes and control
    note = models.TextField(_("note"), blank=True)
    archivist_note = models.TextField(_("archivist's note"), blank=True)
    rules = models.CharField(_("rules or conventions"), max_length=150, blank=True, default="ISAD(G) 2e éd.")
    description_date = models.DateField(_("date of description"), null=True, blank=True)
    personal_data = models.BooleanField(_("contains personal data"), default=False)
    container = models.ForeignKey(Container, null=True, blank=True, on_delete=models.PROTECT, related_name="units",
                                  verbose_name=_("container"))
    order = models.PositiveIntegerField(_("order"), default=0)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "reference_code"], name="ha_unit_ref")]
        ordering = ["reference_code"]
        indexes = [models.Index(fields=["entity", "parent"]), models.Index(fields=["entity", "status"])]

    def __str__(self) -> str:
        return f"{self.reference_code} {self.title}"


class UnitIndex(VModel):
    """Access point of a unit (ISAD(G) 3.1 / EAD controlaccess)."""

    unit = models.ForeignKey(DescriptionUnit, on_delete=models.CASCADE, related_name="index_entries",
                             verbose_name=_("unit"))
    term = models.ForeignKey(IndexTerm, on_delete=models.PROTECT, related_name="+", verbose_name=_("term"))

    class Meta:
        constraints = [models.UniqueConstraint(fields=["unit", "term"], name="ha_unit_term")]


# ── SD06 Carriers and digital objects ─────────────────────────────────────────────────────────


class Carrier(VModel):
    """Physical carrier of a unit: a register, a microfilm reel, a CD, a VHS, a floppy… (T3, T4).

    A carrier that holds data (medium_type.holds_data) must be extracted to a digital object (RG13)."""

    class Extraction(models.TextChoices):
        NOT_APPLICABLE = "na", _("Not applicable")
        TO_DO = "todo", _("To extract")
        DONE = "done", _("Extracted")
        FAILED = "failed", _("Failed, to retry")
        UNREADABLE = "unreadable", _("Unreadable")

    class Location(models.TextChoices):
        IN_PLACE = "in_place", _("In place")
        READING = "reading", _("In the reading room")
        WORKSHOP = "workshop", _("At the workshop")
        LOAN = "loan", _("On loan")
        MISSING = "missing", _("Missing")

    unit = models.ForeignKey(DescriptionUnit, on_delete=models.PROTECT, related_name="carriers",
                             verbose_name=_("unit"))
    medium_type = models.ForeignKey(MediumType, on_delete=models.PROTECT, related_name="+",
                                    verbose_name=_("carrier type"))
    label = models.CharField(_("label"), max_length=200, blank=True)
    barcode = models.CharField(_("barcode"), max_length=60, blank=True)
    quantity = models.PositiveIntegerField(_("quantity"), default=1)
    container = models.ForeignKey(Container, null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="carriers", verbose_name=_("container"))
    is_original = models.BooleanField(_("original"), default=True)
    made_year = models.PositiveSmallIntegerField(_("year of manufacture or recording"), null=True, blank=True)
    brand = models.CharField(_("brand / reference"), max_length=100, blank=True)
    capacity = models.CharField(_("capacity / duration"), max_length=60, blank=True)
    condition = models.CharField(_("condition"), max_length=8, choices=Condition.choices, default=Condition.GOOD)
    extraction = models.CharField(_("extraction"), max_length=10, choices=Extraction.choices,
                                  default=Extraction.NOT_APPLICABLE, editable=False)
    extracted_at = models.DateTimeField(_("extracted at"), null=True, blank=True, editable=False)
    location_status = models.CharField(_("whereabouts"), max_length=8, choices=Location.choices,
                                       default=Location.IN_PLACE, editable=False)

    class Meta:
        ordering = ["unit_id", "id"]


class DigitalObject(VModel):
    """File held in digital storage: born digital, transferred, extracted from a carrier or digitized (T12)."""

    class Origin(models.TextChoices):
        BORN_DIGITAL = "born", _("Born digital")
        TRANSFER = "transfer", _("Transferred from module 14")
        EXTRACTION = "extraction", _("Extracted from a carrier")
        DIGITIZATION = "digitization", _("Digitization")
        MIGRATION = "migration", _("Format migration")

    class Role(models.TextChoices):
        MASTER = "master", _("Preservation master")
        ACCESS = "access", _("Access copy")

    unit = models.ForeignKey(DescriptionUnit, on_delete=models.PROTECT, related_name="digital_objects",
                             verbose_name=_("unit"))
    carrier = models.ForeignKey(Carrier, null=True, blank=True, on_delete=models.PROTECT,
                                related_name="digital_objects", verbose_name=_("extracted from"))
    derived_from = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                     verbose_name=_("derived from"))
    origin = models.CharField(_("origin"), max_length=12, choices=Origin.choices, default=Origin.BORN_DIGITAL)
    role = models.CharField(_("role"), max_length=6, choices=Role.choices, default=Role.MASTER)
    filename = models.CharField(_("file name"), max_length=255)
    mime_type = models.CharField(_("MIME type"), max_length=100, blank=True)
    file_format = models.ForeignKey(FileFormat, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                    verbose_name=_("format"))
    size = models.PositiveBigIntegerField(_("size (bytes)"), default=0)
    sha256 = models.CharField(_("SHA-256"), max_length=64)
    provider = models.CharField(_("storage"), max_length=30, default="local", editable=False)
    storage_ref = models.CharField(max_length=500, blank=True, editable=False)
    fixity_checked_at = models.DateTimeField(_("last fixity check"), null=True, blank=True, editable=False)
    fixity_ok = models.BooleanField(_("fixity verified"), null=True, editable=False)
    views = models.PositiveIntegerField(_("consultations"), default=0, editable=False)

    class Meta:
        ordering = ["unit_id", "filename"]
        indexes = [models.Index(fields=["entity", "sha256"])]

    def __str__(self) -> str:
        return self.filename


class FixityCheck(VModel):
    """Result of one fixity check (recomputed checksum against the recorded one)."""

    digital_object = models.ForeignKey(DigitalObject, on_delete=models.CASCADE, related_name="fixity_checks",
                                       verbose_name=_("digital object"))
    checked_at = models.DateTimeField(_("checked at"))
    ok = models.BooleanField(_("conform"))
    found_sha256 = models.CharField(_("SHA-256 found"), max_length=64, blank=True)
    message = models.CharField(_("message"), max_length=255, blank=True)

    class Meta:
        ordering = ["-checked_at"]


class PreservationAction(VModel):
    """Preservation action: migrate a file or a carrier's content to a sustainable format."""

    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        DONE = "done", _("Done")
        FAILED = "failed", _("Failed")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("done", "cancelled")
    source = models.ForeignKey(DigitalObject, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                               verbose_name=_("source file"))
    carrier = models.ForeignKey(Carrier, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("source carrier"))
    target_format = models.ForeignKey(FileFormat, null=True, blank=True, on_delete=models.PROTECT,
                                      related_name="+", verbose_name=_("target format"))
    planned_on = models.DateField(_("planned on"))
    tool = models.CharField(_("tool / equipment"), max_length=150, blank=True)
    result = models.ForeignKey(DigitalObject, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                               editable=False, verbose_name=_("resulting file"))
    status = models.CharField(_("status"), max_length=9, choices=Status.choices, default=Status.PLANNED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)
    done_at = models.DateTimeField(_("done at"), null=True, blank=True, editable=False)


# ── SD07 Conservation ─────────────────────────────────────────────────────────────────────────


class ConditionReport(VModel):
    """Condition survey of a carrier: damage, priority and recommended treatment."""

    class Priority(models.TextChoices):
        LOW = "low", _("Low")
        MEDIUM = "medium", _("Medium")
        URGENT = "urgent", _("Urgent")

    carrier = models.ForeignKey(Carrier, on_delete=models.PROTECT, related_name="condition_reports",
                                verbose_name=_("carrier"))
    date = models.DateField(_("date"))
    condition = models.CharField(_("condition"), max_length=8, choices=Condition.choices)
    damage = models.CharField(_("damage observed"), max_length=300, blank=True,
                              help_text=_("Mould, insects, tears, acidity, vinegar syndrome, delamination, "
                                          "binder hydrolysis (sticky shed), scratches, oxidation…"))
    priority = models.CharField(_("priority"), max_length=6, choices=Priority.choices, default=Priority.LOW)
    recommendation = models.TextField(_("recommended treatment"), blank=True)
    surveyor = models.CharField(_("surveyor"), max_length=150, blank=True)

    class Meta:
        ordering = ["-date"]


class Treatment(VModel):
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        IN_PROGRESS = "in_progress", _("In progress")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("done", "cancelled")
    carrier = models.ForeignKey(Carrier, on_delete=models.PROTECT, related_name="treatments",
                                verbose_name=_("carrier"))
    treatment_type = models.ForeignKey(TreatmentType, on_delete=models.PROTECT, related_name="+",
                                       verbose_name=_("treatment"))
    report = models.ForeignKey(ConditionReport, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                               verbose_name=_("condition report"))
    conservator = models.CharField(_("conservator"), max_length=150, blank=True)
    start = models.DateField(_("start"), null=True, blank=True)
    end = models.DateField(_("end"), null=True, blank=True)
    description = models.TextField(_("description of the treatment"), blank=True)
    cost = money("cost")
    condition_after = models.CharField(_("condition after"), max_length=8, choices=Condition.choices, blank=True)
    status = models.CharField(_("status"), max_length=11, choices=Status.choices, default=Status.PLANNED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)


# ── SD08 Reading room (T4) ────────────────────────────────────────────────────────────────────


class Reader(VModel):
    """Reader card: identity checked, category, validity."""

    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        SUSPENDED = "suspended", _("Suspended")

    card_number = models.CharField(_("card number"), max_length=40, blank=True, editable=False)
    contact = models.ForeignKey(CONTACT, on_delete=models.PROTECT, related_name="+", verbose_name=_("person"))
    category = models.ForeignKey(ReaderCategory, on_delete=models.PROTECT, related_name="+",
                                 verbose_name=_("category"))
    id_document = models.CharField(_("identity document checked"), max_length=100, blank=True)
    research_topic = models.CharField(_("research topic"), max_length=255, blank=True)
    valid_until = models.DateField(_("valid until"))
    rules_accepted = models.BooleanField(_("reading room rules accepted"), default=False)
    status = models.CharField(_("status"), max_length=9, choices=Status.choices, default=Status.ACTIVE,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class ReadingRequest(VModel):
    """Request to consult a unit in the reading room (communication), with derogation when not yet open."""

    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        APPROVED = "approved", _("Approved")
        DELIVERED = "delivered", _("Delivered to the reader")
        RETURNED = "returned", _("Returned")
        REFUSED = "refused", _("Refused")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("returned", "refused", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    reader = models.ForeignKey(Reader, on_delete=models.PROTECT, related_name="requests", verbose_name=_("reader"))
    unit = models.ForeignKey(DescriptionUnit, on_delete=models.PROTECT, related_name="requests",
                             verbose_name=_("unit"))
    carrier = models.ForeignKey(Carrier, null=True, blank=True, on_delete=models.PROTECT, related_name="requests",
                                verbose_name=_("carrier"))
    wanted_on = models.DateField(_("wanted on"))
    surrogate_only = models.BooleanField(_("copy only (original too fragile)"), default=False, editable=False)
    derogation = models.BooleanField(_("access by derogation"), default=False)
    derogation_ref = models.CharField(_("derogation reference"), max_length=100, blank=True)
    status = models.CharField(_("status"), max_length=9, choices=Status.choices, default=Status.REQUESTED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)
    approved_by = _user("approved by")
    delivered_at = models.DateTimeField(_("delivered at"), null=True, blank=True, editable=False)
    due_back = models.DateTimeField(_("due back"), null=True, blank=True, editable=False)
    returned_at = models.DateTimeField(_("returned at"), null=True, blank=True, editable=False)

    class Meta:
        ordering = ["-wanted_on", "-id"]


class ReproductionOrder(VModel):
    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        DONE = "done", _("Delivered")
        REFUSED = "refused", _("Refused")

    FINAL = ("done", "refused")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    reader = models.ForeignKey(Reader, on_delete=models.PROTECT, related_name="reproductions",
                               verbose_name=_("reader"))
    unit = models.ForeignKey(DescriptionUnit, on_delete=models.PROTECT, related_name="+", verbose_name=_("unit"))
    reproduction_type = models.ForeignKey(ReproductionType, on_delete=models.PROTECT, related_name="+",
                                          verbose_name=_("type"))
    pages = models.PositiveIntegerField(_("pages / views"), default=1)
    purpose = models.CharField(_("purpose"), max_length=200, blank=True)
    amount = money("amount")
    status = models.CharField(_("status"), max_length=9, choices=Status.choices, default=Status.REQUESTED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)


# ── SD09 Exhibition loans (T4) ────────────────────────────────────────────────────────────────


class ExhibitionLoan(VModel):
    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        APPROVED = "approved", _("Approved")
        OUT = "out", _("Out")
        RETURNED = "returned", _("Returned")
        REFUSED = "refused", _("Refused")

    FINAL = ("returned", "refused")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    borrower = models.ForeignKey(CONTACT, on_delete=models.PROTECT, related_name="+", verbose_name=_("borrower"))
    purpose = models.CharField(_("exhibition / purpose"), max_length=255)
    start = models.DateField(_("start"))
    end = models.DateField(_("end"))
    insured_value = money("insured value (nail to nail)")
    agreement_signed = models.BooleanField(_("loan agreement signed"), default=False)
    status = models.CharField(_("status"), max_length=9, choices=Status.choices, default=Status.REQUESTED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class LoanItem(VModel):
    loan = models.ForeignKey(ExhibitionLoan, on_delete=models.CASCADE, related_name="items", verbose_name=_("loan"))
    carrier = models.ForeignKey(Carrier, on_delete=models.PROTECT, related_name="+", verbose_name=_("carrier"))
    condition_out = models.CharField(_("condition when lent"), max_length=8, choices=Condition.choices, blank=True)
    condition_back = models.CharField(_("condition on return"), max_length=8, choices=Condition.choices, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["loan", "carrier"], name="ha_loan_carrier")]


# ── SD10 Carts (T5) and weeding ───────────────────────────────────────────────────────────────


class Cart(VModel):
    """Selection of units, carriers and containers for grouped actions (move, labels, export, request)."""

    name = models.CharField(_("name"), max_length=150)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                              related_name="+", verbose_name=_("owner"))
    is_public = models.BooleanField(_("shared"), default=False)

    def __str__(self) -> str:
        return self.name


class CartEntry(VModel):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="entries", verbose_name=_("cart"))
    unit = models.ForeignKey(DescriptionUnit, null=True, blank=True, on_delete=models.CASCADE, related_name="+",
                             verbose_name=_("unit"))
    carrier = models.ForeignKey(Carrier, null=True, blank=True, on_delete=models.CASCADE, related_name="+",
                                verbose_name=_("carrier"))
    container = models.ForeignKey(Container, null=True, blank=True, on_delete=models.CASCADE, related_name="+",
                                  verbose_name=_("container"))


class Weeding(VModel):
    """Weeding proposal (tri / élimination) inside an accession: duplicates, non-archival material. Needs a visa."""

    class Status(models.TextChoices):
        PROPOSED = "proposed", _("Proposed")
        APPROVED = "approved", _("Approved (visa)")
        DONE = "done", _("Destroyed")
        REJECTED = "rejected", _("Rejected")

    FINAL = ("done", "rejected")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    accession = models.ForeignKey(Accession, on_delete=models.PROTECT, related_name="weedings",
                                  verbose_name=_("accession"))
    description = models.TextField(_("material to eliminate"))
    extent_linear_m = models.DecimalField(_("extent (linear m)"), max_digits=8, decimal_places=2, default=0)
    justification = models.TextField(_("justification"))
    visa_authority = models.CharField(_("visa authority"), max_length=150, blank=True)
    visa_reference = models.CharField(_("visa reference"), max_length=100, blank=True)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.PROPOSED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)
    done_at = models.DateTimeField(_("destroyed at"), null=True, blank=True, editable=False)
