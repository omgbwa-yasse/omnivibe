"""Digitization chain of the historical archives: campaign → jobs → capture → quality control → deposit.

No module changes: the checked images are deposited through module 136 (add_digital_object, origin
« digitization »): its storage, SHA-256 fixity, format identification and checks apply. An access copy (JPEG,
reduced) is derived from each master and linked to it (derived_from, role « access »).

RG01 — a job is opened on a unit of the campaign's entity, in a running campaign.
RG02 — each captured image is checked on arrival: readable image, resolution ≥ the campaign's minimum (when the
file says it), colour when required; problems are kept on the image and shown at the check.
RG03 — « scanned » needs at least one image; if pages are expected, the count must match.
RG04 — the quality check approves (all images deposited, in their order, then removed from the waiting area) or
rejects with notes (the job goes back to capture; images are dropped).
RG05 — a closed campaign takes no new job.
"""
from __future__ import annotations

import io

from django.core.files.base import ContentFile
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone

from modules.historical_archives import services as ha
from modules.historical_archives.models import DigitalObject
from omni.api import _auth
from omni.core.permissions import has_perm
from omni.sector import RuleError, transition

from .models import Campaign, Image, Job

ACCEPTED = {"image/tiff", "image/png", "image/jpeg", "image/jp2"}


def validate_job(job: Job) -> None:
    if job.unit.entity_id != job.entity_id or job.campaign.entity_id != job.entity_id:
        raise RuleError("RG01", "L'unité et la campagne doivent être de l'entité.", field="unit")
    if job._state.adding and job.campaign.state == Campaign.State.CLOSED:
        raise RuleError("RG05", "Cette campagne est close.", field="campaign")


def check_image(campaign: Campaign, data: bytes) -> tuple[dict, list[str]]:
    from PIL import Image as PILImage
    try:
        img = PILImage.open(io.BytesIO(data))
        img.load()
    except Exception:  # noqa: BLE001
        raise RuleError("RG02", "Fichier image illisible.", field="files") from None
    info = {"width": img.width, "height": img.height, "dpi": None}
    issues = []
    dpi = img.info.get("dpi")
    if dpi:
        info["dpi"] = int(round(float(dpi[0])))
        if info["dpi"] < campaign.min_dpi:
            issues.append(f"Résolution {info['dpi']} dpi < {campaign.min_dpi} dpi")
    else:
        issues.append("Résolution non indiquée dans le fichier")
    if campaign.colour and img.mode in ("1", "L", "LA", "I;16"):
        issues.append("Image en niveaux de gris alors que la couleur est demandée")
    return info, issues


def add_images(job: Job, files: list[tuple[str, str, bytes]], actor=None) -> list[Image]:
    if job.state not in (Job.State.TO_SCAN, Job.State.REJECTED):
        raise RuleError("RG03", "Les images s'ajoutent pendant la capture.", field="files")
    if job.campaign.state != Campaign.State.RUNNING:
        raise RuleError("RG01", "La campagne n'est pas en cours.", field="files")
    made = []
    rank = job.images.count()
    for name, mime, data in files:
        if mime not in ACCEPTED:
            raise RuleError("RG02", f"Format non accepté pour « {name} » (TIFF, PNG, JPEG, JPEG 2000).", field="files")
        info, issues = check_image(job.campaign, data)
        rank += 1
        img = Image(job=job, rank=rank, filename=name[:255], mime_type=mime, issues=issues, **info)
        img.file.save(f"{rank:05d}", ContentFile(data), save=False)
        img.save()
        made.append(img)
    if actor is not None and job.operator_id is None:
        Job.objects.filter(pk=job.pk).update(operator=actor)
    return made


def scanned(obj: Job, *, actor=None, **body) -> dict:
    n = obj.images.count()
    if not n:
        raise RuleError("RG03", "Ajoutez les images avant de passer au contrôle.")
    if obj.pages_expected and n != obj.pages_expected:
        raise RuleError("RG03", f"{n} image(s) pour {obj.pages_expected} page(s) attendue(s).")
    transition(obj, Job.State.SCANNED, allowed={Job.State.TO_SCAN, Job.State.REJECTED}, action="scanned")
    obj.save(update_fields=["state"])
    return {"images": n, "issues": sum(1 for i in obj.images.all() if i.issues)}


def _access_copy(data: bytes, width: int) -> bytes:
    from PIL import Image as PILImage
    img = PILImage.open(io.BytesIO(data)).convert("RGB")
    if img.width > width:
        img = img.resize((width, round(img.height * width / img.width)))
    out = io.BytesIO()
    img.save(out, format="JPEG", quality=85)
    return out.getvalue()


@transaction.atomic
def approve(obj: Job, *, actor=None, **body) -> dict:
    transition(obj, Job.State.DEPOSITED, allowed={Job.State.SCANNED}, action="approve")
    unit, deposited = obj.unit, 0
    stem = (unit.reference_code if hasattr(unit, "reference_code") and unit.reference_code else f"UD{unit.pk}")
    for img in obj.images.order_by("rank"):
        with img.file.open("rb") as f:
            data = f.read()
        ext = {"image/tiff": "tif", "image/png": "png", "image/jpeg": "jpg", "image/jp2": "jp2"}[img.mime_type]
        master = ha.add_digital_object(unit=unit, filename=f"{stem}_{img.rank:04d}.{ext}", content=data,
                                       mime_type=img.mime_type, actor=actor, origin=DigitalObject.Origin.DIGITIZATION)
        access = ha.add_digital_object(unit=unit, filename=f"{stem}_{img.rank:04d}_web.jpg",
                                       content=_access_copy(data, obj.campaign.access_width), mime_type="image/jpeg",
                                       actor=actor, origin=DigitalObject.Origin.DIGITIZATION, derived_from=master)
        DigitalObject.objects.filter(pk=access.pk).update(role=DigitalObject.Role.ACCESS)
        deposited += 1
    obj.checked_by, obj.deposited_at = actor, timezone.now()
    obj.qc_notes = str(body.get("notes", obj.qc_notes))[:4000]
    obj.save(update_fields=["state", "checked_by", "deposited_at", "qc_notes"])
    for img in obj.images.all():
        img.file.delete(save=False)
    obj.images.all().delete()
    return {"deposited": deposited}


def reject(obj: Job, *, actor=None, **body) -> dict:
    notes = str(body.get("notes", "")).strip()
    if not notes:
        raise RuleError("RG04", "Indiquez ce qui doit être repris.", field="notes")
    transition(obj, Job.State.REJECTED, allowed={Job.State.SCANNED}, action="reject")
    obj.qc_notes, obj.checked_by = notes[:4000], actor
    obj.save(update_fields=["state", "qc_notes", "checked_by"])
    for img in obj.images.all():
        img.file.delete(save=False)
    obj.images.all().delete()
    return {"state": obj.state}


def start(obj: Campaign, *, actor=None, **body) -> dict:
    transition(obj, Campaign.State.RUNNING, allowed={Campaign.State.PLANNED}, action="start")
    obj.save(update_fields=["state"])
    return {"state": obj.state}


def close(obj: Campaign, *, actor=None, **body) -> dict:
    transition(obj, Campaign.State.CLOSED, allowed={Campaign.State.RUNNING}, action="close")
    obj.save(update_fields=["state"])
    return {"state": obj.state}


def images_view(request, pk: int):
    """POST …/jobs/<pk>/images (multipart `files`) → images checked; GET → the images and their problems."""
    import mimetypes
    if denied := _auth(request):
        return denied
    job = Job.objects.filter(pk=pk).select_related("campaign").first()
    if job is None or not has_perm(request.user, "historical_archives_digitization.operate", entity_id=job.entity_id):
        return JsonResponse({"message": "Not found"}, status=404)
    if request.method == "POST":
        files = [(f.name, f.content_type or mimetypes.guess_type(f.name)[0] or "", f.read())
                 for f in request.FILES.getlist("files")]
        try:
            add_images(job, files, request.user)
        except RuleError as e:
            return JsonResponse({"errors": e.message_dict}, status=422)
    return JsonResponse({"state": job.state, "images": [
        {"rank": i.rank, "filename": i.filename, "width": i.width, "height": i.height, "dpi": i.dpi,
         "issues": i.issues} for i in job.images.all()]}, json_dumps_params={"ensure_ascii": False})


def register() -> None:
    from django.db.models.signals import pre_save
    pre_save.connect(lambda sender, instance, **kw: validate_job(instance), sender=Job,
                     dispatch_uid="ha_digitization_validate", weak=False)

