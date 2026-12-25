"""Deletion guards (T6): used references are archived; applications, offers and evaluations are kept."""
from __future__ import annotations

from django.db import models
from django.db.models.signals import pre_delete
from django.utils.translation import gettext as _

from .models import (
    Application,
    Candidate,
    Evaluation,
    Interview,
    JobOffer,
    MessageTemplate,
    Opening,
    PipelineTemplate,
    RejectionReason,
    Requisition,
    RequisitionReason,
    Scorecard,
    Source,
    TalentPool,
)

GUARDED = (RequisitionReason, Source, RejectionReason, PipelineTemplate, Scorecard, MessageTemplate, TalentPool)
OWNED = {"PipelineStage", "ScorecardCriterion", "PoolMember"}


class DeletionRefused(Exception):
    pass


def is_used(instance: models.Model) -> bool:
    if getattr(instance, "is_system", False):
        return True
    for rel in instance._meta.related_objects:
        if rel.one_to_many and rel.related_model.__name__ not in OWNED and \
                rel.related_model._default_manager.filter(**{rel.field.name: instance}).exists():
            return True
    return False


def _guard(sender, instance, **kwargs) -> None:
    if is_used(instance):
        raise DeletionRefused(_("This value is used: archive it instead of deleting it."))


def _kept(sender, instance, **kwargs) -> None:
    if isinstance(instance, Requisition) and instance.status != Requisition.Status.DRAFT:
        raise DeletionRefused(_("Only a draft requisition can be deleted."))
    if isinstance(instance, Opening) and (instance.status != Opening.Status.DRAFT or instance.applications.exists()):
        raise DeletionRefused(_("Only a draft opening without application can be deleted."))
    if isinstance(instance, (Application, Candidate)):
        raise DeletionRefused(_("Applications and candidates are kept: close or anonymise them."))
    if isinstance(instance, Interview) and instance.status != Interview.Status.PLANNED:
        raise DeletionRefused(_("A past interview is kept."))
    if isinstance(instance, Evaluation) and instance.submitted_at:
        raise DeletionRefused(_("A submitted evaluation is kept."))
    if isinstance(instance, JobOffer) and instance.status != JobOffer.Status.DRAFT:
        raise DeletionRefused(_("Only a draft offer can be deleted."))


def connect() -> None:
    for model in GUARDED:
        pre_delete.connect(_guard, sender=model, dispatch_uid=f"rec_guard_{model.__name__}")
    for model in (Requisition, Opening, Application, Candidate, Interview, Evaluation, JobOffer):
        pre_delete.connect(_kept, sender=model, dispatch_uid=f"rec_kept_{model.__name__}")
