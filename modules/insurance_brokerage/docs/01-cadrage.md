# 67 Courtage en assurance — Cadrage

## Objectif
Placer des risques auprès des compagnies, encaisser les primes, reverser, suivre les sinistres.

## Utilisateurs
Chargé de clientèle, gestionnaire sinistres, comptable

## Dépendances
9 Contacts, 17 Ventes. Les liens vers d'autres modules passent par leurs interfaces publiques (`omni/vertical.py` : `bill`, `collect`, `stock_move`, `purchase`) ou par événements.

## Normes et cadre réglementaire
Code CIMA : art. 13 (pas de garantie avant paiement de la prime), art. 12 (délai de déclaration des sinistres), livre V (intermédiaires).

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Branche | `Branch` |
| Compagnie | `Insurer` |
| Convention de courtage | `CommissionRate` |
| Police | `Policy` |
| Avenant | `Endorsement` |
| Bordereau de reversement | `Remittance` |
| Sinistre | `Claim` |

## Sous-domaines couverts
Cotations et comparaison ; polices, émission, encaissement ; avenants et renouvellements ; reversements ; sinistres ; sinistralité.

Le détail des règles (RGxx), des paramètres (Pxx), des contrôles (Cxx) et des rapports (Rxx) se trouve dans `omni_manifest.yaml`, `services.py` (docstrings) et les documents générés `05-etats.md`, `06-classes.md`, `api.md`.

## Hors périmètre (version suivante ou autre module)
Extranets des compagnies, assurance vie (provisions mathématiques).

## Points ouverts
- Écrans Next.js dédiés : l'interface générique s'appuie sur `/api/v1/vertical/insurance_brokerage/schema`.
- Valeurs par défaut (taux, seuils) à valider par le pack pays de chaque client.
