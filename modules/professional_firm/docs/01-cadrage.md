# 68 Cabinet juridique / comptable — Cadrage

## Objectif
Ouvrir des dossiers sans conflit d'intérêts, saisir les temps, tenir les fonds clients, facturer.

## Utilisateurs
Associé, collaborateur, assistant, comptable

## Dépendances
9 Contacts, 17 Ventes (13 Projets facultatif). Les liens vers d'autres modules passent par leurs interfaces publiques (`omni/vertical.py` : `bill`, `collect`, `stock_move`, `purchase`) ou par événements.

## Normes et cadre réglementaire
Règles déontologiques du barreau et de l'ordre des experts-comptables : conflits, lettre de mission, maniement des fonds (type CARPA), honoraire de résultat plafonné.

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Dossier | `Matter` |
| Temps passé | `TimeEntry` |
| Débours | `Disbursement` |
| Provision | `TrustTransaction` |
| Note d'honoraires | `Bill` |
| Délai | `Deadline` |

## Sous-domaines couverts
Ouverture et conflits ; barème ; temps ; fonds clients ; débours ; facturation ; délais ; en-cours et rentabilité.

Le détail des règles (RGxx), des paramètres (Pxx), des contrôles (Cxx) et des rapports (Rxx) se trouve dans `omni_manifest.yaml`, `services.py` (docstrings) et les documents générés `05-etats.md`, `06-classes.md`, `api.md`.

## Hors périmètre (version suivante ou autre module)
GED du dossier (14 Archivage), agenda des audiences partagé.

## Points ouverts
- Écrans Next.js dédiés : l'interface générique s'appuie sur `/api/v1/vertical/professional_firm/schema`.
- Valeurs par défaut (taux, seuils) à valider par le pack pays de chaque client.
