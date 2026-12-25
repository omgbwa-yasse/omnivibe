# 35 Maintenance — Étape 1 : cadrage

Statut : **proposé** (21/12/2026). Pas de code existant. Premier module du groupe 6 (Opérations, gouvernance et support).

## 1. Récapitulatif

| # | Information | Valeur retenue |
|---|-------------|----------------|
| 1 | Module | 35 Maintenance, identifiant `maintenance` |
| 2 | Type | Transversal (réutilisé par 77 Interventions terrain, 85 Mines, 128 SST, verticaux industriels) |
| 3 | Problème | Pannes découvertes trop tard, entretiens préventifs oubliés, aucun historique par équipement, coût de maintenance inconnu, pièces cherchées au dernier moment |
| 3 | Objectifs | ≥ 95 % des préventifs réalisés à l'échéance ; MTBF, MTTR et disponibilité calculés chaque mois par équipement ; coût total (main-d'œuvre + pièces + sous-traitance) par équipement ; 100 % des demandes tracées jusqu'à clôture |
| 4 | Utilisateurs | Tout employé (signaler une panne), technicien, chef d'équipe maintenance, responsable maintenance, magasinier (pièces, sans module Stock), direction ; prestataire externe (lecture de ses ordres via add-on) |
| 5 | Requis | `tasks` (12) : chaque ordre de travail peut générer ses tâches d'exécution — profondeur 1. Facultatifs par événements : 19 Stock (pièces), 14 Archivage (plans, notices), 9 Contacts (fournisseurs, prestataires), 128 SST (permis de travail) |
| 6 | Add-ons | Obligatoires : aucun. Conditionnels : aucun. Facultatifs : `maintenance_iot` (compteurs et alertes capteurs), `maintenance_stock_link` (pièces tirées du module 19), `maintenance_contractors` (portail prestataires) |
| 7 | Contraintes | Normes EN 13306 (terminologie), EN 15341 (indicateurs), ISO 55000 (gestion d'actifs), ISO 14224 (codification des défaillances) ; contrôles réglementaires périodiques (ascenseurs, extincteurs, appareils à pression, électricité) dont la périodicité dépend du pack pays |
| 8 | Volumes | 50 à 20 000 équipements par entité ; 100 à 5 000 ordres de travail par mois |

## 2. Périmètre MVP

**Inclus** :
- Arbre des équipements (site → zone → équipement → sous-ensemble), types configurables, criticité, fiche technique, garantie, compteurs (heures, km, cycles) et relevés.
- Demandes d'intervention (tout employé, QR code de l'équipement), triage, conversion en ordre de travail.
- Ordres de travail correctifs, préventifs, réglementaires, d'amélioration : planification, affectation, temps passés, pièces consommées, sous-traitance, causes et remèdes codifiés, clôture et validation.
- Plans de maintenance préventive : déclenchement calendaire, par compteur ou mixte, gammes (check-lists d'opérations), génération automatique des ordres.
- Contrôles réglementaires périodiques avec organisme, certificat et échéance.
- Catalogue simple de pièces de rechange par équipement (consommation sans gestion de stock si 19 absent).
- Indicateurs : MTBF, MTTR, disponibilité, taux de préventif, coût par équipement, retard du préventif.

**Exclus** : gestion de stock réelle et achats (19/achats, add-on de liaison), télémétrie (add-on IoT), portail prestataires (add-on), amortissement comptable des équipements (25 Comptabilité).

## 3. Décisions par défaut

1. Un équipement ne se supprime jamais après un premier ordre de travail : il est mis hors service puis réformé (patron T6).
2. Les techniciens sont des utilisateurs Omni (`users`), pas des `hr.Employee` : le module 31 n'est pas encore codé et la dépendance serait superflue.
3. Les tâches (12) sont facultatives par ordre : un ordre simple n'en crée pas ; une gamme de plusieurs opérations peut en générer une par opération (paramètre).
4. Le coût horaire de main-d'œuvre est un paramètre par entité, surchargeable par technicien.

## 4. Hypothèses

- H1. Un site de maintenance est rattaché à une unité (`org.Unit`), sans dépendance à un module Immobilier.
- H2. La devise des coûts est celle de l'entité (module 4 Localisation).
- H3. Les fichiers (photos de panne, rapports) utilisent le stockage protégé du noyau ; si 14 Archivage est installé, ils y sont versés.

## 5. Points ouverts

1. Faut-il gérer la maintenance de **bâtiments** (locaux, installations) dans ce module, ou la réserver à un futur module Immobilier ? Proposition : oui, un bâtiment est un équipement de type « Installation ».
2. Signature du technicien et du demandeur à la clôture : dans le MVP ou réservée à 77 Interventions terrain ? Proposition : réservée à 77.
