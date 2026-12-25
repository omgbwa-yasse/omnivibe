# Offline driver app (`fleet_driver_app`)

Add-on « Application chauffeur hors ligne » : la tournée du jour reste sur le téléphone du chauffeur. Départ, livraisons (nom du destinataire et signature), échecs (motif), retour et positions sont notés sans réseau et envoyés dans l'ordre au retour du réseau, une seule fois chacun. Le serveur refait les contrôles du module Flotte (chauffeur du jour, statuts, signature obligatoire).

- Dépend de : fleet, offline
- Page : /chauffeur
- Démo : `python manage.py seed_driver_demo` (tournée du jour de l'admin, 3 livraisons).

## Fonctionnement hors ligne

1. Ouvrir la page une première fois avec le réseau : le téléphone garde la page (service worker `/omni-offline-sw.js`) et une copie des données (instantané `GET /api/v1/offline/<app>/snapshot`).
2. Sans réseau, chaque opération est notée sur l'appareil avec son heure réelle et un numéro unique.
3. Au retour du réseau, elles partent dans l'ordre (`POST /api/v1/offline/<app>/sync`). Un numéro déjà reçu n'est jamais appliqué deux fois ; une opération refusée revient avec son motif dans le bandeau.

Le hors ligne ne marche qu'avec le site construit (`next build`) : en mode développement, la page attend sa connexion de rechargement et ne démarre pas sans réseau.
