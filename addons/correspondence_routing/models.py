"""Mail types and their circuit (add-on 116 → 16): a type of mail follows a workflow circuit of module 16."""
from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity


class MailCircuit(models.Model):
    """A type of mail (e.g. « Recrutement ») and the circuit its mails follow: steps between offices
    (units), each with its time allowed, defined in module 16."""

    class Direction(models.TextChoices):
        BOTH = "", _("Incoming and outgoing")
        INCOMING = "in", _("Incoming")
        OUTGOING = "out", _("Outgoing")

    entity = models.ForeignKey(Entity, on_delete=models.PROTECT, related_name="+")
    code = models.SlugField(_("code"), max_length=40)
    name = models.CharField(_("mail type"), max_length=120)
    direction = models.CharField(_("direction"), max_length=3, choices=Direction.choices, blank=True)
    workflow = models.ForeignKey("omni_workflows.WorkflowDefinition", on_delete=models.PROTECT, related_name="+",
                                 verbose_name=_("circuit"))
    close_mail_when_done = models.BooleanField(_("close the mail when the circuit ends"), default=False)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("mail type")
        verbose_name_plural = _("mail types")
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="uniq_mail_circuit_code")]

    def __str__(self) -> str:
        return self.name


class MailCircuitRun(models.Model):
    """The circuit followed by one mail: its workflow instance, until it ends."""

    entity = models.ForeignKey(Entity, on_delete=models.PROTECT, related_name="+")
    mail = models.OneToOneField("omni_correspondence.Mail", on_delete=models.CASCADE, related_name="circuit_run")
    circuit = models.ForeignKey(MailCircuit, on_delete=models.PROTECT, related_name="runs")
    instance = models.OneToOneField("omni_workflows.WorkflowInstance", on_delete=models.PROTECT, related_name="+")
    started_at = models.DateTimeField(auto_now_add=True)
    started_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        verbose_name = _("mail circuit")

    def __str__(self) -> str:
        return f"{self.mail} · {self.circuit}"
