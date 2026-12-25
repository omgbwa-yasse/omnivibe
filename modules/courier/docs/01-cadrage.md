# 93 Coursier / livraison à la demande — Cadrage

## Objectif
Prendre des courses, assigner le livreur le plus proche, suivre en direct, encaisser à la livraison.

## Utilisateurs
Répartiteur, livreur, client

## Dépendances
9 Contacts, 28 Paiements. Les liens vers d'autres modules passent par leurs interfaces publiques (`omni/vertical.py` : `bill`, `collect`, `stock_move`, `purchase`) ou par événements.

## Normes et cadre réglementaire
Preuve de remise par code destinataire ; 36 Livraisons absent (tournées planifiées hors périmètre).

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Course | `CourierOrder` |
| Livreur | `Courier` |
| Position | `TrackPoint` |
| Contre-remboursement | `cod_amount` |

## Sous-domaines couverts
Livreurs et positions ; courses et tarification ; assignation ; remise et encaissement ; reversement des espèces.

Le détail des règles (RGxx), des paramètres (Pxx), des contrôles (Cxx) et des rapports (Rxx) se trouve dans `omni_manifest.yaml`, `services.py` (docstrings) et les documents générés `05-etats.md`, `06-classes.md`, `api.md`.

## Hors périmètre (version suivante ou autre module)
Optimisation multi-arrêts.

## Points ouverts
- Écrans Next.js dédiés : l'interface générique s'appuie sur `/api/v1/vertical/courier/schema`.
- Valeurs par défaut (taux, seuils) à valider par le pack pays de chaque client.
