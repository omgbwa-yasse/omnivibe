# 35 Maintenance — Étape 1b : référentiel métier, normes et sous-domaines

Statut : **proposé** (21/12/2026). Cadrage validé le 21/12/2026 (bâtiments = type d'équipement « Installation » ; signature à la clôture réservée à 77).

## 1. Normes et matrice de conformité

| Norme | Élément | Couverture | Champ, fonction ou exclusion justifiée |
|-------|---------|------------|----------------------------------------|
| EN 13306 | Bien (item), sous-ensemble | Oui | `Equipment` hiérarchique (`parent`) |
| EN 13306 | Maintenance corrective / préventive / conditionnelle / systématique | Oui | `WorkOrder.kind` ; `MaintenancePlan.trigger` (calendrier = systématique, compteur = conditionnelle d'usage) |
| EN 13306 | Défaillance, panne, temps d'arrêt | Oui | `WorkOrder.downtime_minutes`, `Equipment.status = down` |
| EN 13306 | Criticité | Oui | `Equipment.criticality` (A, B, C) |
| EN 13306 | Maintenance prédictive (surveillance d'état continue) | Exclu | Add-on `maintenance_iot` |
| EN 15341 | MTBF, MTTR, disponibilité | Oui | R02, R03 (calculés sur les ordres correctifs clos) |
| EN 15341 | Part du préventif dans le temps total | Oui | R04 |
| EN 15341 | Coût de maintenance par bien | Oui | R05 (main-d'œuvre + pièces + sous-traitance) |
| EN 15341 | Coût rapporté à la valeur de remplacement | Oui | R05, `Equipment.replacement_value` |
| ISO 14224 | Taxonomie des équipements (classe, type) | Oui | `EquipmentType` (T1) |
| ISO 14224 | Mode de défaillance | Oui | `FailureMode` (liste de valeurs) |
| ISO 14224 | Cause de défaillance | Oui | `FailureCause` |
| ISO 14224 | Action de maintenance (remède) | Oui | `Remedy` |
| ISO 14224 | Méthode de détection | Oui | `MaintenanceRequest.detection` (choix fermé) |
| ISO 55000 | Registre des actifs, cycle de vie (mise en service → réforme) | Oui | `Equipment.commissioned_on`, `scrapped_on`, états |
| ISO 55000 | Plans de gestion d'actifs pluriannuels, valeur financière | Exclu | Pilotage financier : 25 Comptabilité (immobilisations) |
| Pack pays | Contrôles réglementaires (ascenseurs, extincteurs, électricité, appareils à pression) | Oui | Plan `kind = regulatory`, organisme et n° de certificat sur l'ordre, résultat conforme / non conforme |

## 2. Logiciels de référence

| Fonctionnalité |   Maintenance | IBM Maximo | Omni 35 |
|----------------|------------------|------------|---------|
| Arbre d'équipements, sous-ensembles | Partiel (catégories) | Oui | Retenue |
| Demandes par tout employé | Oui | Oui | Retenue, + QR code |
| Préventif calendaire | Oui | Oui | Retenue |
| Préventif sur compteur | Non (sans module IoT) | Oui | Retenue (relevés manuels) |
| Gammes (check-lists) | Partiel | Oui (job plans) | Retenue |
| Codes défaillance / cause / remède | Non | Oui | Retenue (ISO 14224) |
| Temps et pièces sur l'ordre | Partiel | Oui | Retenue |
| Contrôles réglementaires | Non | Oui | Retenue |
| Achats et stock intégrés | Oui | Oui | Écartée du noyau : add-on `maintenance_stock_link` |
| Signature client | Non | Oui (mobile) | Écartée : 77 Interventions terrain |

## 3. Glossaire

| Terme | Définition | Nom technique |
|-------|------------|---------------|
| Site | Lieu géré par une unité | `Site` |
| Zone | Emplacement dans un site (bâtiment, atelier, étage) | `Location` |
| Équipement | Bien maintenu, y compris une installation ou un bâtiment | `Equipment` |
| Type d'équipement | Classe porteuse du comportement | `EquipmentType` |
| Compteur / relevé | Grandeur d'usage (heures, km, cycles) et sa mesure | `Meter`, `MeterReading` |
| Pièce de rechange | Article consommé par les ordres | `SparePart`, `EquipmentPart` |
| Demande d'intervention (DI) | Signalement d'un besoin | `MaintenanceRequest` |
| Ordre de travail (OT) | Travail planifié et exécuté | `WorkOrder` |
| Opération | Ligne de check-list d'un ordre | `WorkOrderOperation` |
| Gamme | Liste d'opérations type | `TaskList`, `TaskListStep` |
| Plan de maintenance | Déclencheur de préventif | `MaintenancePlan` |
| Pointage | Temps passé par un technicien | `LaborEntry` |
| Consommation | Pièce utilisée sur un ordre | `PartUsage` |
| Mode, cause, remède | Codification ISO 14224 | `FailureMode`, `FailureCause`, `Remedy` |

## 4. Liste de profondeur

| # | Dimension | Couverture |
|---|-----------|------------|
| D01 | Référentiels | SD01 (sites, zones), SD02 (types), SD06 (codes défaillance, gammes) |
| D02 | Types configurables | `EquipmentType` : préfixe, criticité par défaut, compteur par défaut, plan type |
| D03 | Métadonnées | `EquipmentType.spec_fields` (caractéristiques techniques par type, JSON validé) ; profils complets via Studio (81) |
| D04 | Entrée | Création, import Excel des équipements (module 123), demande par QR code |
| D05 | Vie | Ordres, relevés, changements d'état, historique |
| D06 | Physique | Site → zone → équipement, QR code imprimable |
| D07 | Numérique | Photos et rapports en pièces jointes du noyau ; versement en 14 si installé |
| D08 | Mouvements | Déplacement d'un équipement entre zones tracé (`EquipmentMove`) |
| D09 | Opérations de masse | Actions groupées : générer le préventif, affecter, imprimer QR ; pas de chariot (inutile) |
| D10 | Sortie | Mise hors service, réforme avec motif ; ordre clos, validé |
| D11 | Conformité | Contrôles réglementaires, certificats, échéances |
| D12 | Organisation | Site rattaché à une unité ; droits au périmètre unité |
| D13 | Collaboration | Tâches (12) par opération ; commentaires via l'historique |
| D14 | Interopérabilité | Export CSV/Excel ; import des équipements ; API REST |
| D15 | Publication | Page publique de signalement par QR code : exclue du MVP (sécurité), demande connectée seulement |
| D16 | Recherche et IA | Recherche globale (122) sur équipements et ordres |
| D17 | Pilotage | R01–R06 |
| D18 | Exploitation | `defaults.py` idempotent, tâche planifiée de génération du préventif |

## 5. Carte des sous-domaines

| SD | Sous-domaine | Objets | Fonctions clés |
|----|--------------|--------|----------------|
| SD01 | Implantation | Site, Location | Arbre, rattachement à l'unité |
| SD02 | Parc d'équipements | EquipmentType, Equipment, EquipmentMove | Fiche, criticité, garantie, états, réforme, QR |
| SD03 | Compteurs | Meter, MeterReading | Relevés croissants, déclenchement du préventif |
| SD04 | Pièces | SparePart, EquipmentPart | Nomenclature par équipement, coût unitaire |
| SD05 | Demandes | MaintenanceRequest | Signalement, triage, conversion, refus motivé |
| SD06 | Ordres de travail | WorkOrder, WorkOrderOperation, LaborEntry, PartUsage, FailureMode, FailureCause, Remedy | Planifier, exécuter, clôturer, valider, coûts |
| SD07 | Préventif et réglementaire | MaintenancePlan, TaskList, TaskListStep | Échéances, génération automatique, certificats |
| SD08 | Pilotage | (lectures) | R01–R06 |

## 6. Test de profondeur

- [x] D01–D18 couvertes ou exclues avec raison.
- [x] Chaque sous-domaine a un référentiel ou paramètre, un cycle complet, un rapport ou export.
- [x] Matrice de conformité sans élément sans décision.
- [x] 21 classes (dont 6 de configuration) : domaine de taille moyenne, cohérent.
