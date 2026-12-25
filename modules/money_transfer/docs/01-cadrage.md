# 98 Transfert d'argent et change — Cadrage

## Objectif
Envoyer et payer des transferts par corridor et tenir un bureau de change, sous contrôle LBC/FT.

## Utilisateurs
Caissier, responsable conformité, gestionnaire de réseau

## Dépendances
9 Contacts, 28 Paiements ; pack compliance_aml. Les liens vers d'autres modules passent par leurs interfaces publiques (`omni/vertical.py` : `bill`, `collect`, `stock_move`, `purchase`) ou par événements.

## Normes et cadre réglementaire
Réglementation des changes CEMAC / UEMOA, GAFI (vigilance, déclaration de soupçon), plafonds par corridor.

## Glossaire
| Terme métier | Nom technique |
|---|---|
| Point de service | `Agent` |
| Corridor | `Corridor` |
| Transfert (MTCN) | `Transfer` |
| Fonds de caisse | `Float` |
| Opération de change | `Exchange` |

## Sous-domaines couverts
Réseau et caisses ; corridors et grilles ; cours ; envoi, gel conformité, paiement par code ; annulation ; change ; commissions.

Le détail des règles (RGxx), des paramètres (Pxx), des contrôles (Cxx) et des rapports (Rxx) se trouve dans `omni_manifest.yaml`, `services.py` (docstrings) et les documents générés `05-etats.md`, `06-classes.md`, `api.md`.

## Hors périmètre (version suivante ou autre module)
Intégration aux réseaux internationaux, mobile money sortant.

## Points ouverts
- Écrans Next.js dédiés : l'interface générique s'appuie sur `/api/v1/vertical/money_transfer/schema`.
- Valeurs par défaut (taux, seuils) à valider par le pack pays de chaque client.
