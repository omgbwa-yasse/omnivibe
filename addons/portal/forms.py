"""Forms the customer fills in on the portal (report an incident, declare a claim…), declared by add-ons.

A section may carry `forms: [form_id]`; the portal shows them and posts the answers to `submit`.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from django.core.exceptions import ValidationError


@dataclass(frozen=True)
class PortalForm:
    id: str
    title: str
    fields: list[dict]                      # {name, label, type: text|textarea|select|date, options?, required?}
    choices: object = None                  # fn(contact) -> {field: [{value, label}]} for dynamic selects
    submit: object = None                   # fn(contact, data) -> str message
    available: object = field(default=None)  # fn(contact) -> bool


FORMS: dict[str, PortalForm] = {}


def describe(form: PortalForm, contact) -> dict:
    dynamic = form.choices(contact) if form.choices else {}
    fields = [{**f, "options": dynamic.get(f["name"], f.get("options", []))} for f in form.fields]
    return {"id": form.id, "title": form.title, "fields": fields}


def submit(form_id: str, contact, data: dict) -> str:
    form = FORMS.get(form_id)
    if form is None or (form.available and not form.available(contact)):
        raise ValidationError({"form": ["Formulaire indisponible."]})
    clean = {}
    for f in form.fields:
        value = str(data.get(f["name"], "") or "").strip()[:2000]
        if f.get("required") and not value:
            raise ValidationError({f["name"]: [f"« {f['label']} » est obligatoire."]})
        clean[f["name"]] = value
    for f in form.fields:
        if f["type"] == "select" and clean[f["name"]]:
            allowed = {str(o["value"]) for o in describe(form, contact)["fields"][form.fields.index(f)]["options"]}
            if clean[f["name"]] not in allowed:
                raise ValidationError({f["name"]: ["Choix invalide."]})
    return str(form.submit(contact, clean))
