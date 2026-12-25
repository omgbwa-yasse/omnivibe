# 139 — Console IA (`ai_shell`) · Cadrage

## Besoin
Donner « des bras » à l'IA : lui permettre de lire et d'agir dans tous les modules d'Omni, **avec les droits exacts de la personne connectée** et dans les limites que l'administration fixe module par module, sans charger des centaines d'outils dans chaque requête.

## Ce qui existait
| Source | Approche | Limite constatée |
|---|---|---|
| Church (`backend/assistant/tools.py`) | 190 outils déclaratifs filtrés par la matrice rôle × module, puis par mots-clés ; blocs ```action {json}``` exécutés avec le JWT de l'utilisateur ; serveur MCP à jetons `ec_` | Le catalogue d'outils pèse lourd en jetons ; chaque nouvel écran exige un outil écrit à la main |
| Shelve (AgentService) | Mentions `@agent`, mémoire, recherche préalable des documents, sortie JSON (reply, documents, files, risk_actions), garde de divulgation, routines, MCP à 2 outils | Peu d'actions métier ; le MCP n'expose presque rien |
| Omni module 8 | Registre `omni/ai_tools.py`, outils lecture/écriture, écriture confirmée | Il faut un outil par action ; la liste grossit avec les modules |

## Choix
Un **langage de commande** façon ligne de commande, qui s'appuie sur le registre des ressources du kit vertical (`REGISTRY`). Tout module construit avec le kit est donc disponible sans code supplémentaire.

- 2 outils seulement pour l'IA : `omni` (lecture) et `omni_write` (écriture). Leur description fait moins de 1 500 caractères.
- Découverte progressive (`help`, puis `help module`, puis `help module/ressource`) : l'IA ne lit que ce dont elle a besoin.
- Sortie compacte (TSV, `clé: valeur`) plafonnée en caractères (P01).
- Chaque commande passe par **les vues API réelles** avec l'utilisateur courant. Permissions, cloisonnement par entité, règles métier, numérotation et journal d'audit s'appliquent sans exception.
- Toute écriture est d'abord **simulée** (transaction annulée), puis confirmée par la personne.
- Une passerelle MCP permet aux clients externes (Claude Desktop, etc.) d'utiliser la même console avec un jeton personnel.

## Hors périmètre
Exécution de code arbitraire, accès SQL, accès aux fichiers du serveur, actions sans utilisateur humain responsable.
