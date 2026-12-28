"""Project client portal.

RG01 — the project team opens the portal to a client contact (Access) of the same entity; a draft or cancelled
       project is never shown.
RG02 — the client sees, per project: status, dates, progress (share of the linked tasks that are done),
       milestones with their due date and status, and the deliverables submitted to them.
RG03 — a deliverable is submitted by the team (`submit`, a file or a link required); a client contact who may
       approve answers on the portal: approved, or changes requested (comment required). Asking for changes
       sends it back to the team; submitting again raises its version.
RG04 — every answer raises projects_client_portal.answered for the project manager.
"""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.utils import timezone

from omni.core import audit
from omni.core.activation import is_enabled
from omni.sector import RuleError, emit, transition

from .models import Access, Deliverable

D = Deliverable.State
FORM = "project_deliverable"
KIND = "omni_projects.project"
HIDDEN = ("draft", "cancelled")


@receiver(pre_save, sender=Access)
def _check(sender, instance: Access, **_):
    if instance.project.entity_id != instance.contact.entity_id:
        raise RuleError("RG01", "Choose a contact of the project's entity.", "contact")
    instance.entity_id = instance.project.entity_id


@receiver(pre_save, sender=Deliverable)
def _deliv(sender, instance: Deliverable, **_):
    instance.entity_id = instance.project.entity_id
    if instance.milestone_id and instance.milestone.project_id != instance.project_id:
        raise RuleError("RG03", "Choose a milestone of this project.", "milestone")


def submit(d: Deliverable, *, actor=None, **_):
    if not (d.file or d.link):
        raise RuleError("RG03", "Attach a file or give a link.", "file")
    if d.state == D.CHANGES:
        d.version += 1
    transition(d, D.SUBMITTED, allowed=(D.DRAFT, D.CHANGES), action="submit")
    d.client_comment = ""
    d.save()
    return d


def progress(project) -> int:
    links = project.task_links.select_related("task")
    total = [lk.task for lk in links if lk.task.status != "cancelled"]
    return round(100 * sum(t.status == "done" for t in total) / len(total)) if total else 0


def _projects(contact):
    from modules.projects.models import Project
    ids = Access.objects.filter(contact=contact).values("project")
    return Project.objects.filter(pk__in=ids).exclude(status__in=HIDDEN)


def answer(contact, deliverable_id, approved: bool, comment: str = "") -> Deliverable:
    acc = Access.objects.filter(contact=contact, can_approve=True)
    d = Deliverable.objects.filter(pk=deliverable_id, project__in=acc.values("project"), state=D.SUBMITTED).first()
    if d is None:
        raise ValidationError({"deliverable": ["Livrable introuvable ou déjà traité."]})
    if not approved and not comment.strip():
        raise ValidationError({"comment": ["Dites ce qu'il faut changer."]})
    d.state = D.APPROVED if approved else D.CHANGES
    d.answered_by, d.answered_at, d.client_comment = contact.name[:200], timezone.now(), comment[:2000]
    d.save()
    emit("projects_client_portal.answered", d, approved=approved, recipient_ids=[d.project.manager_id],
         title=f"{d.project.code} : livrable « {d.title} » {'approuvé' if approved else 'à reprendre'}")
    audit.log(actor=None, action="portal.deliverable_answer", obj=d, entity_id=d.entity_id,
              data={"contact": str(contact.pk), "approved": approved})
    return d


def _choices(contact) -> dict:
    acc = Access.objects.filter(contact=contact, can_approve=True).values("project")
    return {"deliverable": [{"value": str(d.pk), "label": f"{d.project.code} · {d.title} (v{d.version})"}
                            for d in Deliverable.objects.filter(project__in=acc, state=D.SUBMITTED)
                            .select_related("project")]}


def _submit(contact, data: dict) -> str:
    approved = data.get("decision") == "approve"
    d = answer(contact, data.get("deliverable"), approved, data.get("comment", ""))
    return "Merci : livrable approuvé." if approved else f"Merci : vos remarques sur « {d.title} » sont transmises."


def section(contact) -> list[dict]:
    if not is_enabled("projects_client_portal", contact.entity_id):
        return []
    out = []
    for p in _projects(contact):
        rows = [{"id": f"p-{p.pk}", "title": f"Avancement : {progress(p)} %", "ref": f"{p.start_date:%d/%m/%Y} → "
                 f"{p.end_date:%d/%m/%Y}", "status": p.get_status_display(), "date": None, "amount": None,
                 "files": []}]
        for m in p.milestones.order_by("order"):
            rows.append({"id": f"m-{m.pk}", "title": f"Jalon : {m.name}", "ref": "", "status": m.get_status_display(),
                         "date": m.due_date.isoformat(), "amount": None, "files": []})
        for d in Deliverable.objects.filter(project=p).exclude(state=D.DRAFT):
            rows.append({"id": f"d-{d.pk}", "title": f"Livrable : {d.title} (v{d.version})",
                         "ref": d.link or d.client_comment[:200], "status": d.get_state_display(), "date": None,
                         "amount": None, "files": [{"name": d.file.name.rsplit("/", 1)[-1], "url": d.file.url}]
                         if d.file else []})
        out.append({"module": "projects", "kind": KIND, "title": f"Projet {p.code} · {p.name}", "rows": rows,
                    "forms": [FORM]})
    return out


def register() -> None:
    from addons.portal import services as portal
    from addons.portal.forms import FORMS, PortalForm
    FORMS[FORM] = PortalForm(
        id=FORM, title="Répondre sur un livrable", choices=_choices, submit=_submit,
        available=lambda c: Deliverable.objects.filter(
            project__in=Access.objects.filter(contact=c, can_approve=True).values("project"),
            state=D.SUBMITTED).exists(),
        fields=[{"name": "deliverable", "label": "Livrable", "type": "select", "required": True},
                {"name": "decision", "label": "Votre décision", "type": "select", "required": True, "options": [
                    {"value": "approve", "label": "J'approuve"}, {"value": "changes", "label": "À modifier"}]},
                {"name": "comment", "label": "Commentaire", "type": "textarea"}])
    if section not in portal.SECTIONS:
        portal.SECTIONS.append(section)
    portal.HIDDEN_KINDS.add(KIND)
