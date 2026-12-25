# 49 Garage — Référentiel métier, normes et sous-domaines

## 1. Normes et références

| Référence | Élément | Couverture | Champ, fonction ou exclusion |
|---|---|---|---|
| ISO 3779 (VIN) | 17 caractères, sans I, O, Q | Oui | `Vehicle.vin`, `services.validate_vehicle` (RG20) |
| ISO 3779 / FMVSS 115 | Chiffre de contrôle (9e caractère) | Paramétrable | P17 `vin.check_digit` (véhicules nord-américains ; non exigé en Europe ni en Afrique) |
| ISO 4030 (VIN, emplacement) | Emplacement physique du VIN | Exclu | Sans objet pour un logiciel |
| Pratique de la profession (ordre de réparation) | Accord écrit du client avant travaux, au-delà d'un montant | Oui | P03, `Quote`, RG03, RG08 |
| Garantie légale des réparations | Durée de garantie sur pièces et main-d'œuvre | Oui | P04, `Operation.warranty_days`, `Warranty`, RG07, RG16 |
| Plans d'entretien constructeur | Intervalles km / mois | Oui | `ServicePlan`, `ServicePlanItem`, RG05, RG17 |
| Campagnes de rappel constructeur | Véhicules concernés par marque, modèle, années, VIN | Oui | `RecallCampaign`, `RecallMatch`, RG18 |
| Données personnelles (module 125) | Propriétaire, permis du conducteur du véhicule de courtoisie | Oui | Champs signalés sensibles dans 06 ; finder à brancher |

## 2. Logiciels de référence

| Fonction | Logiciels d'atelier du marché (GMAO garage, DMS de concession) | Omni 49 v0.2 |
|---|---|---|
| Ordre de réparation, devis, facture | Oui | Retenu |
| Devis versionné et signé | Oui (DMS) | Retenu (`Quote`, version, accepté par) |
| Temps barème et temps pointé, efficacité | Oui | Retenu (`Job`, `TimeEntry`, R04) |
| Planning des ponts | Oui | Retenu (`Bay`, `Booking`, R03) |
| Pièces : réservation, commande, réception | Oui | Retenu (`PartRequest`, module 18) |
| Sous-traitance | Oui | Retenu (`Sublet`) |
| Contrôle qualité | Variable | Retenu, indépendance paramétrable (P10) |
| Garanties et retours | Oui | Retenu |
| Rappels d'entretien | Oui | Retenu (tâche de nuit) |
| Campagnes de rappel | DMS de marque | Retenu (saisie manuelle des campagnes) |
| Véhicules de courtoisie | Oui | Retenu |
| Diagnostic OBD connecté | Haut de gamme | Écarté (hors MVP) |
| Expertise et facturation assureur | Oui | Add-on `garage_insurance` |

## 3. Glossaire

| Terme | Définition | Nom technique |
|---|---|---|
| Ordre de réparation (OR) | Dossier d'un passage du véhicule à l'atelier | `RepairOrder` |
| Réception / état des lieux | Constat contradictoire à l'arrivée, signé par le client | `CheckIn` |
| Devis | Version figée des lignes proposée au client | `Quote` |
| Opération | Travail élémentaire facturé au temps barème | `Job` |
| Barème (temps barème) | Temps forfaitaire d'une opération | `Operation.standard_hours` |
| Pointage | Temps réellement passé par un mécanicien | `TimeEntry` |
| Pont / poste | Emplacement de travail de l'atelier | `Bay` |
| Métier, taux horaire | Mécanique, électricité, carrosserie, peinture | `LabourRate` |
| Sous-traitance | Travail confié à un tiers et refacturé | `Sublet` |
| Contrôle qualité | Vérification avant restitution | `QualityCheck` |
| Garantie | Couverture d'une ligne livrée, par date et kilométrage | `Warranty` |
| Retour sous garantie | Réclamation du client couverte par une garantie | `WarrantyClaim` |
| Plan d'entretien | Intervalles de révision | `ServicePlan` |
| Rappel d'entretien | Relance du propriétaire avant échéance | `ServiceReminder` |
| Campagne de rappel | Rappel constructeur d'une série de véhicules | `RecallCampaign` |
| Véhicule de courtoisie | Véhicule prêté pendant la réparation | `CourtesyVehicle`, `CourtesyLoan` |

## 4. Liste de profondeur (D01–D18)

| # | Dimension | Couverture |
|---|---|---|
| D01 | Référentiels | SD01 : ponts, métiers et taux, barème, plans d'entretien, points de contrôle, campagnes |
| D02 | Types configurables | `Bay.kind`, `LabourRate`, `Operation` (temps, garantie, pièces) |
| D03 | Métadonnées | Points de contrôle libres (`CheckIn.points`, `QualityCheck.points`) ; profils de métadonnées : exclus (pas de besoin) |
| D04 | Entrée | Rendez-vous, accueil sans rendez-vous, interface des modules 63 et 64, rappel, retour sous garantie |
| D05 | Vie | Devis versionnés, opérations, pointage, pièces, sous-traitance |
| D06 | Physique | Ponts ; véhicules de courtoisie ; emplacement des clés : exclu |
| D07 | Numérique | Photos et pièces jointes : module Documents (14), hors MVP |
| D08 | Mouvements | Sorties de stock, prêts de courtoisie (sortie, retour, état) |
| D09 | Opérations de masse | Scan des campagnes, rappels de nuit |
| D10 | Sortie | Livraison facturée, annulation motivée, archivage |
| D11 | Conformité | Accord du client, garanties, VIN |
| D12 | Organisation | Cloisonnement par entité ; un atelier = une entité ou une unité |
| D13 | Collaboration | Réceptionnaire, mécaniciens, contrôleur ; quatre yeux sur le contrôle qualité (P10) |
| D14 | Interopérabilité | API REST, événements `garage.*`, interface `open_repair_order` |
| D15 | Publication | Add-on de prise de rendez-vous en ligne |
| D16 | Recherche et IA | Recherche par immatriculation, VIN ; IA : exclue |
| D17 | Pilotage | R01–R04, 12 indicateurs |
| D18 | Exploitation | Valeurs par défaut idempotentes, tâche `garage_daily`, migration de reprise v0.1 |

## 5. Sous-domaines

| SD | Sous-domaine | Classes | Fonctions clés |
|---|---|---|---|
| SD01 | Référentiels d'atelier | Bay, LabourRate, Operation, ServicePlan, ServicePlanItem, InspectionPoint | Barème, taux, plans, points de contrôle |
| SD02 | Véhicules clients | Vehicle | VIN, kilométrage daté, plan d'entretien, historique (R01) |
| SD03 | Rendez-vous et réception | Booking, CheckIn | Planning des ponts, arrivée → OR, état des lieux signé |
| SD04 | Ordres et devis | RepairOrder, Quote | Cycle de l'OR, devis versionnés, accord, tolérance |
| SD05 | Travaux | Job, TimeEntry, RepairLine, PartRequest, Sublet, QualityCheck | Barème, pointage, pièces, sous-traitance, contrôle |
| SD06 | Après-vente | Warranty, WarrantyClaim, ServiceReminder, RecallCampaign, RecallMatch | Garanties, retours gratuits, rappels, campagnes |
| SD07 | Mobilité | CourtesyVehicle, CourtesyLoan | Prêt, retour, jours facturés |

## 6. Test de profondeur

- [x] D01–D18 couvertes ou exclues avec raison.
- [x] Chaque sous-domaine a un référentiel ou paramètre, un cycle de vie, un rapport ou un export (API CSV du socle).
- [x] Matrice de conformité sans élément sans décision.
- [x] 24 classes (cible 20 à 60).
