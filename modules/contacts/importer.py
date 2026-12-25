"""What module 9 accepts from the import assistant (module 123). Rows go through create_contact."""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as _l

from omni.imports import Column, Importer, choice

from . import permissions as perms
from .models import Contact
from .services.contact import create_contact

KINDS = {"personne": "person", "person": "person", "particulier": "person", "individu": "person",
         "organisation": "company", "organization": "company", "entreprise": "company", "societe": "company",
         "company": "company", "administration": "company", "structure": "company"}


def create_row(*, actor, entity_id: int, row: dict, context: dict) -> str:
    kind = choice(row.get("kind", ""), KINDS, default="person", field_name="kind")
    name = " ".join(x for x in (row.get("first_name", ""), row.get("name", "")) if x).strip()
    fields: dict = {k: row[k] for k in ("job_title", "email", "phone", "address", "city", "notes") if row.get(k)}
    if row.get("country"):
        fields["country"] = row["country"].strip().upper()[:2]
    if row.get("tags"):
        fields["tags"] = sorted({t.strip() for t in row["tags"].replace(";", ",").replace("|", ",").split(",")
                                 if t.strip()})
    if row.get("company") and kind == "person":
        companies = context.setdefault("companies", {})
        key = row["company"].strip().lower()
        if key not in companies:
            found = Contact.objects.filter(entity_id=entity_id, kind=Contact.Kind.COMPANY, archived_at__isnull=True,
                                           merged_into__isnull=True,
                                           name__iexact=row["company"].strip()).first()
            if found is None:
                raise ValidationError({"company": [_("Organization “%(name)s” not found: import it first.")
                                                   % {"name": row["company"]}]})
            companies[key] = found.pk
        fields["company_id"] = companies[key]
    try:
        contact = create_contact(actor=actor, entity_id=entity_id, kind=kind, name=name, **fields)
    except ValidationError as exc:
        ids = getattr(exc, "message_dict", {}).get("duplicate_of")
        if not ids:
            raise
        names = ", ".join(Contact.objects.filter(pk__in=ids).values_list("name", flat=True))
        message = _("A similar contact already exists: %(names)s.") % {"names": names}
        raise ValidationError({"name": [message]}) from None
    if kind == "company":
        context.setdefault("companies", {})[contact.name.lower()] = contact.pk
    return contact.name


IMPORTER = Importer(
    code="contacts", module="contacts", label=_l("Contacts"), permission=perms.ADD, create=create_row,
    help=_l("Import organizations first, then people (the “Organization” column links a person to it)."),
    fields=[
        Column("kind", _l("Type"), aliases=("nature", "categorie", "type de contact"),
               help=_l("Person or organization; person by default.")),
        Column("name", _l("Name"), required=True, aliases=("nom", "raison sociale", "nom complet", "denomination")),
        Column("first_name", _l("First name"), aliases=("prenom", "prenoms")),
        Column("company", _l("Organization"), aliases=("societe", "entreprise", "structure", "employeur")),
        Column("job_title", _l("Job title"), aliases=("fonction", "poste", "titre")),
        Column("email", _l("Email"), aliases=("courriel", "mail", "e-mail", "adresse email")),
        Column("phone", _l("Phone"), aliases=("telephone", "tel", "mobile", "portable")),
        Column("address", _l("Address"), aliases=("adresse", "rue")),
        Column("city", _l("City"), aliases=("ville", "localite", "commune")),
        Column("country", _l("Country (ISO code)"), aliases=("pays",)),
        Column("tags", _l("Tags"), aliases=("etiquettes", "categories", "mots cles"),
               help=_l("Separated by commas.")),
        Column("notes", _l("Notes"), aliases=("remarques", "commentaire", "observations")),
    ],
    example=[{"Type": "Organisation", "Nom": "Préfecture du Wouri", "Ville": "Douala", "Pays": "CM"},
             {"Type": "Personne", "Nom": "Mbia", "Prénom": "Clarisse", "Organisation": "Préfecture du Wouri"}],
)
