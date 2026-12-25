# 125 Protection des données personnelles — Cadrage

| # | Information | Décision |
|---|-------------|----------|
| 1 | Module | 125 Protection des données personnelles (`privacy`) |
| 2 | Type | Module transversal de conformité |
| 3 | Problème et objectifs | Tenir le registre des traitements, répondre aux demandes des personnes dans le délai légal, déclarer et notifier les violations de données à temps, conduire les analyses d'impact. Objectifs : 100 % des demandes traitées dans le délai, aucune violation notifiable déclarée hors délai sans justification, registre revu au moins une fois par an. |
| 4 | Utilisateurs | Délégué à la protection des données ou référent (DPO) ; responsables de traitement (propriétaires métier) ; personnes chargées de traiter une demande ; tout salarié (signale une violation) ; direction (indicateurs). Les personnes concernées ne se connectent pas : leurs demandes sont saisies par le DPO (portail en add-on). |
| 5 | Modules requis | Aucun hors noyau. Contacts (9) est facultatif : s'il est installé, la recherche des données d'une personne l'interroge. D'autres modules peuvent déclarer un fournisseur de recherche. |
| 6 | Add-ons | `privacy_portal` (formulaire public de demande), `privacy_consents` (preuve des consentements), `privacy_documents` (pièces dans Archives), `privacy_vendors` (registre des sous-traitants détaillé). |
| 7 | Contraintes | RGPD (UE 2016/679) ; lois nationales sur les données personnelles (packs pays : autorité de contrôle, délais, mentions) ; Convention de Malabo (Union africaine) ; ISO/IEC 27701. Délais réglés par paramètres, jamais en dur. |
| 8 | MVP | Catégories de données, registre des traitements (finalité, base légale, catégories, destinataires, transferts, conservation, mesures, revue), demandes des personnes (vérification d'identité, prolongation, réponse ou refus motivé, recherche des données), violations (évaluation du risque, notification à l'autorité et aux personnes, délai en heures), analyses d'impact (AIPD) avec validation, rapports, indicateurs, rappels, effacement de l'identité des demandeurs après conservation. **Hors périmètre** : consentements, portail public, cartographie technique des flux (add-ons). |
| 9 | Volumes | 20 à 300 traitements, 0 à 500 demandes par an, 0 à 20 violations par an et par entité. |

## Hypothèses
- **Délais par défaut** : ce sont ceux du RGPD, à savoir 1 mois pour répondre, 2 mois de prolongation possible et 72 heures pour notifier une violation. Un pack pays les remplace.
- **Données du demandeur** : le module conserve seulement le nom, le moyen de contact et la trace de la vérification d'identité, jamais la copie d'une pièce. L'identité est effacée à l'issue du délai de conservation (P09).
