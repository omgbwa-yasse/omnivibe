# 140 — Passerelle IA (`ai_gateway`) · Cadrage

## Besoin
L'IA doit pouvoir lire et agir dans **toutes** les applications, avec les droits de la personne connectée, sans que chaque module ait à écrire son « interface IA ». Les échanges entre l'IA et Omni doivent coûter peu de jetons : un langage de commande plutôt que du JSON. L'utilisateur parle à l'IA dans un panneau latéral et reçoit des liens vers les résultats.

## Constat de départ
La console 139 n'atteignait que les 37 modules construits avec le kit vertical, sur 124 activés. Les autres exposent leur API de trois façons : ressources génériques et modules sectoriels (`omni.resource`, `omni.sector`), ViewSets DRF avec actions, vues DRF ou fonctions.

## Réponse
- **Découverte** : au démarrage, la passerelle lit les routes montées sous `/api/v1/`. Elle les regroupe en collections, avec leurs champs, leurs actions et les paramètres de ces actions, lus dans les sérialiseurs et dans le code des vues. Un nouveau module y apparaît sans rien écrire.
- **Exécution** : chaque commande appelle la vraie vue avec l'utilisateur connecté. Les droits, l'entité, les règles métier et le journal d'audit sont ceux du module.
- **Langage** : celui de la console 139, avec en plus le verbe `call METHOD chemin` pour les routes isolées.
- **Économie de jetons** : 2 outils au lieu d'un par action. Commandes groupées, une par ligne. Anciens résultats raccourcis dans l'historique. Références `@module/ressource/id` transformées en liens par l'écran.
- **Panneau** : bouton IA à droite du nom de l'utilisateur. L'écran se divise et la page reste à gauche. Les écritures passent par des cartes à confirmer.

## Mesure (essai du 23/12/2026, faux modèle local)
- Définition des outils envoyée au modèle : **1 283 caractères** pour 115 modules, contre 4 809 pour les 15 outils précédents.
- Requête moyenne d'une conversation d'actions : environ 5 200 caractères (environ 1 300 jetons).
