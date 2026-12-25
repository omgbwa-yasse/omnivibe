# 01b — Référentiel métier

## Normes et références
| Référence | Élément | Couverture |
|-----------|---------|-----------|
| Code de la route (pays) | Documents obligatoires du véhicule | `DocumentType.mandatory` ; RG03 bloque la tournée |
| Code de la route | Catégories de permis (B, C, CE, D…) | `Driver.licence_categories` ; `VehicleType.licence_category` ; RG04 |
| ISO 3779 | VIN (17 caractères) | `Vehicle.vin`, contrôlé (17 caractères, sans I, O, Q) |
| ISO 39001 | Sécurité routière : sinistres et analyse | `Incident` (type, gravité, responsabilité, coût) |
| ISO 4217 | Devises | montants dans la devise de l'entité |
| Preuve de livraison (POD) | Signature, nom, date-heure | `Delivery.signature_image`, `received_by`, `delivered_at`, empreinte SHA-256 |

## Logiciels de référence
| Fonction | Fleetio /   Fleet / Onfleet | Décision |
|----------|-------------------------------|----------|
| Fiche véhicule, contrats, coûts | Oui | Retenu |
| Rappels d'échéances de documents | Oui | Retenu (P03) |
| Carburant et consommation | Fleetio | Retenu, avec détection d'anomalie (P04) |
| Entretien périodique km / mois | Fleetio | Retenu (`Service`) ; bons de travail via add-on module 35 |
| Tournées et preuve de livraison | Onfleet | Retenu ; optimisation en add-on |
| Lien de suivi client | Onfleet | Retenu (P09) |
| GPS temps réel | Onfleet | Add-on `fleet_gps` |

## Glossaire
Véhicule `Vehicle` · type de véhicule `VehicleType` · chauffeur `Driver` · document du véhicule `VehicleDocument` · type de document `DocumentType` · relevé kilométrique `OdometerReading` · plein `FuelEntry` · dépense `Expense` · sinistre `Incident` · entretien périodique `Service` · zone de livraison `Zone` · livraison `Delivery` · tournée `Round` · journal de livraison `DeliveryEvent` · preuve de livraison (POD).

## Liste de profondeur
| D | Couverture |
|---|-----------|
| D01 Référentiels | Types de véhicules, types de documents, zones |
| D02 Types configurables | Type de véhicule (permis requis, capacité par défaut), type de document (obligatoire, rappel) |
| D03 Métadonnées | Exclu : champs fixes suffisants ; extension par Studio (81) |
| D04 Entrée | Création de véhicule, de livraison (manuelle, depuis un contact, depuis un document de vente) |
| D05 Vie | Statuts du véhicule, relevés, pleins, dépenses, sinistres, entretiens |
| D06 Physique | Le véhicule est l'objet physique ; immatriculation unique |
| D07 Numérique | Signature de livraison (PNG) ; pièces jointes en add-on |
| D08 Mouvements | Tournées : départ, livraisons, retour, kilométrage |
| D09 Masse | Ajout de plusieurs livraisons à une tournée |
| D10 Sortie | Réforme du véhicule ; livraison livrée, échouée ou annulée ; tournée close |
| D11 Conformité | Documents obligatoires, permis, échéances |
| D12 Organisation | Cloisonnement par entité ; véhicule rattaché à une unité |
| D13 Collaboration | Journal de livraison, notifications |
| D14 Interopérabilité | API REST ; export CSV des rapports via écran |
| D15 Publication | Lien public de suivi (sans données personnelles) |
| D16 Recherche | Recherche globale : immatriculation, numéro de livraison, destinataire |
| D17 Pilotage | Coût au km, consommation, taux de livraison réussie, échéances |
| D18 Exploitation | Valeurs par défaut idempotentes, tâche quotidienne |

## Sous-domaines
| SD | Sous-domaine | Objets | Fonctions |
|----|--------------|--------|-----------|
| SD01 | Référentiels | VehicleType, DocumentType, Zone | Listes livrées, archivage si utilisées |
| SD02 | Parc | Vehicle, Driver | Fiche, statut, permis, réforme |
| SD03 | Conformité | VehicleDocument | Échéances, rappels, blocage |
| SD04 | Usage et coûts | OdometerReading, FuelEntry, Expense, Incident | Kilométrage, consommation, anomalies, coûts |
| SD05 | Entretien | Service | Échéance km / mois, rappels |
| SD06 | Livraisons | Delivery, DeliveryEvent | Création, preuve, échec, nouvelle tentative, suivi public |
| SD07 | Tournées | Round | Planification, contrôles, départ, retour |
| SD08 | Pilotage | rapports R01–R04, indicateurs | Coûts, consommation, performance |

Test de profondeur : chaque dimension est couverte ou exclue ; 14 classes, domaine de taille moyenne (les fonctions lourdes — GPS, optimisation — sont des add-ons).
