"""French labels of module 139 for the generic screens."""
# ruff: noqa: E501

from omni.vertical_i18n import FR_VERTICAL

FR: dict[str, str] = {
    "Console": "Console", "Assistant (module 8)": "Assistant (module 8)", "MCP gateway": "Passerelle MCP",
    "Forbidden to the AI": "Interdit à l'IA", "Read only": "Lecture seule", "Read and write (with confirmation)": "Lecture et écriture (avec confirmation)",
    "Waiting for confirmation": "À confirmer", "Executed": "Exécutée", "Refused": "Refusée", "Expired": "Expirée", "Failed": "Échouée",
    "Read and write": "Lecture et écriture", "Previewed": "Aperçu", "Refused or failed": "Refusée ou en erreur",
    "module policy": "politique de module", "module policies": "politiques par module", "AI access": "accès de l'IA",
    "pending command": "commande à confirmer", "pending commands": "commandes à confirmer", "command": "commande",
    "preview": "aperçu", "result": "résultat", "expires at": "expire le", "decided at": "décidée le", "channel": "canal",
    "access token": "jeton d'accès", "access tokens": "jetons d'accès", "scope": "portée", "modules": "modules",
    "Modules separated by commas; empty = every module allowed to the AI": "Modules séparés par des virgules ; vide = tous les modules permis à l'IA",
    "prefix": "préfixe", "token hash": "empreinte du jeton", "last used": "dernière utilisation", "revoked at": "révoqué le",
    "command journal": "journal des commandes", "verb": "verbe", "target": "cible", "output size": "taille de la réponse",
    "duration (ms)": "durée (ms)", "person": "personne", "module": "module", "note": "note", "message": "message",
}
for _k, _v in FR.items():
    FR_VERTICAL.setdefault(_k, _v)
