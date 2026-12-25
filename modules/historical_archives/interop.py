"""Interoperability (T9, SD12): EAD 2002 export and import of a finding aid, Dublin Core export,
EAC-CPF export of a creator. Round trip EAD → units → EAD keeps codes, titles, levels, dates and texts."""

from __future__ import annotations

import datetime as dt
from xml.etree import ElementTree as ET

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.vertical import require

from .models import Creator, DescriptionLevel, DescriptionUnit

EAD_NS = "urn:isbn:1-931666-22-9"
LEVELS = {"fonds": "fonds", "subfonds": "subfonds", "series": "series", "subseries": "subseries",
          "file": "file", "item": "item"}
# ISAD(G) element → EAD tag (text elements carried as <tag><p>…</p></tag>)
TEXTS = [("scope_content", "scopecontent"), ("admin_history", "bioghist"), ("archival_history", "custodhist"),
         ("appraisal", "appraisal"), ("accruals", "accruals"), ("arrangement", "arrangement"),
         ("access_note", "accessrestrict"), ("reproduction_conditions", "userestrict"),
         ("physical_characteristics", "phystech"), ("finding_aids", "otherfindaid"),
         ("originals_location", "originalsloc"), ("copies_location", "altformavail"),
         ("related_units", "relatedmaterial"), ("publication_note", "bibliography"), ("note", "odd"),
         ("archivist_note", "processinfo")]


def _sub(parent, tag, text=None, **attrs):
    el = ET.SubElement(parent, tag, {k: str(v) for k, v in attrs.items() if v not in (None, "")})
    if text:
        el.text = str(text)
    return el


def _did(parent, u: DescriptionUnit):
    did = _sub(parent, "did")
    _sub(did, "unitid", u.reference_code)
    _sub(did, "unittitle", u.title)
    normal = "/".join(d.isoformat() for d in (u.date_start, u.date_end) if d)
    if u.date_text or normal:
        _sub(did, "unitdate", u.date_text or normal, normal=normal)
    if u.extent:
        _sub(_sub(did, "physdesc"), "extent", u.extent)
    if u.creator_id:
        _sub(_sub(did, "origination"), "corpname" if u.creator.kind == "corporate" else
             "persname" if u.creator.kind == "person" else "famname", u.creator.name)
    if u.language:
        _sub(_sub(did, "langmaterial"), "language", u.language)
    for c in u.carriers.select_related("container", "medium_type"):
        if c.container_id:
            _sub(did, "container", c.container.code, type=c.medium_type.name)
    for o in u.digital_objects.all():
        _sub(did, "dao", href=f"omni:{o.sha256}", title=o.filename)


def _texts(parent, u):
    for field, tag in TEXTS:
        if value := getattr(u, field):
            _sub(_sub(parent, tag), "p", value)
    terms = list(u.index_entries.select_related("term"))
    if terms:
        ca = _sub(parent, "controlaccess")
        for e in terms:
            tag = {"place": "geogname", "person": "persname", "corporate": "corpname", "function": "function",
                   "genre": "genreform"}.get(e.term.kind, "subject")
            _sub(ca, tag, e.term.name, authfilenumber=e.term.code)


def export_ead(unit: DescriptionUnit) -> bytes:
    ET.register_namespace("", EAD_NS)
    ead = ET.Element("ead", xmlns=EAD_NS)
    header = _sub(ead, "eadheader")
    _sub(header, "eadid", unit.reference_code)
    fd = _sub(header, "filedesc")
    _sub(_sub(fd, "titlestmt"), "titleproper", unit.title)
    _sub(_sub(header, "profiledesc"), "creation", timezone.now().isoformat(timespec="seconds"))
    arch = _sub(ead, "archdesc", level=LEVELS.get(unit.level.code, "otherlevel"))
    _did(arch, unit)
    _texts(arch, unit)

    def children(parent_el, u):
        kids = list(u.children.select_related("level", "creator").order_by("order", "reference_code"))
        if not kids:
            return
        dsc = parent_el if parent_el.tag == "c" else _sub(parent_el, "dsc")
        for k in kids:
            c = _sub(dsc, "c", level=LEVELS.get(k.level.code, "otherlevel"), id=f"u{k.pk}")
            _did(c, k)
            _texts(c, k)
            children(c, k)
    children(arch, unit)
    return ET.tostring(ead, encoding="utf-8", xml_declaration=True)


def _strip(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _find(el, name):
    return next((c for c in el if _strip(c.tag) == name), None)


def _text(el) -> str:
    return " ".join(t.strip() for t in el.itertext() if t.strip()) if el is not None else ""


@transaction.atomic
def import_ead(*, entity_id: int, xml: bytes | str, parent: DescriptionUnit | None, actor) -> dict:
    """Create the units of an EAD file (under `parent`, or as a new fonds). Errors are reported; nothing is
    written when one unit fails (simulation-safe: the whole import is one transaction)."""
    try:
        root = ET.fromstring(xml.encode() if isinstance(xml, str) else xml)
    except ET.ParseError as e:
        require(False, "RG27", _("Invalid XML: %(e)s") % {"e": e})
    arch = next((e for e in root.iter() if _strip(e.tag) == "archdesc"), None)
    require(arch is not None, "RG27", _("This is not an EAD file (no archdesc)."))
    levels = {lv.code: lv for lv in DescriptionLevel.objects.filter(entity_id=entity_id)}
    created = []

    def make(el, parent_unit):
        did = _find(el, "did")
        code = _text(_find(did, "unitid")) if did is not None else ""
        require(bool(code), "RG27", _("A component has no unitid."))
        level = levels.get(el.get("level", ""), None) or (
            levels.get("file") if parent_unit is not None else levels.get("fonds"))
        date_el = _find(did, "unitdate")
        start = end = None
        if date_el is not None and (normal := date_el.get("normal")):
            parts = normal.split("/")
            try:
                start = dt.date.fromisoformat(parts[0]) if parts[0] else None
                end = dt.date.fromisoformat(parts[-1]) if parts[-1] else None
            except ValueError:
                start = end = None
        origination = _find(did, "origination")
        creator = None
        if origination is not None and (name := _text(origination)):
            creator = Creator.objects.filter(entity_id=entity_id, name=name).first()
        phys = _find(did, "physdesc")
        u = DescriptionUnit(entity_id=entity_id, parent=parent_unit, level=level, reference_code=code,
                            title=_text(_find(did, "unittitle")) or code, date_text=_text(date_el),
                            date_start=start, date_end=end, extent=_text(phys), creator=creator,
                            language=_text(_find(did, "langmaterial")), created_by=actor)
        for field, tag in TEXTS:
            if (t := _find(el, tag)) is not None:
                setattr(u, field, _text(t))
        from .services import validate_unit
        validate_unit(u)
        u.save()
        created.append(u.pk)
        container = _find(el, "dsc") or el
        for c in container:
            if _strip(c.tag) == "c" or _strip(c.tag).startswith("c0"):
                make(c, u)
        return u

    top = make(arch, parent)
    return {"created": len(created), "root": top.pk}


def export_dublin_core(units) -> bytes:
    """OAI-DC records of published units (portal harvesting)."""
    dc_ns, oai = "http://purl.org/dc/elements/1.1/", "http://www.openarchives.org/OAI/2.0/oai_dc/"
    ET.register_namespace("dc", dc_ns)
    ET.register_namespace("oai_dc", oai)
    root = ET.Element("records")
    for u in units:
        rec = ET.SubElement(root, f"{{{oai}}}dc")
        for tag, value in (("identifier", u.reference_code), ("title", u.title), ("date", u.date_text),
                           ("creator", u.creator.name if u.creator_id else ""), ("description", u.scope_content),
                           ("format", u.extent), ("language", u.language), ("type", u.level.name),
                           ("rights", u.access_note)):
            if value:
                ET.SubElement(rec, f"{{{dc_ns}}}{tag}").text = value
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def export_eac(creator: Creator) -> bytes:
    """EAC-CPF 2010 record of a creator (ISAAR(CPF))."""
    ns = "urn:isbn:1-931666-33-4"
    ET.register_namespace("", ns)
    root = ET.Element("eac-cpf", xmlns=ns)
    control = _sub(root, "control")
    _sub(control, "recordId", creator.identifier)
    desc = _sub(_sub(root, "cpfDescription"), "identity")
    _sub(desc, "entityType", {"corporate": "corporateBody"}.get(creator.kind, creator.kind))
    _sub(_sub(desc, "nameEntry"), "part", creator.name)
    body = _sub(root.find("cpfDescription"), "description")
    if creator.dates_of_existence:
        _sub(_sub(body, "existDates"), "dateRange", creator.dates_of_existence)
    if creator.history:
        _sub(_sub(body, "biogHist"), "p", creator.history)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)
