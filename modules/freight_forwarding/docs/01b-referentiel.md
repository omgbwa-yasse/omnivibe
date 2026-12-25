# 65 Transit / logistique — Référentiel métier (v0.2)

## 1. Normes et matrice de conformité

| Norme / format | Élément | Couverture | Champ, fonction ou exclusion |
|---|---|---|---|
| Incoterms 2020 (CCI) | 11 règles | Oui | `Incoterm` (livré par défaut), `Shipment.incoterm`, `Quotation.incoterm` |
| Incoterms 2020 | Qui paie le transport principal et l'assurance | Oui | `Incoterm.seller_pays_freight`, `seller_pays_insurance`, RG09 |
| Incoterms 2020 | FAS, FOB, CFR, CIF réservés au maritime | Oui | `Incoterm.sea_only`, RG09 |
| Incoterms 2020 | Transfert des risques | Oui (informatif) | `Incoterm.risk_transfer` |
| ISO 6346 | Code propriétaire, catégorie, numéro, chiffre de contrôle | Oui | RG01 `iso6346_valid` |
| ISO 6346 | Code taille et type (22G1, 45G1…) | Partiel | `Container.type` simplifié (20DV, 40HC…) ; codes complets hors périmètre |
| Système harmonisé (OMD) | Code à 6 chiffres + extension nationale | Oui | `HsCode.code`, `DeclarationLine.hs_code` (6 à 10 chiffres), RG02 |
| SH | Taux du pays | Oui | `HsCode.duty_rate`, `vat_rate`, `other_taxes_rate` (pack pays ou saisie) |
| Régimes douaniers (Kyoto révisée) | Mise à la consommation, entrepôt, export, transit | Oui | `CustomsRegime` IM4, IM7, EX1, T1 livrés |
| Régimes | Documents exigés | Oui | `CustomsRegime.required_documents`, RG07 |
| UN/LOCODE | Ports, aéroports | Oui | `Place.unlocode` |
| Connaissement, LTA IATA, CMR | Document de transport | Oui | `Shipment.transport_document`, `DocumentType` bl / awb / cmr |
| Règles de La Haye-Visby / CMR | Réserves au transporteur dans un délai | Oui | P09, RG16 `late_notice` |
| IATA | Poids volumétrique aérien (1 m³ = 167 kg) | Oui | P10, RG08 |
| EDI douane (SYDONIA, guichet unique) | Échange électronique | Non | Hors périmètre : saisie de la référence et du reçu ; futur add-on |

Les tarifs de franchise (surestaries, détention, magasinage) livrés en démonstration pour Douala sont des **exemples sans valeur légale** à remplacer par ceux des compagnies et terminaux.

## 2. Logiciels de référence

| Fonctionnalité | CargoWise |   (modules transit) | Omni 65 |
|---|---|---|---|
| Cotation → dossier | Oui | Oui | Retenue (RG10) |
| Documents par régime | Oui | Partiel | Retenue (RG07) |
| Surestaries par paliers | Oui | Non | Retenue (RG04) |
| Magasinage et détention | Oui | Non | Retenue (RG11, RG12) |
| Provisions client | Oui | Partiel | Retenue (RG13) |
| EDI douane | Oui | Non | Écartée (add-on) |
| Suivi client | Oui | Oui | Retenu (R01) |

## 3. Glossaire

| Terme | Nom technique |
|---|---|
| Dossier de transit | `Shipment` |
| Cotation | `Quotation`, `QuotationLine` |
| Régime douanier | `CustomsRegime` |
| Déclaration, liquidation | `Declaration`, `assess` |
| Ligne tarifaire SH | `HsCode` |
| Débours / prestation | `Charge.kind` |
| Provision | `Advance` |
| Surestaries (demurrage) | `FreeTimeRule(kind=demurrage)`, `demurrage()` |
| Détention | `FreeTimeRule(kind=detention)`, `detention()` |
| Magasinage | `Terminal.storage_*`, `storage()` |
| Bon à enlever | transition `release` |
| Preuve de livraison | `Haulage.received_by` |
| Réserve, litige | `CargoClaim` |

## 4. Sous-domaines

| SD | Sous-domaine | Classes |
|---|---|---|
| SD01 | Référentiels | Incoterm, DocumentType, CustomsRegime, Place, Carrier, FreeTimeRule, Terminal, HsCode |
| SD02 | Cotations | Quotation, QuotationLine |
| SD03 | Dossiers | Shipment, ShipmentDocument, Package, Container, Haulage |
| SD04 | Douane | Declaration, DeclarationLine |
| SD05 | Finances du dossier | Charge, Advance, Subcontract |
| SD06 | Suivi et litiges | TrackingEvent, CargoClaim |

24 classes. Dimensions D06 (physique : conteneurs, colis), D08 (mouvements : enlèvement, livraison, restitution), D11 (conformité douanière) couvertes ; D15 publication limitée au suivi R01 ; D16 IA exclue.
