# 140 — Paramètres

| Code | Clé | Défaut | Rôle |
|---|---|---|---|
| P02 | `keep_results` | 2 | Résultats d'outil gardés en entier dans l'historique |
| P03 | `old_result_chars` | 300 | Taille des anciens résultats renvoyés au modèle |
| P04 | `no_dry_run` | `*/send*,*/sync*,*/export*,*/download*,*/test,*/import*,*/publish*,*/notify*,*/email*,*/sms*,*/print*,*/disposal-list,*/destroy-files,*/upload*,*/pay*,*/transfer*` | Actions jamais simulées dans l'aperçu |
| P05 | `system_rules` | oui | Règles du langage ajoutées au message système |

Le module 139 reçoit en plus P11 `batch_lines` (8) : le nombre de commandes au plus par appel de l'IA.

**Prérequis**
- Modules 8 (assistant, avec un fournisseur et un modèle configurés dans Assistant IA → Paramètres) et 139 (console) activés.
- Droits `ai_assistant.use` et `ai_shell.use_console` pour les utilisateurs du panneau.
- `ai_gateway.view_coverage` permet d'appeler `GET /api/v1/ai_gateway/coverage?entity=`, qui donne la couverture par module.

**Ajouter un module** : rien à faire. Il suffit de l'activer : au redémarrage du serveur, ses routes sont découvertes. Pour qu'un lien mène à la fiche plutôt qu'à l'accueil du module, ajoutez une ligne dans `frontend/src/lib/ai-links.ts`. Les modules du catalogue `/apps` n'en ont pas besoin.
