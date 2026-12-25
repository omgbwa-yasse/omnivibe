# 92 Entrepôt pour tiers — Référentiel métier (v0.2)

## 1. Normes et matrice de conformité

| Norme / format | Élément | Couverture | Champ, fonction ou exclusion |
|---|---|---|---|
| GS1 GTIN | GTIN-8, -12, -13, -14, clé de contrôle modulo 10 | Oui | `Item.barcode`, RG08 `gtin_valid` |
| GS1 SSCC | 18 chiffres : extension, préfixe entreprise, référence, clé | Oui | `Parcel.sscc`, `StockUnit.sscc`, `ReceiptLine.sscc`, RG08 `sscc_for`, P07 |
| GS1-128 | Étiquette logistique imprimée | Partiel | Données SSCC fournies ; rendu code-barres par le module d'impression (121) |
| FEFO / FIFO | Premier périmé, premier sorti ; sinon premier entré | Oui | RG02 `allocate` |
| Durée de vie minimale | À la réception et à l'expédition | Oui | `Item.min_shelf_life_days`, P05, `Order.min_shelf_life_days` |
| Responsabilité du dépositaire | Plafond d'indemnisation | Oui (informatif) | `StorageAgreement.liability_limit` |
| Inventaire tournant | Comptage, écart, justification | Oui | RG12, P08, P09 |
| EDI (DESADV, INVRPT) | Échange avec le client | Non | Futur add-on ; import et export CSV des écrans génériques |

## 2. Logiciels de référence

| Fonctionnalité |   Inventaire | Manhattan / Reflex | Omni 92 |
|---|---|---|---|
| Avis d'arrivée et écarts | Oui | Oui | Retenu (RG09) |
| Rangement guidé | Règles de rangement | Oui | Retenu (RG10) |
| Réservation FEFO | Oui | Oui | Retenu (RG02, RG11) |
| Vagues | Oui | Oui | Retenu |
| SSCC | Partiel | Oui | Retenu (RG08, RG15) |
| Facturation logistique multi-tarifs | Non | Oui | Retenue (RG06, RG13, RG16) |
| Stock tiers séparé du stock propre | Propriétaire de stock | Oui | Retenu : registre propre, distinct du module 19 |

## 3. Glossaire

| Terme | Nom technique |
|---|---|
| Avis d'arrivée (ASN) | `Receipt` à l'état attendu |
| Écart de réception | `Discrepancy` |
| Rangement guidé | `PutawayTask`, `suggest_location` |
| Unité de stock, unité logistique | `StockUnit` (lot, SSCC) |
| Quarantaine, blocage | `StockUnit.hold` |
| Vague de préparation | `Wave` |
| Prélèvement | `PickTask` |
| Colis expédié | `Parcel` |
| Inventaire tournant | `CycleCount`, `CountLine` |
| Prestation annexe | `ValueAddedService` |
| Relevé de facturation | `BillingStatement` |

## 4. Sous-domaines

| SD | Sous-domaine | Classes |
|---|---|---|
| SD01 | Référentiels | Zone, LocationType, DiscrepancyReason, Location |
| SD02 | Contrats et tarifs | StorageAgreement, TariffLine |
| SD03 | Articles clients | Item |
| SD04 | Réceptions | Receipt, ReceiptLine, Discrepancy, PutawayTask |
| SD05 | Stock | StockUnit, Movement |
| SD06 | Expéditions | Wave, Order, OrderLine, PickTask, Parcel |
| SD07 | Inventaires | CycleCount, CountLine |
| SD08 | Facturation | ValueAddedService, BillingStatement |

23 classes. Le stock du client reste séparé du stock de l'entité (module 19) : seul l'entrepôt physique est partagé.
