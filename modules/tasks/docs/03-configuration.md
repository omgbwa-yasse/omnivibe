# 12 Tâches — Spécification de la configuration (reprise)

Statut : **analysé** (29/11/2026), reprise selon la version du skill à 11 étapes.

## Paramètres

Aucun en MVP. L'inventaire du code n'a trouvé aucune valeur variable écrite en dur : pas de délai, de seuil, de numérotation ni de format propre à un client.

## Énumérations fermées (pas des listes de valeurs)

- États (à faire, en cours, terminé, annulé) : liés aux transitions, identiques pour tous les clients.
- Priorités (basse, normale, haute, urgente) : échelle commune à tous les modules qui créent des tâches (courrier, archivage).

## Contrôles « module configuré »

Aucun : le module est utilisable dès son activation. L'écran Configuration l'indique (« Aucun prérequis »).

## Points ouverts

- Échéance par défaut d'une tâche créée sans échéance : candidat à un paramètre (comme P03 du courrier).
- Rappel avant échéance : attend le module 5 Notifications.
