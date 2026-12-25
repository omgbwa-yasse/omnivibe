# Field collection agent app (`microfinance_agent_app`)

Add-on « Application agent de collecte » : l'agent part sur le terrain avec la liste de ses membres, leurs comptes d'épargne et leurs prêts à échéance. Il note les dépôts et les remboursements sans réseau et remet un reçu numéroté ; au retour du réseau, chaque opération est envoyée une seule fois et le serveur applique les règles de la Microfinance (droits, journée de caisse ouverte, contrôles anti-blanchiment, ordre d'imputation).

- Dépend de : microfinance, offline
- Page : /collecte
- Démo : `python manage.py seed_agent_demo` (5 membres suivis par l'admin, 2 prêts, journée de caisse ouverte).

## Fonctionnement hors ligne

1. Ouvrir la page une première fois avec le réseau : le téléphone garde la page (service worker `/omni-offline-sw.js`) et une copie des données (instantané `GET /api/v1/offline/<app>/snapshot`).
2. Sans réseau, chaque opération est notée sur l'appareil avec son heure réelle et un numéro unique.
3. Au retour du réseau, elles partent dans l'ordre (`POST /api/v1/offline/<app>/sync`). Un numéro déjà reçu n'est jamais appliqué deux fois ; une opération refusée revient avec son motif dans le bandeau.

Le hors ligne ne marche qu'avec le site construit (`next build`) : en mode développement, la page attend sa connexion de rechargement et ne démarre pas sans réseau.
