"""What module 14 accepts from the import assistant (module 123): the filing plan. Rows go through save_node."""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as _l

from omni.imports import Column, Importer, choice

from . import permissions as perms
from .models import FilingNode, RetentionRule
from .services.archive import save_node, save_rule

ACTIONS = {"detruire": "destroy", "destruction": "destroy", "eliminer": "destroy", "destroy": "destroy",
           "conserver": "keep", "conservation": "keep", "conservation definitive": "keep", "keep": "keep",
           "verser": "keep", "revoir": "review", "tri": "review", "a revoir": "review", "review": "review"}


def create_rule(*, actor, entity_id: int, row: dict, context: dict) -> str:
    try:
        years = int(row.get("retention_years") or 0)
    except ValueError:
        raise ValidationError({"retention_years": [_("Enter a number of years.")]}) from None
    rule = save_rule(actor=actor, entity_id=entity_id, code=row.get("code", "").strip(),
                     title=row.get("title", "").strip(), retention_years=years,
                     final_action=choice(row.get("final_action", ""), ACTIONS, field_name="final_action"),
                     legal_reference=row.get("legal_reference", "").strip(),
                     legal_text=row.get("legal_text", "").strip())
    return f"{rule.code} {rule.title}"


def create_row(*, actor, entity_id: int, row: dict, context: dict) -> str:
    parent_id = None
    if row.get("parent_code"):
        parent = FilingNode.objects.filter(entity_id=entity_id, code=row["parent_code"].strip()).first()
        if parent is None:
            raise ValidationError({"parent_code": [_("Parent heading “%(code)s” not found (put parents first).")
                                                   % {"code": row["parent_code"]}]})
        parent_id = parent.pk
    rule_id = None
    if code := (row.get("rule_code") or "").strip():
        rule = RetentionRule.objects.filter(entity_id=entity_id, code=code).first()
        if rule is None:
            raise ValidationError({"rule_code": [_("Rule “%(code)s” is not in the retention schedule "
                                                   "(import the schedule first).") % {"code": code}]})
        rule_id = rule.pk
    node = save_node(actor=actor, entity_id=entity_id, code=row.get("code", "").strip(),
                     title=row.get("title", "").strip(), parent_id=parent_id, retention_rule_id=rule_id)
    return f"{node.code} {node.title}"


SCHEDULE_IMPORTER = Importer(
    code="retention_schedule", module="archives", label=_l("Retention schedule"), permission=perms.MANAGE_PLAN,
    create=create_rule, help=_l("One rule per line: period, final action and the legal text that requires it."),
    fields=[
        Column("code", _l("Rule code"), required=True, aliases=("code regle", "reference", "numero")),
        Column("title", _l("Title"), required=True, aliases=("intitule", "libelle", "typologie")),
        Column("retention_years", _l("Retention (years)"), required=True,
               aliases=("duree", "duree de conservation", "dua")),
        Column("final_action", _l("Final action"), required=True,
               aliases=("sort final", "sort", "action finale"), help=_l("Destroy, keep or review.")),
        Column("legal_reference", _l("Legal reference"), aliases=("reference juridique", "base legale", "texte")),
        Column("legal_text", _l("Text cited"), aliases=("article", "extrait", "citation")),
    ],
    example=[{"Code": "R05-DES", "Intitulé": "Courrier ordinaire", "Durée": "5", "Sort final": "Détruire",
              "Référence juridique": "Loi n° 2000/010 du 19 décembre 2000 régissant les archives"}],
)

IMPORTER = Importer(
    code="filing_plan", module="archives", label=_l("Filing plan"), permission=perms.MANAGE_PLAN, create=create_row,
    help=_l("One heading per line, parents before their children. The rule code is optional: a heading "
            "without one follows its parent's rule."),
    fields=[
        Column("code", _l("Code"), required=True, aliases=("cote", "indice", "numero")),
        Column("title", _l("Heading title"), required=True, aliases=("intitule", "libelle", "rubrique")),
        Column("parent_code", _l("Parent code"), aliases=("code parent", "parent", "rubrique parente")),
        Column("rule_code", _l("Retention rule"), aliases=("regle", "code regle", "calendrier", "delai")),
    ],
    example=[{"Code": "1", "Intitulé": "Administration générale", "Règle": "R10-REV"},
             {"Code": "1.2", "Intitulé": "Courrier", "Code parent": "1", "Règle": "R05-DES"}],
)
