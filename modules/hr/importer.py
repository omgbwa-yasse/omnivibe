"""F18 — what module 31 accepts from the import assistant (module 123: mapping, simulation, error report).

RG29: the employee number identifies a row — known number → update, otherwise creation (with RG05).
Rows go through the services, so every rule of manual entry applies.
"""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _l

from omni.imports import Column, Importer, choice, parse_date

from . import permissions as perms
from .models import Employee, EmployeeType
from .services.employee import create_employee, update_employee

SEX = {"m": "1", "h": "1", "homme": "1", "masculin": "1", "male": "1", "1": "1",
       "f": "2", "femme": "2", "feminin": "2", "female": "2", "2": "2"}
MARITAL = {"celibataire": "single", "single": "single", "marie": "married", "mariee": "married", "married": "married",
           "divorce": "divorced", "divorcee": "divorced", "veuf": "widowed", "veuve": "widowed", "": ""}


def _type(entity_id: int, value: str) -> EmployeeType:
    qs = EmployeeType.objects.filter(entity_id=entity_id, is_active=True)
    found = qs.filter(code__iexact=value).first() or qs.filter(name__iexact=value).first() if value else qs.first()
    if found is None:
        raise ValidationError({"employee_type": ["Unknown employee type."]})
    return found


def create_row(*, actor, entity_id: int, row: dict, context: dict) -> str:
    data = {
        "employee_type": _type(entity_id, row.get("employee_type", "")),
        "last_name": row.get("last_name", ""), "first_names": row.get("first_names", ""),
        "sex": choice(row.get("sex", ""), SEX, field_name="sex"),
        "birth_date": parse_date(row.get("birth_date", ""), field_name="birth_date"),
        "birth_place": row.get("birth_place", ""), "nationality": (row.get("nationality", "") or "").upper()[:2],
        "marital_status": choice(row.get("marital_status", ""), MARITAL, default="", field_name="marital_status"),
        "phone": row.get("phone", ""), "personal_email": row.get("personal_email", ""),
        "work_email": row.get("work_email", ""), "address": row.get("address", ""),
        "social_security_number": row.get("social_security_number", ""), "id_number": row.get("id_number", ""),
    }
    number = (row.get("number") or "").strip()
    existing = Employee.objects.filter(entity_id=entity_id, number=number).first() if number else None
    if existing:
        changes = {k: v for k, v in data.items() if v not in ("", None) and getattr(existing, k) != v}
        update_employee(actor=actor, employee=existing, changes=changes, reason="import")
        return existing.full_name
    employee = create_employee(actor=actor, entity_id=entity_id, data=data,
                               confirm_not_duplicate=row.get("confirm_duplicate", ""))
    return employee.full_name


IMPORTER = Importer(
    code="hr_employees", module="hr", label=_l("Employees"), permission=perms.IMPORT, create=create_row,
    fields=[
        Column("number", _l("Employee number"), aliases=("matricule", "numero")),
        Column("last_name", _l("Last name"), required=True, aliases=("nom",)),
        Column("first_names", _l("First names"), aliases=("prenom", "prenoms")),
        Column("sex", _l("Sex"), required=True, aliases=("sexe", "genre"), help=_l("M or F.")),
        Column("birth_date", _l("Birth date"), required=True, aliases=("date de naissance", "ne le", "naissance"),
               help=_l("DD/MM/YYYY.")),
        Column("birth_place", _l("Birth place"), aliases=("lieu de naissance",)),
        Column("nationality", _l("Nationality"), required=True, aliases=("nationalite", "pays"),
               help=_l("2-letter code, e.g. CM.")),
        Column("employee_type", _l("Employee type"), aliases=("type", "type d'employe", "statut")),
        Column("marital_status", _l("Marital status"), aliases=("situation matrimoniale", "situation familiale")),
        Column("phone", _l("Phone"), aliases=("telephone", "tel", "portable")),
        Column("personal_email", _l("Personal email"), aliases=("email", "courriel")),
        Column("work_email", _l("Work email"), aliases=("email pro", "courriel professionnel")),
        Column("address", _l("Address"), aliases=("adresse",)),
        Column("social_security_number", _l("Social security number"), aliases=("cnps", "numero cnps")),
        Column("id_number", _l("Identity document number"), aliases=("cni", "numero cni", "piece d'identite")),
        Column("confirm_duplicate", _l("Not a duplicate (reason)"), aliases=("doublon",)),
    ],
    example=[{"Matricule": "", "Nom": "MBARGA", "Prénoms": "Jean", "Sexe": "M", "Date de naissance": "02/03/1990",
              "Nationalité": "CM", "Type": "Salarié", "Téléphone": "+237690000000"}],
)
