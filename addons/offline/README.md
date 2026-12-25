# Offline mode (`offline`)

Add-on « Mode hors ligne » : la brique commune des applications de terrain. Le téléphone garde une copie des données utiles (instantané) et note les opérations faites sans réseau ; au retour du réseau elles sont envoyées dans l'ordre. Chaque opération porte un numéro unique tiré sur le téléphone : le serveur ne l'applique qu'une fois, même si elle arrive deux fois. Les règles métier restent celles du serveur.

- Dépend de : —
- Page : aucune (brique commune)
- Démo : —

## Fonctionnement hors ligne

1. Ouvrir la page une première fois avec le réseau : le téléphone garde la page (service worker `/omni-offline-sw.js`) et une copie des données (instantané `GET /api/v1/offline/<app>/snapshot`).
2. Sans réseau, chaque opération est notée sur l'appareil avec son heure réelle et un numéro unique.
3. Au retour du réseau, elles partent dans l'ordre (`POST /api/v1/offline/<app>/sync`). Un numéro déjà reçu n'est jamais appliqué deux fois ; une opération refusée revient avec son motif dans le bandeau.

Le hors ligne ne marche qu'avec le site construit (`next build`) : en mode développement, la page attend sa connexion de rechargement et ne démarre pas sans réseau.
