# 65 Transit — Cadrage

## Objectif
Suivre les dossiers de transit : conteneurs, déclarations, droits, débours et facturation.

## Utilisateurs
Déclarant, chef de dossier, comptable

## Dépendances
9 Contacts, 17 Ventes. Les liens vers d'autres modules passent par leurs interfaces publiques (`omni/vertical.py` : `bill`, `collect`, `stock_move`, `purchase`) ou par événements.

## Normes et cadre réglementaire
ISO 6346 (contrôle des conteneurs), nomenclature SH, régimes douaniers ; surestaries.

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Dossier | `Shipment` |
| Conteneur | `Container` |
| Déclaration | `Declaration` |
| Débours | `Charge` |
| Événement de suivi | `TrackingEvent` |

## Sous-domaines couverts
Dossiers ; conteneurs ; déclarations et droits ; débours et prestations ; suivi ; facturation.

Le détail des règles (RGxx), des paramètres (Pxx), des contrôles (Cxx) et des rapports (Rxx) se trouve dans `omni_manifest.yaml`, `services.py` (docstrings) et les documents générés `05-etats.md`, `06-classes.md`, `api.md`.

## Hors périmètre (version suivante ou autre module)
Connexion au guichet unique (ASYCUDA, GUCE).

## Points ouverts
- Écrans Next.js dédiés : l'interface générique s'appuie sur `/api/v1/vertical/freight_forwarding/schema`.
- Valeurs par défaut (taux, seuils) à valider par le pack pays de chaque client.
