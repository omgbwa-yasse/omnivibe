"""Structure organisationnelle (section 13) et base des objets cloisonnés par entité."""
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .middleware import current_entity


class Organisation(models.Model):
    class TwoFactorPolicy(models.TextChoices):
        OPTIONAL = "optional", _("Optional")
        ADMINS = "admins", _("Required for administrators")
        EVERYONE = "everyone", _("Required for everyone")

    name = models.CharField(max_length=200)
    two_factor_policy = models.CharField(_("two-factor authentication"), max_length=10,
                                         choices=TwoFactorPolicy.choices, default=TwoFactorPolicy.OPTIONAL)

    def __str__(self):
        return self.name


class Entity(models.Model):
    """Filiale, agence, établissement. Porte son pack pays et ses modules activés."""
    organisation = models.ForeignKey(Organisation, on_delete=models.PROTECT, related_name="entities")
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20, blank=True, help_text="Short code used in numbers ({ENTITY}); id if blank")
    country = models.CharField(max_length=2, help_text="ISO 3166-1 alpha-2")
    currency = models.CharField(max_length=3, help_text="ISO 4217")
    country_pack = models.CharField(max_length=50, blank=True)
    enabled_modules = models.JSONField(default=list, blank=True)

    def __str__(self):
        return self.name


class Unit(models.Model):
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="units")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20, blank=True, help_text="Short code used in numbers ({UNIT})")
    is_active = models.BooleanField(default=True, help_text="Archived units keep their history (module 1, RG03)")

    def __str__(self):
        return self.name


class Position(models.Model):
    """Poste : c'est lui qui porte les droits, pas la personne."""
    unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name="positions")
    title = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title


class Assignment(models.Model):
    """Affectation datée d'une personne à un poste ; les droits tombent à `ends_on`."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="assignments")
    position = models.ForeignKey(Position, on_delete=models.CASCADE, related_name="assignments")
    starts_on = models.DateField(default=timezone.localdate)
    ends_on = models.DateField(null=True, blank=True)
    class Kind(models.TextChoices):
        REGULAR = "regular", _("Regular")
        INTERIM = "interim", _("Interim")

    delegated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                     on_delete=models.SET_NULL, related_name="+")
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.REGULAR)
    note = models.CharField(max_length=300, blank=True)

    def __str__(self):
        return f"{self.user} → {self.position} ({self.starts_on}…{self.ends_on or ''})"

    def is_active(self, on=None):
        on = on or timezone.localdate()
        return self.starts_on <= on and (self.ends_on is None or on <= self.ends_on)


class EntityScopedQuerySet(models.QuerySet):
    def for_current_entity(self):
        eid = current_entity.get()
        return self.filter(entity_id=eid) if eid else self.none()


class EntityScopedModel(models.Model):
    """Base de tout objet métier : cloisonné par entité par défaut."""
    entity = models.ForeignKey(Entity, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = EntityScopedQuerySet.as_manager()

    class Meta:
        abstract = True


class OmniModel(EntityScopedModel):
    """Base of module objects (omni-module-builder): UUID key, entity isolation, authors.

    `created_by` / `updated_by` are set by the module services, never by the API client.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT,
                                   related_name="+", editable=False)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT,
                                   related_name="+", editable=False)

    class Meta:
        abstract = True


class Grant(models.Model):
    """A right (spec §13): who (position or user) × what (permission) × where (scope) × when.

    - Position grants apply inside the position's entity; scope "unit" narrows them to the
      position's unit (e.g. a head of unit sees only mail assigned to that unit).
    - User grants (ad hoc assignment) name their entity explicitly.
    - `deny` always wins over any allow (explicit prohibition).
    """
    class Scope(models.TextChoices):
        ENTITY = "entity", _("Whole entity")
        UNIT = "unit", _("Own unit")

    position = models.ForeignKey(Position, null=True, blank=True, on_delete=models.CASCADE,
                                 related_name="grants")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE,
                             related_name="omni_grants")
    entity = models.ForeignKey(Entity, null=True, blank=True, on_delete=models.CASCADE,
                               help_text=_("Required for user grants; position grants use the position's entity."))
    permission = models.CharField(max_length=100, help_text="module.action, e.g. correspondence.assign_mail")
    scope = models.CharField(max_length=10, choices=Scope.choices, default=Scope.ENTITY)
    deny = models.BooleanField(default=False)
    valid_from = models.DateField(null=True, blank=True)
    valid_until = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(models.Q(position__isnull=False, user__isnull=True)
                           | models.Q(position__isnull=True, user__isnull=False, entity__isnull=False)),
                name="grant_position_xor_user_with_entity"),
        ]
        indexes = [models.Index(fields=["permission"])]

    def __str__(self):
        who = self.position or self.user
        return f"{'DENY ' if self.deny else ''}{self.permission} → {who} ({self.scope})"


class AppendOnly(Exception):
    """The audit journal is append-only (module 6, RG01)."""


class AuditLogQuerySet(models.QuerySet):
    def delete(self):
        raise AppendOnly("Audit lines cannot be deleted; use modules.audit.services.purge.")

    def update(self, **kwargs):
        raise AppendOnly("Audit lines cannot be changed.")

    def _purge(self) -> int:
        """Retention purge only (module 6, A04)."""
        return models.QuerySet.delete(self)[0]


class AuditLog(models.Model):
    """Action journal (module 6): every write in a module service adds one line. Append-only."""
    at = models.DateTimeField(auto_now_add=True, db_index=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+")
    entity = models.ForeignKey(Entity, null=True, on_delete=models.PROTECT, related_name="+")
    action = models.CharField(max_length=100)           # e.g. mail.assigned
    object_type = models.CharField(max_length=100)      # e.g. correspondence.mail
    object_id = models.CharField(max_length=64, db_index=True)
    data = models.JSONField(default=dict, blank=True)

    objects = AuditLogQuerySet.as_manager()

    class Meta:
        ordering = ["-at", "-id"]
        indexes = [models.Index(fields=["object_type", "object_id"])]

    def __str__(self):
        return f"{self.at:%Y-%m-%d %H:%M} {self.action} {self.object_type}:{self.object_id}"

    def save(self, *args, **kwargs):
        if self.pk is not None and not self._state.adding:
            raise AppendOnly("Audit lines cannot be changed.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise AppendOnly("Audit lines cannot be deleted.")


class SettingValue(models.Model):
    """A module parameter set at one level of the cascade (omni-module-builder §3.1).

    Resolution: user → unit → entity → organisation → module default; the closest value wins,
    unless a higher level marked it `imposed`. Read through `omni.core.settings.get_setting` only.
    """
    class Level(models.TextChoices):
        ORGANISATION = "organisation", _("Organisation")
        ENTITY = "entity", _("Entity")
        UNIT = "unit", _("Unit")
        USER = "user", _("User")

    module = models.CharField(max_length=60)
    key = models.CharField(max_length=100)
    level = models.CharField(max_length=12, choices=Level.choices)
    target_id = models.PositiveBigIntegerField()
    entity = models.ForeignKey(Entity, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    value = models.JSONField()
    imposed = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["module", "key", "level", "target_id"],
                                               name="uniq_setting_value")]
        indexes = [models.Index(fields=["module", "key"])]

    def __str__(self):
        return f"{self.module}.{self.key}@{self.level}:{self.target_id}={self.value!r}"


class SequenceCounter(models.Model):
    """Last number of a sequence per entity and period; locked with select_for_update (no gap, no duplicate)."""
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    name = models.CharField(max_length=100)          # e.g. correspondence.incoming
    period = models.CharField(max_length=10, blank=True)   # "2026", "2026-11" or "" (never reset)
    last = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "name", "period"], name="uniq_sequence_counter")]

    def __str__(self):
        return f"{self.entity_id} {self.name} {self.period}: {self.last}"


class ReferenceModel(OmniModel):
    """Reference list of the HR family (T1/T11/T6): code unique in the entity, name, order, system rows delivered
    by the pack, deactivated instead of deleted once used. Shared by HR, payroll, attendance, shifts, OHS,
    recruitment and training (once 7 copies); listed in Settings -> Value domains."""
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=150)
    is_system = models.BooleanField(_("delivered by the pack"), default=False, editable=False)
    is_active = models.BooleanField(_("active"), default=True)
    order = models.PositiveSmallIntegerField(_("order"), default=0)

    class Meta:
        abstract = True
        ordering = ["order", "name"]

    def __str__(self) -> str:
        return self.name


class OmniReferenceModel(models.Model):
    """Base of reference lists (§3.2): code, multilingual label, order, active; never deleted once used."""
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    code = models.SlugField(max_length=40)
    labels = models.JSONField(default=dict, help_text='{"fr": "...", "en": "..."}')
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        abstract = True
        ordering = ["order", "code"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="%(app_label)s_%(class)s_uniq_code")]

    def __str__(self):
        return self.label()

    def label(self, language: str | None = None) -> str:
        from django.utils.translation import get_language
        lang = (language or get_language() or "fr")[:2]
        return self.labels.get(lang) or self.labels.get("fr") or next(iter(self.labels.values()), self.code)

    def in_use(self) -> bool:
        """Override: True when a business object points to this value (deletion is then refused)."""
        return False

    def delete(self, *args, **kwargs):
        from django.core.exceptions import ValidationError
        if self.in_use():
            raise ValidationError({"__all__": [_("This value is in use: archive it instead of deleting it.")]})
        return super().delete(*args, **kwargs)

class TwoFactor(models.Model):
    """Second factor of a user (module 2): TOTP secret (encrypted), recovery codes (hashed)."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="two_factor")
    secret_encrypted = models.TextField()
    confirmed_at = models.DateTimeField(null=True, blank=True)
    last_counter = models.BigIntegerField(default=-1)           # last TOTP step accepted (no replay)
    recovery_hashes = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("two-factor authentication")

    def __str__(self) -> str:
        return f"2FA {self.user_id}"

    @property
    def enabled(self) -> bool:
        return self.confirmed_at is not None


# ── Collaboration on any record (core): thread, followers, activities, attachments ──────────────
# A record is named by `res_model` ("app_label.model_name") and `res_id`; every row carries its entity
# so the row-level rules (RLS) apply as for the record itself.

class _OnRecord(models.Model):
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+", verbose_name=_("entity"))
    res_model = models.CharField(_("object"), max_length=100, db_index=True)
    res_id = models.CharField(_("record"), max_length=64, db_index=True)  # integer or UUID primary key
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)

    class Meta:
        abstract = True


class RecordMessage(_OnRecord):
    """A message on a record: `comment` (followers are notified) or internal `note`."""

    class Kind(models.TextChoices):
        COMMENT = "comment", _("Message")
        NOTE = "note", _("Internal note")

    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.NOTE)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+",
                               verbose_name=_("author"))
    body = models.TextField(_("message"))

    class Meta:
        verbose_name = _("message")
        verbose_name_plural = _("messages")
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["res_model", "res_id", "-created_at"])]


class RecordFollower(_OnRecord):
    """A user who follows a record: notified of its messages and activities."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+",
                             verbose_name=_("user"))

    class Meta:
        verbose_name = _("follower")
        verbose_name_plural = _("followers")
        constraints = [models.UniqueConstraint(fields=["res_model", "res_id", "user"], name="core_follower_unique")]


class RecordActivity(_OnRecord):
    """A planned action on a record (call, meeting, e-mail, to do), with a due date and a person in charge."""

    class Kind(models.TextChoices):
        TODO = "todo", _("To do")
        CALL = "call", _("Call")
        MEETING = "meeting", _("Meeting")
        EMAIL = "email", _("E-mail")
        UPLOAD = "upload", _("Document to provide")

    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.TODO)
    summary = models.CharField(_("summary"), max_length=200)
    note = models.TextField(_("note"), blank=True)
    due_date = models.DateField(_("due date"))
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+",
                                 verbose_name=_("assigned to"))
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+",
                                   verbose_name=_("created by"))
    done_at = models.DateTimeField(_("done at"), null=True, blank=True)
    done_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+", verbose_name=_("done by"))
    feedback = models.TextField(_("feedback"), blank=True)

    class Meta:
        verbose_name = _("activity")
        verbose_name_plural = _("activities")
        ordering = ["due_date", "id"]
        indexes = [models.Index(fields=["assignee", "done_at", "due_date"])]


def _attachment_path(instance, filename: str) -> str:
    return f"attachments/{instance.entity_id}/{timezone.now():%Y/%m}/{uuid.uuid4().hex}/{filename}"


class RecordAttachment(_OnRecord):
    """A file attached to a record."""

    file = models.FileField(_("file"), upload_to=_attachment_path, max_length=300, blank=True)
    # When the application has a storage space: where the file is (`space:<id>`) and its reference there.
    where = models.CharField(max_length=30, blank=True)
    storage_ref = models.CharField(max_length=500, blank=True)
    name = models.CharField(_("name"), max_length=200)
    size = models.PositiveBigIntegerField(_("size"), default=0)
    mime = models.CharField(_("type"), max_length=120, blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+",
                                    verbose_name=_("added by"))

    class Meta:
        verbose_name = _("attachment")
        verbose_name_plural = _("attachments")
        ordering = ["-created_at", "-id"]


# ── Storage spaces (core): several per entity, assigned per application or need ──────────────────
class StorageSpace(models.Model):
    """A place where files go (local disk, S3, OneDrive…). Credentials are encrypted and never sent back."""

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+", verbose_name=_("entity"))
    name = models.CharField(_("name"), max_length=100)
    provider = models.CharField(_("provider"), max_length=30)
    options = models.JSONField(default=dict, blank=True)
    secrets_encrypted = models.TextField(blank=True)
    is_default = models.BooleanField(_("default space"), default=False)
    is_active = models.BooleanField(_("active"), default=True)
    last_check_at = models.DateTimeField(null=True, blank=True)
    last_check_ok = models.BooleanField(null=True)
    last_error = models.CharField(max_length=500, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    # Redundancy: every file written here is also copied to these spaces (other NAS, cloud…).
    mirrors = models.ManyToManyField("self", symmetrical=False, blank=True, related_name="mirror_of",
                                     verbose_name=_("copies on"))
    mirror_mode = models.CharField(_("copy mode"), max_length=10, default="async",
                                   choices=[("async", _("in the background")), ("sync", _("before confirming"))])

    class Meta:
        verbose_name = _("storage space")
        verbose_name_plural = _("storage spaces")
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "name"], name="core_storage_space_name"),
            models.UniqueConstraint(fields=["entity"], condition=models.Q(is_default=True),
                                    name="core_one_default_space"),
        ]

    def __str__(self) -> str:
        return self.name

    @property
    def secrets(self) -> dict:
        from .secrets import decrypt_json
        return decrypt_json(self.secrets_encrypted) if self.secrets_encrypted else {}

    def raw_provider(self):
        """The provider of this space alone (no copies)."""
        from omni.storage import build
        return build(self.provider, self.options, self.secrets)

    def provider_instance(self):
        """The provider files of this space go through: with mirrors, writes are copied and reads fall back."""
        from omni.storage.replication import MirroredProvider
        if self.pk and self.mirrors.filter(is_active=True).exists():
            return MirroredProvider(self)
        return self.raw_provider()


class StorageCopy(models.Model):
    """A redundant copy of a file of `space` (reference `ref`) on the mirror space `target`."""

    PENDING, DONE, FAILED = "pending", "done", "failed"
    space = models.ForeignKey(StorageSpace, on_delete=models.CASCADE, related_name="copies")
    ref = models.CharField(max_length=500)
    target = models.ForeignKey(StorageSpace, on_delete=models.CASCADE, related_name="held_copies")
    target_ref = models.CharField(max_length=500, blank=True)
    sha256 = models.CharField(max_length=64, blank=True)
    size = models.PositiveBigIntegerField(default=0)
    mime = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=10, default=PENDING, db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    last_error = models.CharField(max_length=500, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("storage copy")
        verbose_name_plural = _("storage copies")
        constraints = [models.UniqueConstraint(fields=["space", "ref", "target"], name="core_storage_copy")]

    def __str__(self) -> str:
        return f"{self.space_id}:{self.ref} → {self.target_id} ({self.status})"


class StorageAssignment(models.Model):
    """Which space an application (`app`: module code) uses, for all its files or for one need (`purpose`)."""

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+", verbose_name=_("entity"))
    app = models.CharField(_("application"), max_length=60)
    purpose = models.CharField(_("need"), max_length=60, blank=True,
                               help_text=_("Empty: every file of the application."))
    space = models.ForeignKey(StorageSpace, on_delete=models.PROTECT, related_name="assignments",
                              verbose_name=_("space"))

    class Meta:
        verbose_name = _("storage assignment")
        verbose_name_plural = _("storage assignments")
        constraints = [models.UniqueConstraint(fields=["entity", "app", "purpose"], name="core_storage_assign")]

    def __str__(self) -> str:
        return f"{self.app}{'/' + self.purpose if self.purpose else ''} → {self.space}"


class ValueDomain(models.Model):
    """Free domain of values (closed list) any module can use for its configurable fields, without its own table.

    Born in the archives metadata; `module` says which application owns it (Settings -> Value domains)."""
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    module = models.SlugField(_("module"), max_length=60, default="archives", db_index=True)
    code = models.SlugField(_("code"), max_length=50)
    name = models.CharField(_("name"), max_length=100)
    description = models.TextField(_("description"), blank=True)
    is_system = models.BooleanField(_("system"), default=False)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("domain of values")
        verbose_name_plural = _("domains of values")
        ordering = ["module", "name"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="core_value_domain_code")]

    def __str__(self) -> str:
        return self.name


class DomainValue(models.Model):
    domain = models.ForeignKey(ValueDomain, on_delete=models.CASCADE, related_name="values")
    code = models.CharField(_("code"), max_length=50)
    label = models.CharField(_("value"), max_length=190)
    description = models.CharField(_("description"), max_length=255, blank=True)
    order = models.PositiveIntegerField(_("order"), default=0)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("value")
        ordering = ["order", "label"]
        constraints = [models.UniqueConstraint(fields=["domain", "code"], name="core_domain_value_code")]

    def __str__(self) -> str:
        return self.label
