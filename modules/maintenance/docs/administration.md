# 35 Maintenance — Guide de configuration

Ordre recommandé : 1) `maintenance_defaults` (types, modes, causes, remèdes) ; 2) créer un **site** par lieu,
rattaché à l'unité responsable, et ses zones ; 3) vérifier les paramètres ; 4) attribuer les droits par poste ;
5) créer les équipements, puis les plans préventifs et réglementaires.

| Code | Paramètre | Défaut | Conseil |
|------|-----------|--------|---------|
| P01 | Numéro d'ordre | `OT-{YYYY}-{SEQ:5}` | Verrouillé après le premier ordre de l'année |
| P02 | Numéro de demande | `DI-{YYYY}-{SEQ:5}` | — |
| P03 | Code équipement | `{TYPE}-{SEQ:5}` | `{TYPE}` = préfixe du type ; jamais remis à zéro |
| P04 | Coût horaire | 0 | Renseigner pour obtenir des coûts R05 utiles |
| P05 | Validation des ordres | Oui | Non pour une petite équipe |
| P06 | Codes défaillance obligatoires | Oui | Indispensable aux analyses ISO 14224 |
| P07 | Avance du préventif | 7 jours | — |
| P08 | Tâches par opération | Non | Oui si les techniciens travaillent dans « Mes tâches » |
| P09 | Demande sans équipement | Oui | — |
| P10 | Relevés croissants | Oui | Non seulement si des compteurs sont remplacés |

**Droits** (codes `maintenance.*`) : `request` (tous les employés), `view`, `manage_assets`, `triage_request`,
`plan_work`, `execute_work`, `validate_work`, `report`, `admin`. Un technicien affecté à un ordre peut l'exécuter
sans `execute_work`. Celui qui a travaillé sur un ordre ne peut pas le valider (RG15).

Configurations types : **petite structure** (P05 = non, un seul site, un responsable avec tous les droits) ;
**industrie** (P05 = oui, P06 = oui, P08 = oui, un site par usine, chefs d'équipe au périmètre de leur unité).
