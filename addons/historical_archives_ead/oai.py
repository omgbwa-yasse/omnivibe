"""OAI-PMH 2.0 repository of the units the portal shows (RG40): oai_dc and oai_ead, sets by fonds."""
from __future__ import annotations

import base64
import datetime as dt
import json
from xml.etree import ElementTree as ET

from django.utils import timezone

from modules.historical_archives import interop
from modules.historical_archives import services as ha
from modules.historical_archives.models import DescriptionUnit
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

NAME = "historical_archives_ead"
OAI = "http://www.openarchives.org/OAI/2.0/"
DC = "http://purl.org/dc/elements/1.1/"
OAI_DC = "http://www.openarchives.org/OAI/2.0/oai_dc/"
XSI = "http://www.w3.org/2001/XMLSchema-instance"
FORMATS = {
    "oai_dc": ("http://www.openarchives.org/OAI/2.0/oai_dc.xsd", OAI_DC),
    "oai_ead": ("https://www.loc.gov/ead/ead.xsd", interop.EAD_NS),
}
VERBS = {"Identify", "ListMetadataFormats", "ListSets", "ListIdentifiers", "ListRecords", "GetRecord"}
ARGS = {
    "Identify": (set(), set()),
    "ListMetadataFormats": (set(), {"identifier"}),
    "ListSets": (set(), {"resumptionToken"}),
    "ListIdentifiers": ({"metadataPrefix"}, {"from", "until", "set", "resumptionToken"}),
    "ListRecords": ({"metadataPrefix"}, {"from", "until", "set", "resumptionToken"}),
    "GetRecord": ({"identifier", "metadataPrefix"}, set()),
}


class OaiError(Exception):
    def __init__(self, code: str, text: str):
        super().__init__(text)
        self.code, self.text = code, text


def conf(key: str, entity_id: int):
    return get_setting(NAME, key, entity=entity_id)


def open_repository(entity_id: int) -> bool:
    return is_enabled(NAME, entity_id) and bool(conf("oai_enabled", entity_id))


# ── what harvesters may see ──────────────────────────────────────────────────────────────────────────────────
def visible(u: DescriptionUnit) -> bool:
    if u.status != "published" or u.archived_at or not ha.is_open(u):
        return False
    node = u.parent
    while node is not None:
        if node.status != "published" or node.archived_at:
            return False
        node = node.parent
    return True


def top(u: DescriptionUnit) -> DescriptionUnit:
    while u.parent_id:
        u = u.parent
    return u


def restamp(u: DescriptionUnit, now=None) -> None:
    """A unit changed: new datestamp for it and its descendants (their visibility follows the ancestors)."""
    if not is_enabled(NAME, u.entity_id):
        return
    now = now or timezone.now()
    todo = [u]
    while todo:
        x = todo.pop()
        shown = visible(x)
        stamp = OaiStampModel().objects.filter(unit_id=x.pk).first()
        if stamp is None and shown:
            OaiStampModel().objects.create(entity_id=x.entity_id, unit_id=x.pk, set_spec=f"fonds:{top(x).pk}",
                                           datestamp=now, deleted=False)
        elif stamp is not None:
            stamp.datestamp, stamp.deleted, stamp.set_spec = now, not shown, f"fonds:{top(x).pk}"
            stamp.save()
        todo.extend(x.children.all())


def backfill(entity_id: int) -> int:
    """Visible units never stamped (published before the add-on was installed)."""
    Stamp = OaiStampModel()
    known = set(Stamp.objects.filter(entity_id=entity_id).values_list("unit_id", flat=True))
    now, n = timezone.now(), 0
    for u in DescriptionUnit.objects.filter(entity_id=entity_id, status="published", archived_at__isnull=True):
        if u.pk not in known and visible(u):
            Stamp.objects.create(entity_id=entity_id, unit_id=u.pk, set_spec=f"fonds:{top(u).pk}", datestamp=now)
            n += 1
    return n


def OaiStampModel():  # noqa: N802 — late import, models import this module through the signal
    from .models import OaiStamp
    return OaiStamp


# ── XML helpers ──────────────────────────────────────────────────────────────────────────────────────────────
def _q(tag: str) -> str:
    return f"{{{OAI}}}{tag}"


def _sub(parent, tag, text=None, **attrs):
    el = ET.SubElement(parent, tag, {k: str(v) for k, v in attrs.items() if v not in (None, "")})
    if text is not None:
        el.text = str(text)
    return el


def _iso(t: dt.datetime) -> str:
    return t.astimezone(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_date(raw: str, end: bool) -> dt.datetime:
    try:
        if len(raw) == 10:
            d = dt.datetime.fromisoformat(raw)
            if end:
                d = d.replace(hour=23, minute=59, second=59)
        elif len(raw) == 20 and raw.endswith("Z"):
            d = dt.datetime.fromisoformat(raw[:-1])
        else:
            raise ValueError
    except ValueError:
        raise OaiError("badArgument", f"Date invalide : {raw}") from None
    return d.replace(tzinfo=dt.UTC)


def identifier(entity_id: int, unit_id: int) -> str:
    return f"oai:omni:{entity_id}:{unit_id}"


def _unit_id(entity_id: int, ident: str) -> int:
    prefix = f"oai:omni:{entity_id}:"
    if not ident.startswith(prefix) or not ident[len(prefix):].isdigit():
        raise OaiError("idDoesNotExist", f"Identifiant inconnu : {ident}")
    return int(ident[len(prefix):])


def _token(state: dict) -> str:
    return base64.urlsafe_b64encode(json.dumps(state, separators=(",", ":")).encode()).decode().rstrip("=")


def _untoken(raw: str) -> dict:
    try:
        state = json.loads(base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)))
        assert isinstance(state, dict) and isinstance(state.get("o"), int)
        return state
    except Exception:
        raise OaiError("badResumptionToken", "Jeton de reprise invalide.") from None


# ── metadata ─────────────────────────────────────────────────────────────────────────────────────────────────
def dc(parent, u: DescriptionUnit, base_url: str):
    ET.register_namespace("oai_dc", OAI_DC)
    ET.register_namespace("dc", DC)
    rec = ET.SubElement(parent, f"{{{OAI_DC}}}dc",
                        {f"{{{XSI}}}schemaLocation": f"{OAI_DC} http://www.openarchives.org/OAI/2.0/oai_dc.xsd"})
    rows = [("identifier", u.reference_code), ("identifier", f"{base_url}/unit/{u.pk}" if base_url else ""),
            ("title", u.title), ("date", u.date_text), ("creator", u.creator.name if u.creator_id else ""),
            ("description", u.scope_content), ("format", u.extent), ("language", u.language),
            ("type", u.level.name), ("rights", u.access_note or u.reproduction_conditions),
            ("relation", u.parent.reference_code if u.parent_id else "")]
    rows += [("subject" if e.term.kind != "place" else "coverage", e.term.name)
             for e in u.index_entries.select_related("term")]
    for tag, value in rows:
        if value:
            ET.SubElement(rec, f"{{{DC}}}{tag}").text = value


def ead(parent, u: DescriptionUnit):
    """One component as a small EAD document (the full tree stays available through the export)."""
    ET.register_namespace("", interop.EAD_NS)
    n = interop.EAD_NS
    root = ET.SubElement(parent, f"{{{n}}}ead")
    header = ET.SubElement(root, f"{{{n}}}eadheader")
    ET.SubElement(header, f"{{{n}}}eadid").text = u.reference_code
    fd = ET.SubElement(ET.SubElement(header, f"{{{n}}}filedesc"), f"{{{n}}}titlestmt")
    ET.SubElement(fd, f"{{{n}}}titleproper").text = u.title
    arch = ET.SubElement(root, f"{{{n}}}archdesc", level=interop.LEVELS.get(u.level.code, "otherlevel"))
    interop._did(arch, u)
    interop._texts(arch, u)
    for el in root.iter():           # interop writes plain tags: put them in the EAD namespace
        if not el.tag.startswith("{"):
            el.tag = f"{{{n}}}{el.tag}"


# ── the protocol ─────────────────────────────────────────────────────────────────────────────────────────────
def handle(entity_id: int, params: dict, base_url: str = "", portal_url: str = "") -> tuple[bytes, dict]:
    """Answer one request. Returns the XML and a note for the journal (verb, prefix, returned, error)."""
    ET.register_namespace("", OAI)
    root = ET.Element(_q("OAI-PMH"), {f"{{{XSI}}}schemaLocation": f"{OAI} http://www.openarchives.org/OAI/2.0/OAI-PMH.xsd"})
    _sub(root, _q("responseDate"), _iso(timezone.now()))
    verb = params.get("verb", "")
    req = _sub(root, _q("request"), base_url)
    note = {"verb": verb[:20], "prefix": params.get("metadataPrefix", "")[:20], "returned": 0, "error": ""}
    try:
        if verb not in VERBS:
            raise OaiError("badVerb", "Verbe absent ou inconnu.")
        need, may = ARGS[verb]
        given = set(params) - {"verb"}
        if "resumptionToken" in given and given != {"resumptionToken"}:
            raise OaiError("badArgument", "Le jeton de reprise s'emploie seul.")
        if "resumptionToken" not in given and (need - given or given - need - may):
            raise OaiError("badArgument", "Arguments manquants ou en trop.")
        for k, v in params.items():
            req.set(k, v)
        body = _sub(root, _q(verb))
        note["returned"] = VERB_FN[verb](body, entity_id, params, {"base": base_url, "portal": portal_url})
    except OaiError as e:
        for child in list(root):
            if child.tag == _q(verb):
                root.remove(child)
        if e.code in ("badVerb", "badArgument"):
            req.attrib.clear()
        _sub(root, _q("error"), e.text, code=e.code)
        note["error"] = e.code
    return ET.tostring(root, encoding="utf-8", xml_declaration=True), note


def _identify(body, entity_id, params, ctx):
    from omni.core.models import Entity
    ent = Entity.objects.filter(pk=entity_id).first()
    first = OaiStampModel().objects.filter(entity_id=entity_id).order_by("datestamp").first()
    _sub(body, _q("repositoryName"), conf("repository_name", entity_id) or (ent.name if ent else "Omni"))
    _sub(body, _q("baseURL"), ctx["base"])
    _sub(body, _q("protocolVersion"), "2.0")
    _sub(body, _q("adminEmail"), conf("admin_email", entity_id) or "archives@example.org")
    _sub(body, _q("earliestDatestamp"), _iso(first.datestamp if first else timezone.now()))
    _sub(body, _q("deletedRecord"), "persistent")
    _sub(body, _q("granularity"), "YYYY-MM-DDThh:mm:ssZ")
    return 1


def _formats(body, entity_id, params, ctx):
    if ident := params.get("identifier"):
        _record_unit(entity_id, ident)
    for prefix, (schema, ns) in FORMATS.items():
        f = _sub(body, _q("metadataFormat"))
        _sub(f, _q("metadataPrefix"), prefix)
        _sub(f, _q("schema"), schema)
        _sub(f, _q("metadataNamespace"), ns)
    return len(FORMATS)


def _sets(body, entity_id, params, ctx):
    fonds = [u for u in DescriptionUnit.objects.filter(entity_id=entity_id, parent__isnull=True, status="published",
                                                       archived_at__isnull=True).order_by("reference_code")
             if visible(u)]
    if not fonds:
        raise OaiError("noSetHierarchy", "Aucun fonds publié.")
    for u in fonds:
        s = _sub(body, _q("set"))
        _sub(s, _q("setSpec"), f"fonds:{u.pk}")
        _sub(s, _q("setName"), f"{u.reference_code} — {u.title}")
    return len(fonds)


def _record_unit(entity_id: int, ident: str):
    uid = _unit_id(entity_id, ident)
    stamp = OaiStampModel().objects.filter(entity_id=entity_id, unit_id=uid).first()
    if stamp is None:
        raise OaiError("idDoesNotExist", f"Identifiant inconnu : {ident}")
    return stamp


def _header(parent, entity_id, stamp, deleted: bool):
    h = _sub(parent, _q("header"), status="deleted" if deleted else None)
    _sub(h, _q("identifier"), identifier(entity_id, stamp.unit_id))
    _sub(h, _q("datestamp"), _iso(stamp.datestamp))
    if stamp.set_spec:
        _sub(h, _q("setSpec"), stamp.set_spec)


def _live(stamp):
    """The unit and whether harvesters may still see it (visibility can change without a save: opening date)."""
    u = (DescriptionUnit.objects.filter(pk=stamp.unit_id).select_related("level", "creator", "parent").first())
    return u, (u is not None and visible(u))


def _record(parent, entity_id, stamp, prefix, ctx, with_metadata=True):
    u, shown = _live(stamp)
    rec = _sub(parent, _q("record")) if with_metadata else parent
    _header(rec, entity_id, stamp, not shown)
    if with_metadata and shown:
        md = _sub(rec, _q("metadata"))
        dc(md, u, ctx["portal"]) if prefix == "oai_dc" else ead(md, u)


def _list(body, entity_id, params, ctx, records: bool):
    if raw := params.get("resumptionToken"):
        state = _untoken(raw)
    else:
        state = {"m": params["metadataPrefix"], "f": params.get("from", ""), "u": params.get("until", ""),
                 "s": params.get("set", ""), "o": 0}
    if state.get("m") not in FORMATS:
        raise OaiError("cannotDisseminateFormat", f"Format inconnu : {state.get('m')}")
    if state["f"] and state["u"] and len(state["f"]) != len(state["u"]):
        raise OaiError("badArgument", "from et until doivent avoir la même précision.")
    qs = OaiStampModel().objects.filter(entity_id=entity_id)
    if state["f"]:
        qs = qs.filter(datestamp__gte=_parse_date(state["f"], False))
    if state["u"]:
        qs = qs.filter(datestamp__lte=_parse_date(state["u"], True))
    if state["s"]:
        if not state["s"].startswith("fonds:"):
            raise OaiError("badArgument", f"Ensemble inconnu : {state['s']}")
        qs = qs.filter(set_spec=state["s"])
    total = qs.count()
    size = int(conf("page_size", entity_id) or 100)
    page = list(qs.order_by("datestamp", "unit_id")[state["o"]:state["o"] + size])
    if not page:
        raise OaiError("noRecordsMatch", "Aucune notice ne correspond.")
    for stamp in page:
        if records:
            _record(body, entity_id, stamp, state["m"], ctx)
        else:
            _header(body, entity_id, stamp, not _live(stamp)[1])
    nxt = state["o"] + len(page)
    if nxt < total or "resumptionToken" in params:
        _sub(body, _q("resumptionToken"), _token({**state, "o": nxt}) if nxt < total else "",
             completeListSize=total, cursor=state["o"])
    return len(page)


def _get(body, entity_id, params, ctx):
    if params["metadataPrefix"] not in FORMATS:
        raise OaiError("cannotDisseminateFormat", f"Format inconnu : {params['metadataPrefix']}")
    _record(body, entity_id, _record_unit(entity_id, params["identifier"]), params["metadataPrefix"], ctx)
    return 1


VERB_FN = {
    "Identify": _identify,
    "ListMetadataFormats": _formats,
    "ListSets": _sets,
    "ListIdentifiers": lambda b, e, p, u: _list(b, e, p, u, False),
    "ListRecords": lambda b, e, p, u: _list(b, e, p, u, True),
    "GetRecord": _get,
}
