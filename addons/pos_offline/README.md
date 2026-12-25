# Offline point of sale (`pos_offline`)

Add-on « Caisse hors ligne » : l'écran de caisse /caisse fonctionne sans réseau. Le catalogue et les prix sont gardés sur l'appareil ; les ouvertures, tickets et clôtures faits hors ligne attendent dans l'appareil et sont envoyés dans l'ordre au retour du réseau, une seule fois chacun. Le serveur refait tous les contrôles du Point de vente (session ouverte, paiement suffisant, stock, écart de caisse).

- Dépend de : pos, offline
- Page : /caisse
- Démo : Créer une caisse dans Point de vente, puis ouvrir /caisse.

## Fonctionnement hors ligne

1. Ouvrir la page une première fois avec le réseau : le téléphone garde la page (service worker `/omni-offline-sw.js`) et une copie des données (instantané `GET /api/v1/offline/<app>/snapshot`).
2. Sans réseau, chaque opération est notée sur l'appareil avec son heure réelle et un numéro unique.
3. Au retour du réseau, elles partent dans l'ordre (`POST /api/v1/offline/<app>/sync`). Un numéro déjà reçu n'est jamais appliqué deux fois ; une opération refusée revient avec son motif dans le bandeau.

Le hors ligne ne marche qu'avec le site construit (`next build`) : en mode développement, la page attend sa connexion de rechargement et ne démarre pas sans réseau.
