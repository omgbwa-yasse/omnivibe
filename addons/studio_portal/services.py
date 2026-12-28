"""Studio objects on the client portal: each contact sees the records linked to them and may file requests.

No module changes: the add-on adds a section and a form to the portal (addons/portal), and creates the records
through the Studio services (create_record) with the portal's technical account, as the other portal add-ons do.

RG01 — a contact sees only the records whose contact field is them (link to their contact, or their e-mail).
RG02 — only the fields chosen are shown, never a personal field (is_personal) of the object.
RG03 — a request from the portal creates a record of the object with the contact filled in; the object's own
rules, numbering and checks apply.
RG04 — the contact field must be a link to omni_contacts.contact or an e-mail field of the object.
"""
from __future__ import annotations

from modules.studio import services as studio
from modules.studio.models import FieldDefinition, StudioRecord
from omni.core.activation import is_enabled
from omni.sector import RuleError

from .models import Exposure

KIND = "studio_portal"
FORM = "studio_portal_request"


def _fields(obj) -> dict:
    return {f.code: f for f in obj.fields.filter(is_archived=False)}


def validate(e: Exposure) -> None:
    fields = _fields(e.object)
    f = fields.get(e.contact_field)
    if f is None or not (f.type == FieldDefinition.Type.EMAIL or (f.type == FieldDefinition.Type.RELATION
                                                                    and f.target.lower() == "omni_contacts.contact")):
        raise RuleError("RG04", "Choisissez un champ lien vers le contact, ou un champ e-mail.", field="contact_field")
    if e.object.module.entity_id != e.entity_id:
        raise RuleError("RG01", "Cet objet n'appartient pas à l'entité.", field="object")
    for name in ("subject_field", "details_field", "status_field"):
        code = getattr(e, name)
        if code and code not in fields:
            raise RuleError("RG03", f"Champ « {code} » inconnu sur l'objet.", field=name)
    if e.allow_create and not e.subject_field:
        raise RuleError("RG03", "Indiquez le champ qui reçoit l'objet de la demande.", field="subject_field")


def _mine(e: Exposure, contact):
    f = _fields(e.object)[e.contact_field]
    value = (contact.email or "").strip().lower() if f.type == FieldDefinition.Type.EMAIL else str(contact.pk)
    if not value:
        return StudioRecord.objects.none()
    qs = StudioRecord.objects.filter(object=e.object, entity_id=e.entity_id, archived_at__isnull=True)
    if f.type == FieldDefinition.Type.EMAIL:
        return qs.filter(**{f"data__{e.contact_field}__iexact": value})
    return qs.filter(**{f"data__{e.contact_field}": value})


def _shown(e: Exposure) -> list[FieldDefinition]:
    fields = _fields(e.object)
    codes = e.shown_fields or [c for c, f in fields.items() if f.show_in_list]
    return [fields[c] for c in codes if c in fields and not fields[c].is_personal and c != e.contact_field]


def section(contact) -> list[dict]:
    if not is_enabled("studio_portal", contact.entity_id):
        return []
    out = []
    for e in Exposure.objects.filter(entity_id=contact.entity_id, is_active=True).select_related("object"):
        shown = _shown(e)
        rows = []
        for r in _mine(e, contact).order_by("-created_at")[:100]:
            details = " · ".join(f"{f.label} : {r.data.get(f.code)}" for f in shown
                                 if r.data.get(f.code) not in (None, "") and f.code != e.status_field)
            title = r.data.get(e.object.title_field) if e.object.title_field else None
            rows.append({"id": f"s-{r.pk}", "title": str(title or r.number or f"#{r.pk}"), "ref": details[:300],
                         "status": str(r.data.get(e.status_field, "")) if e.status_field else "",
                         "date": r.created_at.date().isoformat(), "amount": None, "files": []})
        out.append({"module": "studio", "kind": KIND, "title": e.title, "rows": rows,
                    "forms": [FORM] if e.allow_create else []})
    return out


def _choices(contact) -> dict:
    return {"kind": [{"value": str(e.pk), "label": e.title} for e in
                     Exposure.objects.filter(entity_id=contact.entity_id, is_active=True, allow_create=True)]}


def _submit(contact, data: dict) -> str:
    from addons.portal.billing import _robot
    e = Exposure.objects.filter(pk=data.get("kind"), entity_id=contact.entity_id, is_active=True,
                                allow_create=True).select_related("object").first()
    if e is None:
        raise RuleError("RG03", "Type de demande inconnu.", field="kind")
    f = _fields(e.object)[e.contact_field]
    values = {e.contact_field: contact.email if f.type == FieldDefinition.Type.EMAIL else str(contact.pk),
              e.subject_field: str(data.get("subject", ""))[:500]}
    if e.details_field:
        values[e.details_field] = str(data.get("details", ""))[:5000]
    robot = _robot(contact.entity_id, (e.object.perm("add"),))
    record = studio.create_record(actor=robot, obj=e.object, entity_id=contact.entity_id, data=values)
    return f"Merci : votre demande {record.number or ''} est enregistrée.".replace("  ", " ")


def register() -> None:
    from django.db.models.signals import pre_save

    from addons.portal import services as portal
    from addons.portal.forms import FORMS, PortalForm
    FORMS[FORM] = PortalForm(
        id=FORM, title="Nouvelle demande", choices=_choices, submit=_submit,
        available=lambda c: Exposure.objects.filter(entity_id=c.entity_id, is_active=True, allow_create=True).exists(),
        fields=[{"name": "kind", "label": "Type de demande", "type": "select", "required": True},
                {"name": "subject", "label": "Objet", "type": "text", "required": True},
                {"name": "details", "label": "Détails", "type": "textarea"}])
    if section not in portal.SECTIONS:
        portal.SECTIONS.append(section)
    portal.HIDDEN_KINDS.add(KIND)
    pre_save.connect(lambda sender, instance, **kw: validate(instance), sender=Exposure,
                     dispatch_uid="studio_portal_validate", weak=False)
