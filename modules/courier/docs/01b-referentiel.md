# 93 Coursier — Référentiel métier (v0.2)

## 1. Normes et cadre

| Référence | Élément | Couverture | Champ, fonction ou exclusion |
|---|---|---|---|
| Données personnelles (module 125, loi n° 2024/017 au Cameroun, RGPD ailleurs) | Minimisation, durée de conservation | Oui | Nom et téléphone du destinataire effacés après P17 jours (RG18) |
| Contre-remboursement | Encaissement tracé, remise des espèces | Oui | Module 28 (`request_payment`, `confirm_payment`), `CashRemittance` (RG05, RG10) |
| Plafond d'espèces par livreur | Limitation du risque | Oui | `Courier.cash_limit`, P13 (RG09) |
| Preuve de livraison | Code, nom du réceptionnaire, photo | Oui | `delivery_code`, `delivered_to`, `proof_photo` (RG04) |
| Code de la route | Permis et assurance des livreurs motorisés | Oui | `CourierDocument`, P19 (RG14) |
| Géolocalisation | Coordonnées WGS 84 | Oui | `lat`, `lng` ; distance orthodromique × coefficient route (P04) |
| Calcul d'itinéraire routier | Distance réelle | Non | Hors périmètre (service cartographique externe) ; coefficient P04 |

## 2. Logiciels de référence

| Fonctionnalité | Applications de livraison du marché | Onfleet / Tookan | Omni 93 |
|---|---|---|---|
| Prix par zones | Oui | Oui | Retenu (RG01) |
| Affectation au plus proche | Oui | Oui | Retenue (RG02) |
| Arrêts multiples | Oui | Oui | Retenus (RG08) |
| Tournées optimisées | Partiel | Oui | Retenues, plus proche voisin (RG15) |
| Comptes marchands et reversements | Oui | Partiel | Retenus (RG12) |
| Remise des espèces avec écart | Partiel | Non | Retenue (RG10) |
| Application mobile native | Oui | Oui | Écartée : web responsive (règle Omni) |

## 3. Glossaire

| Terme | Nom technique |
|---|---|
| Course | `CourierOrder` |
| Arrêt | `Stop` |
| Tournée | `Route` |
| Zone, tarif de zone à zone | `Zone`, `ZoneFare` |
| Niveau de service | `ServiceLevel` |
| Marchand | `Merchant` |
| Reversement au marchand | `MerchantPayout` |
| Rémunération du livreur | `CourierPayout` |
| Remise d'espèces | `CashRemittance` |
| Incident | `Incident`, `IncidentType` |
| Historique | `OrderEvent` |

## 4. Sous-domaines

| SD | Sous-domaine | Classes |
|---|---|---|
| SD01 | Référentiels | Zone, ZoneFare, ServiceLevel, IncidentType |
| SD02 | Marchands | Merchant, MerchantPayout |
| SD03 | Livreurs | Courier, CourierDocument, CourierPayout, TrackPoint |
| SD04 | Courses et tournées | CourierOrder, Stop, Route, OrderEvent |
| SD05 | Incidents, espèces, satisfaction | Incident, CashRemittance, Rating |

17 classes. Distinct de la flotte de l'entité (36) ; reçoit des colis de 64 par événement à venir.
