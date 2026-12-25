"""Deletion guards (T6, RG14): used references are archived; closed sessions, plans and proofs are kept."""
from __future__ import annotations

from django.db import models
from django.db.models.signals import pre_delete
from django.utils.translation import gettext as _

from .models import (
    Certificate,
    Course,
    CourseCategory,
    Enrollment,
    EvaluationForm,
    Provider,
    Qualification,
    QualificationType,
    Session,
    Skill,
    SkillFamily,
    SkillScale,
    TrainingPlan,
)

GUARDED = (SkillScale, SkillFamily, Skill, CourseCategory, Provider, QualificationType, EvaluationForm, Course)
OWNED = {"SkillLevel", "EvaluationQuestion", "CourseSkill", "JobSkillRequirement"}


class DeletionRefused(Exception):
    pass


def is_used(instance: models.Model) -> bool:
    if getattr(instance, "is_system", False):
        return True
    for rel in instance._meta.related_objects:
        if rel.one_to_many and rel.related_model.__name__ not in OWNED and \
                rel.related_model._default_manager.filter(**{rel.field.name: instance}).exists():
            return True
    if isinstance(instance, Skill):
        return instance.requirements.exists()
    return False


def _guard(sender, instance, **kwargs) -> None:
    if is_used(instance):
        raise DeletionRefused(_("This value is used: archive it instead of deleting it."))


def _kept(sender, instance, **kwargs) -> None:
    if isinstance(instance, Session) and instance.status in (Session.Status.HELD, Session.Status.CLOSED):
        raise DeletionRefused(_("A held session is kept."))
    if isinstance(instance, TrainingPlan) and instance.status == TrainingPlan.Status.CLOSED:
        raise DeletionRefused(_("A closed plan is kept."))
    if isinstance(instance, Enrollment) and instance.status in ("passed", "failed", "no_show"):
        raise DeletionRefused(_("A completed enrolment is kept."))
    if isinstance(instance, (Qualification, Certificate)):
        raise DeletionRefused(_("A proof is kept: revoke it instead."))


def connect() -> None:
    for model in GUARDED:
        pre_delete.connect(_guard, sender=model, dispatch_uid=f"trn_guard_{model.__name__}")
    for model in (Session, TrainingPlan, Enrollment, Qualification, Certificate):
        pre_delete.connect(_kept, sender=model, dispatch_uid=f"trn_kept_{model.__name__}")
