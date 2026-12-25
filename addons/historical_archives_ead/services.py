"""EAD import with simulation, EAC-CPF export and import, journals."""
from __future__ import annotations

import re
from xml.etree import ElementTree as ET

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.text import slugify

from modules.historical_archives import interop
from modules.historical_archives.models import Creator, CreatorRelation, DescriptionUnit, IndexTerm, UnitIndex
from omni.core.activation import is_enabled
from omni.core.permissions import ensure_perm, has_perm

from . import oai
from .models import Harvest, ImportJob, OaiStamp

NAME = "historical_archives_ead"
M = "historical_archives"
EAC_NS = "urn:isbn:1-931666-33-4"
MAX_BYTES = 20 * 1024 * 1024
TERM_KIND = {"geogname": "place", "persname": "person", "corpname": "corporate", "famname": "person",
             "function": "function", "genreform": "genre", "subject": "subject", "occupation": "subject"}
CREATOR_KIND = {"corpname": "corporate", "persname": "person", "famname": "family"}
EAC_KIND = {"corporateBody": "corporate", "person": "person", "family": "family"}
REL_KIND = {"hierarchical": "hierarchical", "hierarchical-parent": "hierarchical", "hierarchical-child": "hierarchical",
            "temporal": "temporal", "temporal-earlier": "temporal", "temporal-later": "temporal",
            "family": "family", "associative": "associative"}


class _Rollback(Exception):
    pass


def _ready(actor, entity_id: int, perm: str) -> None:
    ensure_perm(actor, f"{M}.{perm}", entity_id=entity_id)
    if not is_enabled(NAME, entity_id):
        raise ValidationError({"entity": "Add-on EAD / OAI-PMH non installé pour cette entité."})


def _parse(xml: bytes) -> ET.Element:
    if not xml:
        raise ValidationError({"file": "Fichier vide."})
    if len(xml) > MAX_BYTES:
        raise ValidationError({"file": "Fichier trop volumineux (20 Mo au plus)."})
    if b"<!ENTITY" in xml:
        raise ValidationError({"file": "Les entités XML déclarées ne sont pas acceptées."})
    try:
        return ET.fromstring(xml)
    except ET.ParseError as e:
        raise ValidationError({"file": f"XML invalide : {e}"}) from None


s = interop._strip


def _all(el, name):
    return [x for x in el.iter() if s(x.tag) == name]


def _code(name: str, taken: set[str]) -> str:
    base = (slugify(name)[:34] or "terme").strip("-") or "terme"
    code, i = base, 2
    while code in taken:
        code, i = f"{base}-{i}", i + 1
    taken.add(code)
    return code


# ── EAD ──────────────────────────────────────────────────────────────────────────────────────────────────────
def _components(arch):
    """(element, unitid, origination name and tag, controlaccess terms) for the archdesc and every <c>."""
    out = []

    def walk(el):
        did = interop._find(el, "did")
        code = interop._text(interop._find(did, "unitid")) if did is not None else ""
        orig = interop._find(did, "origination") if did is not None else None
        name_el = next((x for x in orig if s(x.tag) in CREATOR_KIND), None) if orig is not None else None
        terms = []
        for ca in (x for x in el if s(x.tag) == "controlaccess"):
            for t in ca.iter():
                if s(t.tag) in TERM_KIND and (label := interop._text(t)):
                    terms.append((TERM_KIND[s(t.tag)], label[:150]))
        out.append({"el": el, "code": code, "creator": interop._text(orig) if orig is not None else "",
                    "creator_kind": CREATOR_KIND.get(s(name_el.tag), "corporate") if name_el is not None else "",
                    "terms": terms})
        dsc = interop._find(el, "dsc")
        container = dsc if dsc is not None and len(dsc) else el
        for c in container:
            if s(c.tag) == "c" or re.fullmatch(r"c\d\d", s(c.tag)):
                walk(c)
    walk(arch)
    return out


def import_ead(actor, entity_id: int, xml: bytes, *, parent_id: int | None, dry_run: bool,
               filename: str = "") -> dict:
    _ready(actor, entity_id, "add_descriptionunit")
    parent = None
    if parent_id:
        parent = DescriptionUnit.objects.filter(pk=parent_id, entity_id=entity_id).first()
        if parent is None:
            raise ValidationError({"parent": "Unité parente introuvable."})
    root = _parse(xml)
    arch = next((e for e in root.iter() if s(e.tag) == "archdesc"), None)
    if arch is None:
        raise ValidationError({"file": "Ce n'est pas un fichier EAD (pas d'archdesc)."})
    comps = _components(arch)
    codes = [c["code"] for c in comps]
    report = {"units": len(comps), "warnings": [], "errors": [], "creators_new": [], "terms_new": 0,
              "links": 0, "created": 0, "root": None}
    if missing := sum(1 for c in codes if not c):
        report["errors"].append(f"{missing} composant(s) sans cote (unitid).")
    dup_file = sorted({c for c in codes if c and codes.count(c) > 1})
    if dup_file:
        report["errors"].append("Cotes en double dans le fichier : " + ", ".join(dup_file[:10]))
    used = sorted(DescriptionUnit.objects.filter(entity_id=entity_id, reference_code__in=[c for c in codes if c])
                  .values_list("reference_code", flat=True))
    if used:
        report["errors"].append(f"{len(used)} cote(s) déjà utilisée(s) : " + ", ".join(used[:10]))
    creators = {}
    for c in comps:
        if c["creator"] and c["creator"] not in creators:
            creators[c["creator"]] = c["creator_kind"]
    known = set(Creator.objects.filter(entity_id=entity_id, name__in=list(creators)).values_list("name", flat=True))
    report["creators_new"] = [n for n in creators if n not in known]
    names = {(k, n) for c in comps for k, n in c["terms"]}
    existing = set(IndexTerm.objects.filter(entity_id=entity_id).values_list("kind", "name"))
    report["terms_new"] = len(names - existing)
    report["links"] = sum(len(set(c["terms"])) for c in comps)
    if not ensure_any(actor, entity_id, "add_creator") and report["creators_new"]:
        report["warnings"].append("Producteurs absents non créés (droit manquant) : rattachement ignoré.")

    ok = not report["errors"]
    if ok:
        try:
            with transaction.atomic():
                _write(actor, entity_id, xml, parent, comps, creators, known, report)
                if dry_run:
                    raise _Rollback
        except _Rollback:
            pass
        except ValidationError as e:
            ok = False
            report["errors"].append(" ".join(e.messages))
    job = ImportJob.objects.create(entity_id=entity_id, kind="ead", filename=filename[:255], dry_run=dry_run,
                                   ok=ok, report=report, user=actor)
    if not dry_run and ok and report["root"]:
        u = DescriptionUnit.objects.get(pk=report["root"])
        oai.restamp(u)
    return {"job": job.pk, "ok": ok, "dry_run": dry_run, **report}


def ensure_any(actor, entity_id: int, perm: str) -> bool:
    return has_perm(actor, f"{M}.{perm}", entity_id=entity_id)


def _write(actor, entity_id, xml, parent, comps, creators, known, report):
    if ensure_any(actor, entity_id, "add_creator"):
        taken = set(Creator.objects.filter(entity_id=entity_id).values_list("identifier", flat=True))
        for name in report["creators_new"]:
            Creator.objects.create(entity_id=entity_id, name=name[:255], kind=creators[name] or "corporate",
                                   identifier=_code(name, taken)[:40], created_by=actor)
    res = interop.import_ead(entity_id=entity_id, xml=xml, parent=parent, actor=actor)
    report["created"], report["root"] = res["created"], res["root"]
    units = dict(DescriptionUnit.objects.filter(entity_id=entity_id, reference_code__in=[c["code"] for c in comps])
                 .values_list("reference_code", "pk"))
    terms = {(t.kind, t.name): t for t in IndexTerm.objects.filter(entity_id=entity_id)}
    taken = {t.code for t in terms.values()}
    for c in comps:
        for kind, name in dict.fromkeys(c["terms"]):
            t = terms.get((kind, name))
            if t is None:
                t = terms[(kind, name)] = IndexTerm.objects.create(entity_id=entity_id, kind=kind, name=name,
                                                                   code=_code(name, taken), created_by=actor)
            UnitIndex.objects.get_or_create(entity_id=entity_id, unit_id=units[c["code"]], term=t,
                                            defaults={"created_by": actor})


def export_ead(actor, unit_id: int) -> tuple[bytes, str]:
    u = DescriptionUnit.objects.filter(pk=unit_id).select_related("level", "creator").first()
    if u is None:
        raise ValidationError({"unit": "Unité introuvable."})
    _ready(actor, u.entity_id, "view_descriptionunit")
    return interop.export_ead(u), f"{slugify(u.reference_code) or 'ead'}.xml"


# ── EAC-CPF ──────────────────────────────────────────────────────────────────────────────────────────────────
def _e(parent, tag, text=None, **attrs):
    el = ET.SubElement(parent, f"{{{EAC_NS}}}{tag}", {k: str(v) for k, v in attrs.items() if v})
    if text:
        el.text = str(text)
    return el


def _paras(parent, tag, text):
    if text:
        box = _e(parent, tag)
        for chunk in [p.strip() for p in text.split("\n\n") if p.strip()]:
            _e(box, "p", chunk)


def export_eac(actor, creator_id: int) -> tuple[bytes, str]:
    c = Creator.objects.filter(pk=creator_id).first()
    if c is None:
        raise ValidationError({"creator": "Producteur introuvable."})
    _ready(actor, c.entity_id, "view_creator")
    ET.register_namespace("", EAC_NS)
    root = ET.Element(f"{{{EAC_NS}}}eac-cpf")
    ctl = _e(root, "control")
    _e(ctl, "recordId", c.identifier)
    _e(ctl, "maintenanceStatus", "revised")
    _e(_e(ctl, "maintenanceAgency"), "agencyName", "Omni")
    if c.sources:
        _e(_e(_e(ctl, "sources"), "source"), "sourceEntry", c.sources[:500])
    cpf = _e(root, "cpfDescription")
    ident = _e(cpf, "identity")
    _e(ident, "entityType", {"corporate": "corporateBody"}.get(c.kind, c.kind))
    _e(_e(ident, "nameEntry", localType="authorized"), "part", c.name)
    for other in [x.strip() for x in re.split(r"[;\n]", c.other_names or "") if x.strip()]:
        _e(_e(ident, "nameEntry", localType="alternative"), "part", other)
    desc = _e(cpf, "description")
    if c.dates_of_existence:
        _e(_e(desc, "existDates"), "dateRange").text = c.dates_of_existence
    for place in [x.strip() for x in re.split(r"[;\n]", c.places or "") if x.strip()]:
        _e(_e(desc, "place"), "placeEntry", place)
    if c.legal_status:
        _e(_e(desc, "legalStatus"), "term", c.legal_status)
    if c.functions:
        _e(_e(desc, "function"), "descriptiveNote").append(_mk_p(c.functions))
    if c.mandates:
        _e(_e(desc, "mandate"), "descriptiveNote").append(_mk_p(c.mandates))
    _paras(desc, "structureOrGenealogy", c.internal_structure)
    _paras(desc, "biogHist", c.history)
    rels = list(c.relations.select_related("related"))
    if rels:
        box = _e(cpf, "relations")
        for r in rels:
            rel = _e(box, "cpfRelation", cpfRelationType=r.kind)
            _e(rel, "relationEntry", r.related.name)
            if r.dates:
                _e(rel, "dateRange").text = r.dates
            if r.description:
                _e(_e(rel, "descriptiveNote"), "p", r.description)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True), f"{slugify(c.identifier) or 'eac'}.xml"


def _mk_p(text: str) -> ET.Element:
    p = ET.Element(f"{{{EAC_NS}}}p")
    p.text = text
    return p


def _first(el, *path):
    for name in path:
        if el is None:
            return None
        el = next((x for x in el if s(x.tag) == name), None)
    return el


def _kids(el) -> list:
    return list(el) if el is not None else []


def _txt(el) -> str:
    return interop._text(el)


def _paras_in(el) -> str:
    if el is None:
        return ""
    ps = [interop._text(p) for p in el.iter() if s(p.tag) == "p"]
    return "\n\n".join(p for p in ps if p) or interop._text(el)


def _eac_record(el) -> dict:
    ctl, cpf = _first(el, "control"), _first(el, "cpfDescription")
    ident, desc = _first(cpf, "identity"), _first(cpf, "description")
    names = [x for x in _kids(ident) if s(x.tag) == "nameEntry"]
    def name_of(n):  # noqa: E306
        parts = [interop._text(p) for p in n if s(p.tag) == "part"]
        return ", ".join(p for p in parts if p)
    auth = next((n for n in names if n.get("localType") in ("authorized", None)), names[0] if names else None)
    others = [name_of(n) for n in names if n is not auth]
    rels = []
    for r in _all(cpf, "cpfRelation") if cpf is not None else []:
        rels.append({"kind": REL_KIND.get(r.get("cpfRelationType", ""), "associative"),
                     "name": _txt(_first(r, "relationEntry")), "dates": _txt(_first(r, "dateRange"))[:100],
                     "description": _txt(_first(r, "descriptiveNote"))[:255]})
    return {
        "identifier": _txt(_first(ctl, "recordId"))[:40],
        "kind": EAC_KIND.get(_txt(_first(ident, "entityType")), "corporate"),
        "name": (name_of(auth) if auth is not None else "")[:255],
        "other_names": "; ".join(o for o in others if o)[:500],
        "dates_of_existence": _txt(_first(desc, "existDates"))[:100],
        "places": "; ".join(_txt(p) for p in _all(desc, "placeEntry") if _txt(p))[:300] if desc is not None else "",
        "legal_status": _txt(_first(desc, "legalStatus"))[:150],
        "functions": "\n\n".join(_paras_in(f) for f in _kids(desc) if s(f.tag) in ("function", "functions")),
        "mandates": "\n\n".join(_paras_in(f) for f in _kids(desc) if s(f.tag) in ("mandate", "mandates")),
        "internal_structure": _paras_in(_first(desc, "structureOrGenealogy")),
        "history": _paras_in(_first(desc, "biogHist")),
        "sources": "; ".join(_txt(x) for x in _all(ctl, "sourceEntry"))[:2000] if ctl is not None else "",
        "relations": rels,
    }


FIELDS = ["kind", "name", "other_names", "dates_of_existence", "places", "legal_status", "functions", "mandates",
          "internal_structure", "history", "sources"]


def import_eac(actor, entity_id: int, xml: bytes, *, dry_run: bool, filename: str = "") -> dict:
    _ready(actor, entity_id, "add_creator")
    root = _parse(xml)
    records = [root] if s(root.tag) == "eac-cpf" else [x for x in root.iter() if s(x.tag) == "eac-cpf"]
    if not records:
        raise ValidationError({"file": "Ce n'est pas un fichier EAC-CPF (pas d'élément eac-cpf)."})
    report = {"records": len(records), "created": [], "updated": [], "relations": 0, "errors": [], "warnings": []}
    parsed = []
    for i, r in enumerate(records, 1):
        d = _eac_record(r)
        if not d["identifier"] or not d["name"]:
            report["errors"].append(f"Notice {i} : recordId ou nom absent.")
        parsed.append(d)
    ok = not report["errors"]
    may_edit = has_perm(actor, f"{M}.change_creator", entity_id=entity_id)
    if ok:
        try:
            with transaction.atomic():
                by_id = {}
                for d in parsed:
                    c = Creator.objects.filter(entity_id=entity_id, identifier=d["identifier"]).first()
                    if c is not None and not may_edit:
                        report["warnings"].append(f"{d['identifier']} existe déjà : non modifié (droit manquant).")
                        by_id[d["identifier"]] = c
                        continue
                    if c is None:
                        c = Creator(entity_id=entity_id, identifier=d["identifier"], created_by=actor)
                        report["created"].append(d["identifier"])
                    else:
                        report["updated"].append(d["identifier"])
                        c.updated_by = actor
                    for f in FIELDS:
                        setattr(c, f, d[f])
                    c.full_clean(exclude=["entity", "contact"])
                    c.save()
                    by_id[d["identifier"]] = c
                for d in parsed:
                    c = by_id[d["identifier"]]
                    for r in d["relations"]:
                        other = Creator.objects.filter(entity_id=entity_id, name=r["name"]).exclude(pk=c.pk).first()
                        if other is None:
                            report["warnings"].append(f"Relation vers « {r['name']} » ignorée : producteur inconnu.")
                            continue
                        _, made = CreatorRelation.objects.get_or_create(
                            entity_id=entity_id, creator=c, related=other, kind=r["kind"],
                            defaults={"dates": r["dates"], "description": r["description"], "created_by": actor})
                        report["relations"] += int(made)
                if dry_run:
                    raise _Rollback
        except _Rollback:
            pass
        except ValidationError as e:
            ok = False
            report["errors"].append(" ".join(e.messages))
    job = ImportJob.objects.create(entity_id=entity_id, kind="eac", filename=filename[:255], dry_run=dry_run, ok=ok,
                                   report=report, user=actor)
    return {"job": job.pk, "ok": ok, "dry_run": dry_run, **report}


# ── overview ─────────────────────────────────────────────────────────────────────────────────────────────────
def overview(actor, entity_id: int) -> dict:
    _ready(actor, entity_id, "view_descriptionunit")
    oai.backfill(entity_id)
    stamps = OaiStamp.objects.filter(entity_id=entity_id)
    harvests = Harvest.objects.filter(entity_id=entity_id)
    fonds = DescriptionUnit.objects.filter(entity_id=entity_id, parent__isnull=True, archived_at__isnull=True)
    return {
        "oai": {"enabled": oai.open_repository(entity_id), "records": stamps.filter(deleted=False).count(),
                "deleted": stamps.filter(deleted=True).count(), "harvests": harvests.count(),
                "last": [{"verb": h.verb, "prefix": h.prefix, "returned": h.returned, "error": h.error,
                          "at": h.at.isoformat()} for h in harvests[:8]]},
        "fonds": [{"id": u.pk, "reference_code": u.reference_code, "title": u.title, "status": u.status}
                  for u in fonds.order_by("reference_code")[:200]],
        "creators": [{"id": c.pk, "identifier": c.identifier, "name": c.name}
                     for c in Creator.objects.filter(entity_id=entity_id, archived_at__isnull=True)
                     .order_by("name")[:200]],
        "jobs": [{"id": j.pk, "kind": j.kind, "filename": j.filename, "dry_run": j.dry_run, "ok": j.ok,
                  "report": j.report, "user": str(j.user) if j.user_id else "", "at": j.at.isoformat()}
                 for j in ImportJob.objects.filter(entity_id=entity_id)[:20]],
    }
