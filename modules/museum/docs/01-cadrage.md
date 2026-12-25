# 72 Musée — Cadrage

## Objectif
Inventorier et gérer les collections selon Spectrum : entrées, inventaire, mouvements, prêts, conservation.

## Utilisateurs
Conservateur, régisseur, restaurateur

## Dépendances
9 Contacts. Les liens vers d'autres modules passent par leurs interfaces publiques (`omni/vertical.py` : `bill`, `collect`, `stock_move`, `purchase`) ou par événements.

## Normes et cadre réglementaire
Spectrum 5.1 (procédures primaires), code de déontologie de l'ICOM, convention UNESCO 1970, LIDO 1.1 (export).

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Entrée | `Entry` |
| Objet / numéro d'inventaire | `MuseumObject` |
| Mouvement | `Movement` |
| Constat d'état | `ConditionCheck` |
| Prêt | `Loan` |
| Exposition | `Exhibition` |

## Sous-domaines couverts
Entrées ; inventaire et provenance ; localisation ; constats et restaurations ; prêts entrants et sortants ; expositions ; export LIDO.

Le détail des règles (RGxx), des paramètres (Pxx), des contrôles (Cxx) et des rapports (Rxx) se trouve dans `omni_manifest.yaml`, `services.py` (docstrings) et les documents générés `05-etats.md`, `06-classes.md`, `api.md`.

## Hors périmètre (version suivante ou autre module)
Billetterie (18 Caisse), médias (14 Archivage).

## Points ouverts
- Écrans Next.js dédiés : l'interface générique s'appuie sur `/api/v1/vertical/museum/schema`.
- Valeurs par défaut (taux, seuils) à valider par le pack pays de chaque client.
