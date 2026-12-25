"""Module 8 — providers, models, usage profiles, conversations, tool calls, usage records (docs/06)."""
from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity, OmniReferenceModel


class AiProvider(models.Model):
    """SD01 — a service that runs models, local (Ollama, vLLM…) or remote (Anthropic, OpenAI…)."""

    class Driver(models.TextChoices):
        ANTHROPIC = "anthropic", "Anthropic"
        OPENAI = "openai_compatible", _("OpenAI-compatible (OpenAI, Mistral, Ollama, vLLM, LM Studio…)")
        GEMINI = "gemini", "Google Gemini"
        GENERIC = "http_generic", _("Generic HTTP")

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+", verbose_name=_("entity"))
    name = models.CharField(_("name"), max_length=100)
    driver = models.CharField(_("driver"), max_length=20, choices=Driver.choices)
    base_url = models.URLField(_("base URL"), max_length=300)
    secret_encrypted = models.TextField(blank=True)
    is_local = models.BooleanField(_("local (data stays on our servers)"), default=False)
    options = models.JSONField(default=dict, blank=True)      # generic driver: response path, extra headers
    is_active = models.BooleanField(_("active"), default=True)
    last_check_at = models.DateTimeField(null=True, blank=True)
    last_check_ok = models.BooleanField(default=False)
    last_error = models.CharField(max_length=500, blank=True)

    class Meta:
        verbose_name = _("AI provider")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class AiModel(models.Model):
    """SD02 — one model of a provider and its declared capabilities and prices."""

    provider = models.ForeignKey(AiProvider, on_delete=models.CASCADE, related_name="models")
    model_id = models.CharField(_("model identifier"), max_length=150)
    label = models.CharField(_("label"), max_length=150, blank=True)
    context_tokens = models.PositiveIntegerField(default=8192)
    supports_tools = models.BooleanField(default=False)
    supports_vision = models.BooleanField(default=False)
    input_price = models.DecimalField(_("price per million input tokens"), max_digits=12, decimal_places=4,
                                      default=Decimal("0"))
    output_price = models.DecimalField(_("price per million output tokens"), max_digits=12, decimal_places=4,
                                       default=Decimal("0"))
    currency = models.CharField(max_length=3, default="USD")
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("AI model")
        constraints = [models.UniqueConstraint(fields=["provider", "model_id"], name="ai_model_uniq")]

    def __str__(self) -> str:
        return self.label or self.model_id

    def cost(self, input_tokens: int, output_tokens: int) -> Decimal:
        return ((self.input_price * input_tokens + self.output_price * output_tokens) / Decimal(1_000_000)
                ).quantize(Decimal("0.000001"))


class UsageProfile(OmniReferenceModel):
    """SD03 — a usage (chat, summary, draft…) routed to a model, with a fallback."""

    model = models.ForeignKey(AiModel, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    fallback_model = models.ForeignKey(AiModel, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    temperature = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal("0.2"))
    max_tokens = models.PositiveIntegerField(default=1024)
    tools_enabled = models.BooleanField(default=True)

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("usage profile")


class Conversation(models.Model):
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_conversations")
    title = models.CharField(max_length=200, blank=True)
    profile_code = models.CharField(max_length=40, default="chat")
    # v0.2 — memory: each conversation is summed up and filed in a category (docs/08-memoire.md)
    summary = models.TextField(blank=True)
    category = models.CharField(max_length=60, blank=True, db_index=True)
    summarized_at = models.DateTimeField(null=True, blank=True)
    # Where the conversation comes from when the AI was tagged in a thread (module 140): reply there.
    origin = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return self.title or f"#{self.pk}"


class Memory(models.Model):
    """What the assistant remembers for one person (RG10–RG14): filed by category, found by its one-line title
    and keywords; the content is read only when the model asks for it."""
    class Kind(models.TextChoices):
        FACT = "fact", _("Fact")
        PREFERENCE = "preference", _("Preference")
        DECISION = "decision", _("Decision")
        TASK = "task", _("Work in progress")
        CONVERSATION = "conversation", _("Conversation summary")

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_memories")
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.FACT)
    category = models.CharField(_("category"), max_length=60, db_index=True)
    title = models.CharField(_("title"), max_length=160)
    keywords = models.CharField(_("keywords"), max_length=300, blank=True)
    content = models.TextField(_("content"), blank=True)
    conversation = models.ForeignKey(Conversation, null=True, blank=True, on_delete=models.SET_NULL,
                                     related_name="memories")
    uses = models.PositiveIntegerField(default=0)
    last_used_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category", "-updated_at"]
        indexes = [models.Index(fields=["entity", "user", "category"], name="ai_memory_index")]
        verbose_name = _("memory")
        verbose_name_plural = _("memories")

    def __str__(self) -> str:
        return f"{self.category}: {self.title}"


class Message(models.Model):
    class Role(models.TextChoices):
        USER = "user", _("User")
        ASSISTANT = "assistant", _("Assistant")
        TOOL = "tool", _("Tool")

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=10, choices=Role.choices)
    content = models.TextField(blank=True)
    model = models.ForeignKey(AiModel, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    data = models.JSONField(default=dict, blank=True)          # tool name, call id, tool calls requested
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]

    def __str__(self) -> str:
        return f"{self.role}: {self.content[:40]}"


class ToolCall(models.Model):
    """SD07 — a tool requested by the model; writes wait for the user's confirmation."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Waiting for confirmation")
        DONE = "done", _("Executed")
        REFUSED = "refused", _("Refused")
        FAILED = "failed", _("Failed")

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="tool_calls")
    call_id = models.CharField(max_length=100)
    tool = models.CharField(max_length=100)
    access = models.CharField(max_length=10)                     # read, write, sensitive
    arguments = models.JSONField(default=dict)
    status = models.CharField(max_length=10, choices=Status.choices)
    result = models.JSONField(default=dict, blank=True)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")
    decided_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.tool} ({self.status})"


class UsageRecord(models.Model):
    """SD08 — one model call: tokens, cost, latency (quotas, reports, Cloud billing)."""

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    model = models.ForeignKey(AiModel, null=True, on_delete=models.SET_NULL, related_name="+")
    profile_code = models.CharField(max_length=40)
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    cost = models.DecimalField(max_digits=14, decimal_places=6, default=Decimal("0"))
    currency = models.CharField(max_length=3, default="USD")
    latency_ms = models.PositiveIntegerField(default=0)
    ok = models.BooleanField(default=True)
    error = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        indexes = [models.Index(fields=["entity", "created_at"], name="ai_usage_entity_date")]

    def __str__(self) -> str:
        return f"{self.profile_code} {self.input_tokens}+{self.output_tokens}"


class Skill(models.Model):
    """A skill: instructions the assistant reads when a request fits its description.

    Three origins: system skills are shipped in code (skills.SYSTEM) and are not stored here; a personal skill
    (written or imported) is seen by its owner only; a shared skill is seen by everyone of the entity and
    edited by its owner and by the people the owner allowed (SkillEditor)."""
    class Scope(models.TextChoices):
        PERSONAL = "personal", _("Personal")
        SHARED = "shared", _("Shared with the organization")

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_skills",
                              verbose_name=_("owner"))
    scope = models.CharField(_("visibility"), max_length=10, choices=Scope.choices, default=Scope.PERSONAL)
    name = models.SlugField(_("name"), max_length=64)
    description = models.CharField(_("when to use it"), max_length=300)
    content = models.TextField(_("instructions"))
    imported_from = models.CharField(_("imported from"), max_length=200, blank=True)
    is_active = models.BooleanField(_("active"), default=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["entity", "owner", "name"], name="ai_skill_owner_name")]
        verbose_name = _("AI skill")
        verbose_name_plural = _("AI skills")

    def __str__(self) -> str:
        return self.name


class SkillEditor(models.Model):
    """A person the owner of a shared skill allowed to change it."""
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="editors")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    granted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["skill", "user"], name="ai_skill_editor_once")]
