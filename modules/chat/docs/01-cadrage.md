# 15 Messagerie interne — Cadrage

Statut : **validé** (23/12/2026, « oui, valide le cadrage, finalise »).

## Objet
La messagerie instantanée de toute l'entité, pour les échanges quotidiens entre collègues et services.

## Acteurs
| Acteur | Rôle |
|---|---|
| Agent | Écrit dans ses canaux et discussions, rejoint les canaux publics |
| Administrateur de canal | Gère les membres, le sujet, les épingles ; archive le canal |
| Gestionnaire des canaux (`chat.manage_channels`) | Crée les canaux d'annonces |
| Modérateur (`chat.moderate`) | Masque un message avec motif, exporte un canal |

## Choix validés
1. Temps réel par interrogation régulière (3 s, 20 s en arrière-plan), sans WebSocket : Django Channels et Redis
   ne sont pas installés ; le passage au WebSocket ne changera pas le modèle de données.
2. Nom technique `chat`.
3. Aucun lien avec 137 dans cette version.

## Hors périmètre (v0.1)
Appels audio et vidéo, bots et intégrations entrantes, chiffrement de bout en bout.

## Sous-domaines
SD01 Canaux · SD02 Discussions · SD03 Messages · SD04 Fichiers · SD05 Présence et lecture ·
SD06 Notifications et recherche · SD07 Gouvernance.
