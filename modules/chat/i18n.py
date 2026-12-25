"""French labels of module 15 for the generic screens (merged into omni.vertical_i18n.FR_VERTICAL)."""
# ruff: noqa: E501

from omni.vertical_i18n import FR_VERTICAL

FR: dict[str, str] = {
    "@channel": "@canal", "Announcements": "Annonces", "Available": "Disponible", "Away": "Absent",
    "Direct message": "Message direct", "Do not disturb": "Ne pas déranger", "Group discussion": "Discussion de groupe",
    "Member": "Membre", "Offline": "Hors ligne", "Private channel": "Canal privé", "Public channel": "Canal public",
    "Unit channel": "Canal d'unité", "added by the organisation chart": "ajouté par l'organigramme", "author": "auteur",
    "channel": "canal", "channel member": "membre du canal", "channel members": "membres des canaux", "channels": "canaux",
    "deleted at": "supprimé le", "edited at": "modifié le", "emoji": "emoji", "excerpt": "extrait", "files": "fichiers",
    "hidden at": "masqué le", "hidden by": "masqué par", "in reply to": "en réponse à", "last message": "dernier message",
    "last read": "dernière lecture", "last seen": "vu pour la dernière fois", "moderation entry": "entrée de modération",
    "moderation log": "journal de modération", "moderation reason": "motif de modération", "muted": "en sourdine",
    "pair": "paire", "people mentioned": "personnes mentionnées", "pinned": "épinglé", "presence": "statut",
    "presences": "statuts", "reaction": "réaction", "reactions": "réactions", "replies": "réponses",
    "saved message": "message enregistré", "saved messages": "messages enregistrés", "status message": "message de statut",
    "topic": "sujet", "unit": "unité", "unread": "non lus", "unread mentions": "mentions non lues", "until": "jusqu'au",
}
for _k, _v in FR.items():
    FR_VERTICAL.setdefault(_k, _v)
