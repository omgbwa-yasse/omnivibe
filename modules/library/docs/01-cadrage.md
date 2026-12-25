# 71 Bibliothèque — Cadrage

## Objectif
Cataloguer en MARC, prêter, réserver et publier un OPAC, en reprenant les données de Koha ou PMB.

## Utilisateurs
Bibliothécaire, catalogueur, agent de prêt, lecteur (OPAC)

## Dépendances
9 Contacts. Les liens vers d'autres modules passent par leurs interfaces publiques (`omni/vertical.py` : `bill`, `collect`, `stock_move`, `purchase`) ou par événements.

## Normes et cadre réglementaire
MARC 21 et UNIMARC (notices), MARCXML (échange), exemplaires Koha 952 / UNIMARC 995 ; Z39.50 et RDA hors périmètre.

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Notice | `Record` |
| Exemplaire | `Item` |
| Cote | `call_number` |
| Lecteur | `Patron` |
| Prêt | `Loan` |
| Réservation | `Hold` |
| Amende | `Fine` |

## Sous-domaines couverts
Catalogue MARC ; exemplaires ; lecteurs et catégories ; circulation ; réservations ; amendes ; OPAC ; import / export.

Le détail des règles (RGxx), des paramètres (Pxx), des contrôles (Cxx) et des rapports (Rxx) se trouve dans `omni_manifest.yaml`, `services.py` (docstrings) et les documents générés `05-etats.md`, `06-classes.md`, `api.md`.

## Hors périmètre (version suivante ou autre module)
Z39.50 / SRU, autorités, périodiques (bulletinage).

## Points ouverts
- Écrans Next.js dédiés : l'interface générique s'appuie sur `/api/v1/vertical/library/schema`.
- Valeurs par défaut (taux, seuils) à valider par le pack pays de chaque client.
