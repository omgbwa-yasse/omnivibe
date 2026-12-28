"""A training session given (wholly or partly) as an online course of module elearning."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Link(SectorModel):
    session = models.OneToOneField("omni_training.Session", on_delete=models.CASCADE, related_name="+")
    course = models.ForeignKey("omni_elearning.Course", on_delete=models.PROTECT, related_name="+")
    hours = models.DecimalField(_("hours credited"), max_digits=6, decimal_places=2, default=0)

    class Meta:
        ordering = ["-id"]


class Learner(SectorModel):
    link = models.ForeignKey(Link, on_delete=models.CASCADE, related_name="learners")
    enrollment = models.OneToOneField("omni_training.Enrollment", on_delete=models.CASCADE, related_name="+")
    course_enrollment = models.OneToOneField("omni_elearning.CourseEnrollment", on_delete=models.CASCADE,
                                             related_name="+")
    completed_at = models.DateTimeField(_("completed at"), null=True, blank=True, editable=False)

    class Meta:
        ordering = ["id"]
