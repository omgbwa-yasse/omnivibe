# 139 — Fonctionnalités et règles

## Grammaire
```
verbe [module/ressource] [id] [action] [champ=valeur …] [-n limite] [-o décalage] [-f champs] [-s tri] [-q "texte"]
```
| Verbe | Rôle | Exemple |
|---|---|---|
| `help` | Aide progressive | `help`, `help chat`, `help chat/messages`, `help verbs` |
| `ls` | Liste (TSV) | `ls chat/messages channel_id=3 -n 5 -f id,body -s -id` |
| `get` | Une fiche | `get tasks/tasks 12 -f id,title,status` |
| `count` | Nombre | `count workflows/requests status=pending` |
| `hist` | Historique d'une fiche | `hist chat/channels 4` |
| `find` | Recherche globale | `find "contrat Dupont"` |
| `new` | Créer *(écriture)* | `new chat/messages channel_id=3 body="Réunion à 9 h"` |
| `set` | Modifier *(écriture)* | `set tasks/tasks 12 priority=high` |
| `do` | Action ou transition *(écriture)* | `do chat/channels 4 archive_channel reason="Clos"` |
| `run` | Outil existant du module 8 | `run calendar.free_slots day=2026-12-24` |
| `call` | Route quelconque d'un module (v0.2, avec le module 140) | `call GET archives/plan/checklist` |

Valeurs : `true`/`false`, entiers, décimaux et listes JSON `[1,2]` sont convertis ; les guillemets protègent les espaces. Les tirets d'action sont acceptés (`archive-channel` = `archive_channel`).

La sortie de `ls` commence par `# 3 of 30 · next: -o 3`, puis l'en-tête et les lignes en TSV.

## Règles de gestion
| Règle | Contenu |
|---|---|
| RG01 | Il faut la permission `ai_shell.use_console` sur l'entité. Toutes les autres permissions sont celles des modules visés, vérifiées par leurs propres vues. |
| RG02 | Politique par module : `none` (invisible), `read` (lecture seule) ou `write`. Le module 139 lui-même est toujours `none` (l'IA ne s'accorde pas de droits). Par défaut : P05. Un jeton MCP restreint encore (modules, portée). |
| RG03 | L'aide ne montre que les modules et ressources que la personne peut voir. |
| RG04 | Toute écriture produit d'abord un **aperçu** (exécution réelle dans une transaction annulée), enregistré comme commande en attente pendant P03 minutes. Seul son auteur la confirme, une seule fois ; les droits sont revérifiés à la confirmation. |
| RG05 | Les champs sensibles (P10, motifs `*password*`…) sont masqués `•••` et ne peuvent pas être écrits. |
| RG06 | Quota de P04 commandes par jour et par personne. |
| RG07 | Jetons MCP `osh_…` : affichés une seule fois, stockés hachés (SHA-256), portée `read` ou `write`, liste de modules optionnelle, expiration P09 jours, révocables. |
| RG08 | La sortie est coupée à P01 caractères, avec la mention `output cut at …`. |
| RG09 | Chaque commande est journalisée (canal, verbe, cible, statut, taille, durée, jeton), purgée après P07 jours. |
| RG10 | Seuls les champs déclarés modifiables par la ressource sont acceptés en écriture. |

## Canaux
- **Console** `/ai-shell` : la personne tape elle-même les commandes (historique ↑/↓, complétion Tab, boutons Confirmer/Refuser).
- **Assistant (module 8)** : avec P06 activé, l'assistant ne reçoit que `omni` et `omni_write`. Une écriture passe par la confirmation habituelle du module 8.
- **MCP** : `POST /api/v1/ai_shell/mcp` (JSON-RPC 2.0 : initialize, ping, tools/list, tools/call).

## Depuis la v0.2 (module 140)
- Avec le module 140 activé, toutes les applications sont atteintes, pas seulement celles du kit vertical (voir `modules/ai_gateway/docs/02-fonctionnalites.md`).
- Les identifiants peuvent être des UUID.
- Plusieurs commandes peuvent être envoyées en un seul appel, une par ligne (P11, 8 par défaut).
- `get` et les écritures renvoient `ref: @module/ressource/id`, que le panneau transforme en lien.
