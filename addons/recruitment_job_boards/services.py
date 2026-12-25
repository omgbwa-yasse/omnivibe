"""Careers page, job boards' feed and online applications."""
from __future__ import annotations

import hmac
import os
import xml.etree.ElementTree as ET

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone

from addons.connectors import services as conn
from addons.connectors.services import Provider
from modules.recruitment.models import CandidateDocument, Consent, Opening, Source
from modules.recruitment.services import candidates as cand
from modules.recruitment.services.applications import _create
from modules.recruitment.services.openings import ensure_open
from modules.recruitment.settings import as_int, setting
from omni.core.activation import is_enabled
from omni.core.models import Entity
from omni.core.permissions import ensure_perm, has_perm
from omni.core.settings import get_setting

from .models import JobBoard, WebApplication

NAME = "recruitment_job_boards"
VIEW, ADMIN = "recruitment.view", "recruitment.admin"


class Demo(Provider):
    code, label, demo = "demo", "Démonstration (candidatures simulées)", True


class Live(Provider):
    code, label = "live", "Page carrières et flux des sites d'emploi"

    def ping(self, entity_id: int) -> str:
        b = JobBoard.objects.filter(entity_id=entity_id, active=True).exclude(last_pull=None).order_by("-last_pull")
        return f"Dernière lecture du flux par {b[0].name}." if b else "Aucun site d'emploi n'a encore lu le flux."


CONNECTOR = conn.Connector(name=NAME, label="Page carrières et sites d'emploi", perm=VIEW,
                           providers={"demo": Demo(), "live": Live()}, href="/recruitment/job-boards")


def web_url() -> str:
    return os.environ.get("OMNI_PUBLIC_WEB_URL", "http://localhost:3000").rstrip("/")


def conf(key: str, entity_id: int):
    return get_setting(NAME, key, entity=entity_id)


def public_openings(entity_id: int):
    today = timezone.localdate()
    return (Opening.objects.filter(entity_id=entity_id, status=Opening.Status.PUBLISHED, internal=False)
            .filter(Q(deadline=None) | Q(deadline__gte=today)).select_related("unit").order_by("-published_at"))


def _open(entity_id: int) -> Entity:
    e = Entity.objects.filter(pk=entity_id).first()
    if e is None or not is_enabled(NAME, entity_id) or not conf("careers_enabled", entity_id):
        raise ValidationError({"entity": "Page carrières indisponible."})
    return e


def _job(o: Opening, full: bool = False) -> dict:
    d = {"number": o.number, "title": o.title, "location": o.location, "contract": o.contract_kind,
         "unit": str(o.unit), "salary": o.salary_shown, "deadline": o.deadline.isoformat() if o.deadline else None,
         "published_at": o.published_at.isoformat() if o.published_at else None}
    if full:
        d |= {"description": o.description, "profile": o.profile}
    return d


def careers(entity_id: int) -> dict:
    e = _open(entity_id)
    return {"entity": e.name, "intro": conf("careers_intro", entity_id) or "",
            "jobs": [_job(o) for o in public_openings(entity_id)]}


def job(entity_id: int, number: str) -> dict:
    e = _open(entity_id)
    o = public_openings(entity_id).filter(number=number).first()
    if o is None:
        raise ValidationError({"opening": "Offre introuvable ou close."})
    return {"entity": e.name, "job": _job(o, True), "privacy": conf("privacy_notice", entity_id),
            "extensions": str(setting("documents.extensions", entity_id)),
            "max_mb": as_int("documents.max_mb", entity_id)}


def feed(token: str) -> str:
    b = JobBoard.objects.filter(token=token, active=True).first()
    if b is None or not hmac.compare_digest(b.token, token) or not is_enabled(NAME, b.entity_id):
        raise ValidationError({"board": "Flux inconnu."})
    e = Entity.objects.get(pk=b.entity_id)
    JobBoard.objects.filter(pk=b.pk).update(pulls=F("pulls") + 1, last_pull=timezone.now())
    root = ET.Element("source")
    ET.SubElement(root, "publisher").text = e.name
    ET.SubElement(root, "publisherurl").text = f"{web_url()}/careers/{e.pk}"
    ET.SubElement(root, "lastBuildDate").text = timezone.now().strftime("%a, %d %b %Y %H:%M:%S GMT")
    for o in public_openings(b.entity_id):
        j = ET.SubElement(root, "job")
        vals = {"title": o.title, "date": (o.published_at or o.created_at).strftime("%a, %d %b %Y %H:%M:%S GMT"),
                "referencenumber": o.number, "url": f"{web_url()}/careers/{e.pk}/{o.number}?source={b.code}",
                "company": e.name, "city": o.location, "country": getattr(e, "country", "") or "",
                "description": "\n\n".join(x for x in (o.description, o.profile) if x), "salary": o.salary_shown,
                "jobtype": o.contract_kind, "expirationdate": o.deadline.isoformat() if o.deadline else ""}
        for k, v in vals.items():
            if v:
                ET.SubElement(j, k).text = str(v)
    return '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="unicode")


def _source(entity_id: int, board: JobBoard | None) -> Source | None:
    if board is None:
        return Source.objects.filter(entity_id=entity_id, code="CAREERS").first()
    return Source.objects.get_or_create(entity_id=entity_id, code=board.code.upper()[:40],
                                        defaults={"name": board.name[:150]})[0]


def _check_file(entity_id: int, upload) -> None:
    ext = os.path.splitext(upload.name)[1].lstrip(".").lower()
    allowed = [x.strip().lower() for x in str(setting("documents.extensions", entity_id)).split(",")]
    if ext not in allowed:
        raise ValidationError({"cv": f"Type de fichier refusé (accepté : {', '.join(allowed)})."})
    if upload.size > as_int("documents.max_mb", entity_id) * 1024 * 1024:
        raise ValidationError({"cv": "Fichier trop lourd."})


@transaction.atomic
def apply(entity_id: int, number: str, data: dict, cv=None, *, channel: str = "careers") -> WebApplication:
    _open(entity_id)
    o = public_openings(entity_id).filter(number=number).select_for_update().first()
    if o is None:
        raise ValidationError({"opening": "Offre introuvable ou close."})
    ensure_open(o)
    if data.get("website"):                                   # honeypot filled by robots
        raise ValidationError({"form": "Candidature refusée."})
    if str(data.get("consent", "")).lower() not in ("1", "true", "on", "yes"):
        raise ValidationError({"consent": "Acceptez la mention sur vos données pour envoyer la candidature."})
    fields = {k: str(data.get(k, "")).strip()[:150] for k in ("last_name", "first_names", "email", "phone", "city")}
    if not fields["last_name"] or not (fields["email"] or fields["phone"]):
        raise ValidationError({"last_name": "Nom, et email ou téléphone, sont nécessaires."})
    if cv is not None:
        _check_file(entity_id, cv)
    board = JobBoard.objects.filter(entity_id=entity_id, code=str(data.get("source", ""))[:30], active=True).first()
    dups = cand.duplicates(entity_id, fields["email"].lower(), fields["phone"])
    c = next((d for d in dups if not d.anonymized_at), None)
    if c is None:
        c = cand.save_candidate(actor=None, entity_id=entity_id, data=fields, consent=False, system=True)
    Consent.objects.create(entity_id=entity_id, candidate=c, scope=Consent.Scope.APPLICATION,
                           given_on=timezone.localdate(), origin=channel, text=conf("privacy_notice", entity_id),
                           months=as_int("retention.months", entity_id))
    if cv is not None:
        CandidateDocument.objects.create(entity_id=entity_id, candidate=c, kind="cv", file=cv, name=cv.name[:200],
                                         size=cv.size)
    a = _create(actor=None, candidate=c, opening=o, source=_source(entity_id, board))
    with conn.call(NAME, entity_id, "candidature reçue", provider=board.code if board else "carrieres",
                   direction="in") as n:
        n["detail"] = f"offre {o.number}"
    return WebApplication.objects.create(entity_id=entity_id, application=a, board=board, opening_number=o.number,
                                         channel=channel)


# ── screen ───────────────────────────────────────────────────────────────────────────────────────────────────
def save_board(actor, entity_id: int, data: dict) -> JobBoard:
    ensure_perm(actor, ADMIN, entity_id=entity_id)
    if data.get("id"):
        b = JobBoard.objects.filter(pk=data["id"], entity_id=entity_id).first()
        if b is None:
            raise ValidationError({"board": "Site introuvable."})
    else:
        b = JobBoard(entity_id=entity_id)
    from django.utils.text import slugify
    b.name = str(data.get("name", b.name)).strip()[:120]
    b.code = slugify(str(data.get("code") or b.code or b.name))[:30]
    if not b.name or not b.code:
        raise ValidationError({"name": "Donnez le nom du site d'emploi."})
    if JobBoard.objects.filter(entity_id=entity_id, code=b.code).exclude(pk=b.pk).exists():
        raise ValidationError({"code": "Ce code est déjà pris."})
    if "active" in data:
        b.active = str(data["active"]).lower() in ("1", "true", "on", "yes")
    b.save()
    return b


def simulate(actor, entity_id: int, board_id) -> WebApplication:
    ensure_perm(actor, ADMIN, entity_id=entity_id)
    if not CONNECTOR.provider(entity_id).demo:
        raise ValidationError({"demo": "La simulation n'existe qu'avec le fournisseur de démonstration."})
    b = JobBoard.objects.filter(pk=board_id, entity_id=entity_id).first()
    o = public_openings(entity_id).first()
    if b is None or o is None:
        raise ValidationError({"demo": "Il faut un site d'emploi et une offre publiée."})
    n = WebApplication.objects.filter(entity_id=entity_id).count() + 1
    return apply(entity_id, o.number, {"last_name": f"Candidat{n}", "first_names": "Démo",
                                       "email": f"candidat{n}.demo@example.org", "consent": "1", "source": b.code},
                 channel="demo")


def overview(actor, entity_id: int) -> dict:
    ensure_perm(actor, VIEW, entity_id=entity_id)
    admin = actor.is_superuser or has_perm(actor, ADMIN, entity_id=entity_id)
    return {
        "provider": CONNECTOR.provider(entity_id).code, "admin": admin,
        "careers_enabled": bool(conf("careers_enabled", entity_id)),
        "careers_url": f"{web_url()}/careers/{entity_id}",
        "jobs": [_job(o) for o in public_openings(entity_id)],
        "boards": [{"id": b.pk, "name": b.name, "code": b.code, "active": b.active, "pulls": b.pulls,
                    "last_pull": b.last_pull.isoformat() if b.last_pull else None,
                    "applications": WebApplication.objects.filter(board=b).count(),
                    "feed": f"/api/v1/recruitment_job_boards/feed/{b.token}.xml" if admin else None}
                   for b in JobBoard.objects.filter(entity_id=entity_id)],
        "received": [{"id": x.pk, "opening": x.opening_number, "board": x.board.name if x.board else "Page carrières",
                      "candidate": str(x.application.candidate) if x.application else "",
                      "application": x.application_id, "channel": x.channel, "at": x.received_at.isoformat()}
                     for x in WebApplication.objects.filter(entity_id=entity_id)
                     .select_related("board", "application__candidate")[:30]],
    }


def register() -> None:
    conn.register(CONNECTOR)
