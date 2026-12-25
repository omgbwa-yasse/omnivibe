"""Module 139 AI console: a short command language that lets an AI (module 8, MCP clients) or a person act on every
module with the user's own rights. Policies per module, write commands waiting for confirmation, personal access
tokens for MCP, journal of every command."""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel

USER = settings.AUTH_USER_MODEL


class Channel(models.TextChoices):
    CONSOLE = "console", _("Console")
    ASSISTANT = "assistant", _("Assistant (module 8)")
    MCP = "mcp", _("MCP gateway")


class ModulePolicy(VModel):
    """What the AI may do in a module of the entity, whatever the user's rights (they still apply)."""
    class Access(models.TextChoices):
        NONE = "none", _("Forbidden to the AI")
        READ = "read", _("Read only")
        WRITE = "write", _("Read and write (with confirmation)")

    module = models.CharField(_("module"), max_length=60)
    access = models.CharField(_("AI access"), max_length=5, choices=Access.choices, default=Access.WRITE)
    note = models.CharField(_("note"), max_length=300, blank=True)

    class Meta:
        verbose_name = _("module policy")
        verbose_name_plural = _("module policies")
        ordering = ["module"]
        constraints = [models.UniqueConstraint(fields=["entity", "module"], name="aish_policy_unique")]

    def __str__(self) -> str:
        return f"{self.module}: {self.access}"


class PendingCommand(VModel):
    """A write command previewed (dry run) and waiting for the user's confirmation (RG04)."""
    class Status(models.TextChoices):
        PENDING = "pending", _("Waiting for confirmation")
        DONE = "done", _("Executed")
        REFUSED = "refused", _("Refused")
        EXPIRED = "expired", _("Expired")
        FAILED = "failed", _("Failed")

    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="+", editable=False,
                             verbose_name=_("person"))
    channel = models.CharField(_("channel"), max_length=10, choices=Channel.choices, default=Channel.CONSOLE,
                               editable=False)
    command = models.TextField(_("command"), editable=False)
    preview = models.TextField(_("preview"), blank=True, editable=False)
    result = models.TextField(_("result"), blank=True, editable=False)
    expires_at = models.DateTimeField(_("expires at"), editable=False)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.PENDING,
                              editable=False)
    decided_at = models.DateTimeField(_("decided at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("pending command")
        verbose_name_plural = _("pending commands")
        ordering = ["-id"]

    def __str__(self) -> str:
        return self.command[:80]


class AccessToken(VModel):
    """Personal token of the MCP gateway; only its SHA-256 is kept (RG07)."""
    class Scope(models.TextChoices):
        READ = "read", _("Read only")
        WRITE = "write", _("Read and write")

    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="+", editable=False,
                             verbose_name=_("person"))
    name = models.CharField(_("name"), max_length=100)
    scope = models.CharField(_("scope"), max_length=5, choices=Scope.choices, default=Scope.READ)
    modules = models.CharField(_("modules"), max_length=500, blank=True,
                               help_text=_("Modules separated by commas; empty = every module allowed to the AI"))
    prefix = models.CharField(_("prefix"), max_length=12, editable=False)
    token_hash = models.CharField(_("token hash"), max_length=64, unique=True, editable=False)
    expires_at = models.DateTimeField(_("expires at"), null=True, blank=True)
    last_used_at = models.DateTimeField(_("last used"), null=True, blank=True, editable=False)
    revoked_at = models.DateTimeField(_("revoked at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("access token")
        verbose_name_plural = _("access tokens")
        ordering = ["-id"]

    def __str__(self) -> str:
        return f"{self.name} ({self.prefix}…)"


class CommandLog(VModel):
    """Journal of every command (R02)."""
    class Status(models.TextChoices):
        OK = "ok", _("Executed")
        PREVIEW = "preview", _("Previewed")
        ERROR = "error", _("Refused or failed")

    user = models.ForeignKey(USER, null=True, on_delete=models.SET_NULL, related_name="+", editable=False,
                             verbose_name=_("person"))
    channel = models.CharField(_("channel"), max_length=10, choices=Channel.choices, editable=False)
    command = models.TextField(_("command"), editable=False)
    verb = models.CharField(_("verb"), max_length=10, editable=False)
    target = models.CharField(_("target"), max_length=120, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, editable=False)
    message = models.CharField(_("message"), max_length=500, blank=True, editable=False)
    output_chars = models.PositiveIntegerField(_("output size"), default=0, editable=False)
    duration_ms = models.PositiveIntegerField(_("duration (ms)"), default=0, editable=False)
    token = models.ForeignKey(AccessToken, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                              editable=False, verbose_name=_("access token"))

    class Meta:
        verbose_name = _("command")
        verbose_name_plural = _("command journal")
        ordering = ["-id"]
        indexes = [models.Index(fields=["entity", "user", "created_at"], name="aish_log_user_day")]

    def __str__(self) -> str:
        return self.command[:80]
