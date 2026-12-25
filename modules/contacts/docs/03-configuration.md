# 9 Contacts — Spécification de la configuration (reprise)

Statut : **analysé** (29/11/2026), reprise selon la version du skill à 11 étapes.

## Paramètres

Aucun en MVP. L'inventaire du code n'a trouvé aucune valeur variable écrite en dur : pas de délai, de seuil, de numérotation ni de format propre à un client.

## Énumérations fermées (pas des listes de valeurs)

- Nature du contact (personne, organisation) et états (actif, archivé, fusionné) : liés au modèle et aux transitions (docs/05-etats), identiques pour tous les clients.
- Les étiquettes sont libres : elles jouent déjà le rôle de catégories propres à chaque entité.

## Contrôles « module configuré »

Aucun : le module est utilisable dès son activation. L'écran Configuration l'indique (« Aucun prérequis »).

## Points ouverts

- Pays par défaut d'un nouveau contact : prendre le pays de l'entité ou en faire un paramètre.
- Détection des doublons : règle fixe (même email ou même nom) ; un seuil de similarité pourrait devenir paramètre.
