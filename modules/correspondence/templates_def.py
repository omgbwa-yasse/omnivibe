"""Templates of module 116, delivered to the document engine (module 121)."""
from __future__ import annotations

from django.utils.translation import gettext_lazy as _

RECEIPT = "correspondence_receipt"


def define_templates() -> None:
    from modules.documents.registry import define
    define(
        RECEIPT, module="correspondence", name=str(_("Acknowledgement of receipt")),
        subject="Accusé de réception — {{ mail.number }}",
        body=("{{ correspondent.name }}\n\n"
              "Objet : accusé de réception\n\n"
              "Madame, Monsieur,\n\n"
              "Nous accusons réception de votre courrier du {{ mail.date }} (votre référence : "
              "{{ mail.their_reference }}), relatif à : {{ mail.subject }}.\n\n"
              "Il a été enregistré le {{ mail.registered_on }} sous le numéro {{ mail.number }}. Merci de rappeler ce "
              "numéro dans toute correspondance.\n\n"
              "Veuillez agréer, Madame, Monsieur, l'expression de nos salutations distinguées.\n\n"
              "{{ entity.name }}"),
        fields={"mail.number": "Numéro d'enregistrement", "mail.date": "Date du courrier",
                "mail.subject": "Objet",
                "mail.registered_on": "Date d'enregistrement", "mail.their_reference": "Référence de l'expéditeur",
                "correspondent.name": "Expéditeur"},
        sample={"mail": {"number": "IN-2026-00042", "date": "15/11/2026", "subject": "Demande d'acte de naissance",
                         "their_reference": "REF-118",
                         "registered_on": "18/11/2026"}, "correspondent": {"name": "Marie Ngo Bassa"}},
    )
