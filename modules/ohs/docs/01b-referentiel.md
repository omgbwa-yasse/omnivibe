# 128 SST — Étape 1b : référentiel métier

## Normes et textes

| Norme / texte | Élément | Couverture | Champ, fonction ou exclusion |
|---|---|---|---|
| ISO 45001:2018 § 6.1.2 | Identification des dangers, évaluation des risques | Oui | `Hazard` (gravité × probabilité, mesures, risque résiduel, réévaluation P06) |
| ISO 45001 § 8.1.2 | Hiérarchie des mesures de prévention | Partiel | `Hazard.existing_measures`, actions préventives ; pas de typologie de mesure (0.2) |
| ISO 45001 § 9.1 | Surveillance, mesure | Oui | R02 : TF, TG, jours sans accident, suivi des actions |
| ISO 45001 § 9.2 | Audit interne | Partiel | Inspections à grille (F10) ; l'audit du système relève du module 118 |
| ISO 45001 § 10.2 | Incident, non-conformité, action corrective | Oui | `Incident`, enquête, arbre des causes, `Action` liée à une tâche |
| Code du travail du Cameroun / CNPS | Déclaration des accidents du travail dans un délai légal | Oui, délai à confirmer | P04 (72 h par défaut, **VERIFY**), P05 confirme, C05 |
| Code du travail (France) | Document unique d'évaluation des risques (DUERP) | Oui | Registre des risques exporté en CSV (R01) |
| Pratique internationale (OIT) | Taux de fréquence et de gravité | Oui | R02 ; heures estimées par P09 |
| EN 397, EN ISO 20345, EN 388, EN 166, EN 352, EN ISO 20471, EN 361, EN 149 | Normes des EPI livrés | Information | `PpeItem.standard` |

## Logiciels de référence

| Fonction | Logiciels HSE du marché | Décision |
|---|---|---|
| Déclaration d'incident par tout salarié | Oui | Retenue (P13) |
| Arbre des causes | Oui | Retenue (RG08) |
| Document unique et export | Oui | Retenu (CSV) ; modèle PDF en 0.2 |
| Permis de travail et habilitations | Oui | Retenu, relié au module 129 |
| Consignation LOTO, suivi médical, produits chimiques | Oui | Add-ons `ohs_lockout`, `ohs_medical`, `ohs_chemicals` |

## Glossaire

| Terme | Nom technique |
|---|---|
| Site, zone (unité de travail) | `Site`, `Zone` |
| Danger, risque, document unique | `Hazard`, registre R01 |
| Incident, presque-accident, accident avec arrêt | `Incident` (`kind`) |
| Victime, témoin | `Victim`, `Witness` |
| Arbre des causes | `Incident.causes` |
| Action corrective ou préventive | `Action` (+ tâche du module 12) |
| Équipement de protection individuelle | `PpeItem`, `PpeIssue` |
| Inspection, grille | `Inspection`, `InspectionTemplate` |
| Permis de travail | `PermitType`, `WorkPermit` |

## Liste de profondeur

| # | Couverture |
|---|---|
| D01 Référentiels | Sites, zones, catégories de danger, catalogue EPI, grilles, types de permis |
| D02 Types configurables | Type de permis (habilitations, précautions, durée), grille d'inspection |
| D03 Métadonnées | Exclu (0.1) : pas de champs propres au client |
| D04 Entrée | Déclaration d'incident, évaluation, remise d'EPI, demande de permis |
| D05 Vie | Enquête, réévaluation, accusé de réception, approbation |
| D06 Physique | Sites et zones ; pas de code-barres EPI (0.2) |
| D07 Numérique | Exclu 0.1 (pièces jointes via Documents plus tard) |
| D08 Mouvements | EPI remis, restitués, perdus |
| D09 Masse | Exclu 0.1 |
| D10 Sortie | Clôture, classement sans suite, archivage du risque, expiration du permis |
| D11 Conformité | Délai de déclaration, données médicales sensibles, incident jamais supprimé |
| D12 Organisation | Site rattaché à une unité ; cloisonnement par entité |
| D13 Collaboration | Actions = tâches du module 12 |
| D14 Interopérabilité | Export CSV du document unique |
| D15 Publication | Exclu (pas de portail public) |
| D16 Recherche, IA | Exclu 0.1 |
| D17 Pilotage | R02 indicateurs, tableau mensuel |
| D18 Exploitation | `ohs_defaults`, `ohs_daily`, `ohs_demo` |

Test de profondeur : 15 classes, en dessous de la fourchette ERP (20-60). Le domaine médical, LOTO et chimique est sorti en add-ons, ce qui l'explique.
