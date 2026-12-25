# 35 Maintenance — Étape 2 : spécification fonctionnelle

## 2.1 Arbre des fonctionnalités

| Code | Fonctionnalité | MoSCoW | Cible |
|------|----------------|--------|-------|
| F01 | Gérer les sites et zones | Doit | MVP |
| F02 | Gérer les équipements (fiche, arbre, types, criticité, garantie, QR) | Doit | MVP |
| F03 | Mettre hors service, remettre en service, réformer, déplacer un équipement | Doit | MVP |
| F04 | Saisir les relevés de compteur | Doit | MVP |
| F05 | Gérer les pièces de rechange et la nomenclature | Devrait | MVP |
| F06 | Signaler une panne (demande d'intervention) | Doit | MVP |
| F07 | Trier une demande : accepter (créer l'OT) ou refuser | Doit | MVP |
| F08 | Créer et planifier un ordre de travail | Doit | MVP |
| F09 | Exécuter un ordre : démarrer, suspendre, reprendre, opérations, temps, pièces | Doit | MVP |
| F10 | Terminer un ordre (rapport, codes défaillance, temps d'arrêt) | Doit | MVP |
| F11 | Valider ou rouvrir un ordre terminé | Doit | MVP |
| F12 | Annuler un ordre | Doit | MVP |
| F13 | Gérer les gammes | Devrait | MVP |
| F14 | Gérer les plans préventifs et réglementaires | Doit | MVP |
| F15 | Générer automatiquement le préventif échu | Doit | MVP |
| F16 | Tableaux de bord et rapports R01–R06 | Doit | MVP |
| F17 | Import des équipements | Devrait | MVP (module 123) |
| F18 | Lien avec le stock (19) | Pourrait | Add-on `maintenance_stock_link` |
| F19 | Capteurs IoT | Pourrait | Add-on `maintenance_iot` |

## 2.2 Grille standard (objets principaux)

| # | Equipment | MaintenanceRequest | WorkOrder | MaintenancePlan |
|---|-----------|--------------------|-----------|-----------------|
| S01 Création | Oui : nom, type, site obligatoires ; code auto | Oui : description ; équipement si P09 = non | Oui : type, titre ; équipement ou zone | Oui : équipement, déclencheur, intervalle |
| S02 Modification | Oui sauf réformé | Seulement à l'état Nouvelle | Champs de planification jusqu'à Terminé ; rien après Validé | Oui ; recalcul de l'échéance |
| S03 Duplication | Oui (sans code, compteurs, historique) | Non (inutile) | Non | Non |
| S04 Archivage | Réforme = sortie définitive | Non | Non | Désactivation (`is_active`) |
| S05 Suppression | Interdite après un OT (T6) | Interdite | Interdite : annulation motivée | Interdite si un OT généré ; sinon autorisée |
| S06 Numérotation | P03 | P02 | P01, sans trou | Non |
| S07 Listes | Filtres site, type, état, criticité | Filtres état, site | Filtres état, type, technicien, retard ; vue calendrier (front) | Filtres échéance |
| S08 Vues enregistrées | Non (filtres d'URL) | Non | Non | Non |
| S09 Recherche | Code, nom, n° de série ; globale 122 | N°, description | N°, titre ; globale 122 | Nom |
| S10 Actions groupées | Impression QR | — | Affectation | Générer maintenant |
| S11 Import | Oui (123) | Non | Non | Non |
| S12 Export | CSV | CSV | CSV | — |
| S13 Pièces jointes | Noyau (photos, notices) | Photo | Rapports, certificats | — |
| S14 Discussion | Non (historique) | Non | Non | Non |
| S15 Historique | Audit (6) | Audit | Audit | Audit |
| S16 Activités | — | — | Tâches (12) si P08 | — |
| S17 Notifications | N05 | N01, N02 | N03, N04 | N06 |
| S18 Impression | Fiche + QR | — | Bon de travail (121) | — |
| S19 Catégories | Type | Urgence | Type, priorité | — |
| S20 Champs perso | `spec_fields` du type ; Studio | Studio | Studio | — |
| S21 Validation | — | Triage | Validation si P05 | — |
| S22 Multi-entité | Cloisonné | Cloisonné | Cloisonné | Cloisonné |
| S23 Devise | Devise de l'entité | — | Coûts en devise de l'entité | — |
| S24 Portail | Non | Add-on prestataires | Add-on prestataires | Non |
| S25 Rapports | R05, R06 | R01 | R01–R04 | R04 |
| S26 Tâches planifiées | — | — | Relance retard | Génération du préventif |
| S27 API | Oui | Oui | Oui | Oui |
| S28 MCP | Lecture | Écriture (signaler) | Lecture | — |
| S29 Données perso | Aucune | Nom du demandeur (utilisateur) | Technicien | — |
| S30 Hors-ligne | Non | Non | Non (77 le fera) | Non |
| S31 Accessibilité | Oui | Oui | Oui | Oui |
| S32 Type | Oui (T1) | Non | `kind` fermé | `kind` fermé |
| S33 Métadonnées | `spec_fields` | Non | Non | Non |
| S34 Emplacement | Site → zone (T3) | — | — | — |
| S35 Mouvements | `EquipmentMove` (T4) | — | — | — |
| S36 Panier | Non (actions groupées suffisent) | — | — | — |
| S37 Garde-fou | Oui | Oui | Oui | Oui |
| S38 Versions | Non | Non | Non | Non |
| S39 Signature | Non (77) | Non | Non (77) | Non |
| S40 Interop | CSV | — | — | — |
| S41 Indexation | Non | Non | Non | Non |
| S42 Quotas | Nombre d'équipements selon forfait (124) | — | — | — |

## 2.3 Fiches détaillées

### F02 — Gérer les équipements
**Acteurs** : responsable maintenance (crée, modifie). **Déclencheur** : nouvel équipement.
**Déroulement** : 1. choisir le type, le site, la zone, éventuellement l'équipement parent ; 2. saisir nom, fabricant, modèle, n° de série, dates de mise en service et fin de garantie, valeur de remplacement, caractéristiques du type ; 3. valider : code attribué (P03, jeton `{TYPE}` = préfixe du type), criticité = celle du type si non saisie, compteur par défaut du type créé.
**Exceptions** : zone d'un autre site → refus (RG02) ; parent d'un autre site → refus (RG03) ; cycle dans l'arbre → refus (RG03).
**Règles** : RG01–RG03. **Paramètres** : P03. **Événement** : `maintenance.equipment_created`.
**Critères d'acceptation**
- Étant donné un type de préfixe « POMP », quand on crée un équipement, alors son code suit P03 et sa criticité est celle du type.
- Étant donné une zone d'un autre site, quand on crée l'équipement, alors le champ `location` est refusé.

### F03 — Changer l'état d'un équipement
Hors service (motif), remise en service, réforme (motif, date ; refusée si un OT est ouvert, RG05), déplacement (nouvelle zone ; trace `EquipmentMove`). Un équipement réformé n'accepte plus aucun OT ni relevé (RG04).
- Étant donné un OT ouvert, quand on réforme l'équipement, alors l'action est refusée.

### F04 — Relevés de compteur
Valeur ≥ dernière valeur si P10 (RG06). Chaque relevé met à jour `Meter.current_value` puis réévalue les plans sur ce compteur (RG11).
- Étant donné un compteur à 1 200 h et P10 = oui, quand on relève 1 100 h, alors le relevé est refusé.

### F06 — Signaler une panne
**Acteurs** : tout utilisateur ayant `maintenance.request`. Équipement facultatif si P09. Urgence (basse, normale, haute, arrêt), méthode de détection, description. Numéro P02. N01 aux responsables.
- Étant donné P09 = non, quand on signale sans équipement, alors la demande est refusée.

### F07 — Trier une demande
Accepter → crée un OT correctif lié (priorité dérivée de l'urgence, RG07), demande « Convertie ». Refuser → motif obligatoire, N02 au demandeur. Une seule conversion (RG08).

### F08 — Créer et planifier un OT
Type (correctif, préventif, réglementaire, amélioration), titre, équipement, priorité, échéance, début prévu, technicien, unité, gamme (copie des étapes en opérations). Numéro P01 sans trou. Planifier = technicien et date de début prévus → état « Planifié », N03 au technicien. Si P08, une tâche (12) par opération.

### F09 — Exécuter
Démarrer (Planifié → En cours ; si l'ordre arrête l'équipement, l'équipement passe « En panne », RG09), suspendre avec motif, reprendre, cocher les opérations avec résultat et mesure, pointer les temps (taux = technicien ou P04), consommer des pièces (coût unitaire figé au moment de la saisie, RG10).

### F10 — Terminer
Rapport obligatoire ; pour un correctif, mode, cause et remède obligatoires si P06 (RG12) ; opérations obligatoires toutes faites (RG13) ; temps d'arrêt calculé ou saisi ; pour un réglementaire, résultat conforme/non conforme et n° de certificat (RG14). L'équipement repasse « En service » s'il était en panne et qu'aucun autre OT ne l'arrête. Plan lié : dernière réalisation mise à jour et prochaine échéance recalculée (RG11). Si P05 = non, l'ordre est directement validé.

### F11 — Valider / rouvrir
Le valideur ne peut pas être le technicien pointé (séparation, RG15). Rouvrir : Terminé → En cours avec motif.

### F12 — Annuler
Depuis Brouillon, Planifié, Suspendu ; motif obligatoire ; jamais depuis En cours, Terminé ou Validé.

### F14 / F15 — Plans et génération
Déclencheur calendrier (intervalle en jours), compteur (intervalle en unités), ou les deux (premier atteint). Prochaine échéance = dernière réalisation + intervalle (RG11). La tâche quotidienne crée un OT préventif ou réglementaire quand l'échéance est à moins de P07 jours ou le seuil compteur atteint, **sauf si un OT ouvert existe déjà pour ce plan** (RG16). N06 au responsable.
- Étant donné un plan échu avec un OT ouvert, quand la génération tourne deux fois, alors un seul OT existe.

## 2.4 Règles de gestion

| Code | Règle | Paramètre | F |
|------|-------|-----------|---|
| RG01 | Code équipement unique par entité, attribué par séquence | P03 | F02 |
| RG02 | La zone appartient au site de l'équipement ; le site à l'entité | — | F02 |
| RG03 | Parent dans le même site, sans cycle | — | F02 |
| RG04 | Équipement réformé : aucun OT, relevé, déplacement | — | F03, F04, F08 |
| RG05 | Réforme refusée si un OT est ouvert | — | F03 |
| RG06 | Relevé croissant | P10 | F04 |
| RG07 | Priorité OT = urgence de la demande (arrêt → urgente) | — | F07 |
| RG08 | Une demande ne se convertit qu'une fois, seulement à l'état Nouvelle | — | F07 |
| RG09 | OT « arrête l'équipement » démarré → équipement En panne ; retour En service à la fin si aucun autre OT bloquant | — | F09, F10 |
| RG10 | Coût = Σ minutes/60 × taux + Σ quantité × coût unitaire + coût externe | P04 | F09, R05 |
| RG11 | Prochaine échéance = dernière réalisation + intervalle ; seuil compteur = dernier relevé de réalisation + intervalle | — | F14 |
| RG12 | Correctif terminé : mode, cause, remède | P06 | F10 |
| RG13 | Toutes les opérations obligatoires faites avant de terminer | — | F10 |
| RG14 | Réglementaire terminé : résultat et certificat | — | F10 |
| RG15 | Le valideur n'a pas pointé sur l'ordre | — | F11 |
| RG16 | Un seul OT ouvert par plan | P07 | F15 |

## 2.5 Notifications

| Code | Événement | Destinataires | Canaux |
|------|-----------|---------------|--------|
| N01 | `maintenance.request_created` | Titulaires de `maintenance.triage_request` | In-app, email |
| N02 | `maintenance.request_rejected` | Demandeur | In-app |
| N03 | `maintenance.work_order_planned` | Technicien | In-app, email |
| N04 | OT en retard (tâche quotidienne) | Technicien, responsables | In-app |
| N05 | Garantie qui expire sous 30 jours | Responsables | In-app |
| N06 | `maintenance.preventive_generated` | Responsables | In-app |

## 2.6 Rapports

| Code | Indicateur | Formule |
|------|------------|---------|
| R01 | Carnet de commandes | OT ouverts par état et priorité ; en retard = échéance < aujourd'hui |
| R02 | MTBF par équipement | (jours de la période × 24 − heures d'arrêt) / nombre de correctifs |
| R03 | MTTR | Σ temps d'arrêt des correctifs / nombre de correctifs (heures) |
| R04 | Taux de préventif et respect du préventif | OT préventifs+réglementaires / OT clos ; préventifs terminés avant échéance / préventifs terminés |
| R05 | Coût par équipement | RG10 sur les OT terminés ou validés de la période |
| R06 | Disponibilité | (heures période − heures d'arrêt) / heures période |

## 2.7 Droits par défaut

| Action | Employé | Technicien | Chef d'équipe | Responsable | Admin |
|--------|---------|------------|---------------|-------------|-------|
| `request` signaler | ✓ | ✓ | ✓ | ✓ | ✓ |
| `view` consulter | — | ✓ (unité) | ✓ | ✓ | ✓ |
| `manage_assets` équipements, plans, gammes | — | — | — | ✓ | ✓ |
| `triage_request` | — | — | ✓ | ✓ | ✓ |
| `plan_work` créer, planifier, annuler | — | — | ✓ | ✓ | ✓ |
| `execute_work` exécuter son OT | — | ✓ | ✓ | ✓ | ✓ |
| `validate_work` | — | — | — | ✓ | ✓ |
| `report` | — | — | ✓ | ✓ | ✓ |
| `admin` paramètres | — | — | — | — | ✓ |

Un technicien affecté peut exécuter son OT même sans `execute_work` au périmètre de l'unité.
