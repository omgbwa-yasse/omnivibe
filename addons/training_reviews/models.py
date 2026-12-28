"""Delayed (cold) review of a training: N days after the session, the employee and the manager answer."""
from __future__ import annotations

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel

SCORE = [MinValueValidator(1), MaxValueValidator(5)]


class Review(SectorModel):
    class State(models.TextChoices):
        WAITING = "waiting", _("Not due yet")
        DUE = "due", _("To answer")
        EMPLOYEE = "employee", _("Answered by the employee")
        DONE = "done", _("Done")

    enrollment = models.OneToOneField("omni_training.Enrollment", on_delete=models.CASCADE, related_name="+")
    due_on = models.DateField(_("due on"))
    applied = models.PositiveSmallIntegerField(_("put into practice (1-5)"), null=True, blank=True, validators=SCORE,
                                               editable=False)
    useful = models.PositiveSmallIntegerField(_("usefulness (1-5)"), null=True, blank=True, validators=SCORE,
                                              editable=False)
    comment = models.TextField(_("employee comment"), blank=True, editable=False)
    manager_score = models.PositiveSmallIntegerField(_("manager: effect on work (1-5)"), null=True, blank=True,
                                                     validators=SCORE, editable=False)
    manager_comment = models.TextField(_("manager comment"), blank=True, editable=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.WAITING)

    class Meta:
        ordering = ["due_on"]
