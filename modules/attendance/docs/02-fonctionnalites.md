# 33 Présences et congés — Étape 2 : spécification fonctionnelle détaillée

Statut : **proposé** (21/12/2026). Précédent : `01b-referentiel.md` (décisions 1–4 validées). Suivant : `03-configuration.md`.

Rappel des décisions : jours fériés gérés ici (10 Calendrier les affiche) ; aucun montant (32 Paie) ; approbation à 2 niveaux (responsable puis RH, second niveau désactivable) ; banque d'heures incluse, désactivée par défaut. Les paramètres `Pnn` cités sont détaillés à l'étape 3.

---

## 1. Arbre des fonctionnalités

| Code | Fonctionnalité | SD | MoSCoW | Cible |
|------|----------------|----|--------|-------|
| F01 | Gérer les horaires de travail (fixes, cycliques, flexibles) | SD01 | Doit | MVP |
| F01.1 | Affecter un horaire à un employé ou une unité, de date à date | SD01 | Doit | MVP |
| F02 | Gérer le calendrier des jours fériés | SD02 | Doit | MVP |
| F03 | Pointer (web, saisie manuelle, import) | SD03 | Doit | MVP |
| F04 | Calculer les journées de présence | SD04 | Doit | MVP |
| F05 | Traiter les anomalies et corriger | SD04 | Doit | MVP |
| F06 | Gérer les types d'absence | SD05 | Doit | MVP |
| F07 | Gérer les règles d'acquisition | SD05 | Doit | MVP |
| F08 | Tenir les soldes (acquisition, report, expiration, ajustement) | SD06 | Doit | MVP |
| F09 | Demander une absence | SD08 | Doit | MVP |
| F10 | Approuver ou refuser une demande (2 niveaux) | SD08 | Doit | MVP |
| F11 | Annuler ou modifier une absence | SD08 | Doit | MVP |
| F12 | Justificatifs | SD08 | Doit | MVP |
| F13 | Déléguer l'approbation | SD08 | Devrait | MVP |
| F14 | Heures supplémentaires : classement et approbation | SD07 | Doit | MVP |
| F15 | Banque d'heures (récupération) | SD07 | Devrait | MVP, désactivée (P20) |
| F16 | Feuille de temps mensuelle | SD09 | Doit | MVP |
| F17 | Clôturer, rouvrir une période ; régularisations | SD09 | Doit | MVP |
| F18 | Absences collectives (fermeture, pont) | SD10 | Devrait | MVP |
| F19 | Calendrier d'équipe | SD12 | Doit | MVP |
| F20 | Import et export (CSV, iCalendar) | SD11 | Doit | MVP |
| F21 | Rapports et tableau de bord | SD12 | Doit | MVP |
| F22 | Réactions aux événements RH (embauche, suspension, sortie) | SD04, SD06 | Doit | MVP |
| F23 | Valeurs par défaut et tâches planifiées | SD13 | Doit | MVP |
| F24 | Libre-service employé (mes pointages, mon solde, mes demandes) | SD08 | Doit | MVP |
| F25 | Badgeuses et biométrie | — | Ne fera pas | Add-on `attendance_devices` |
| F26 | Pointage géolocalisé | — | Ne fera pas | Add-on `attendance_geofence` |
| F27 | Circuits d'approbation à 3 niveaux et plus | — | Ne fera pas | Add-on `attendance_workflow` |

---

## 2. Grille des fonctionnalités standard

Objets : **Hor.** = horaire, **Fér.** = jour férié, **Pt** = pointage, **Jour** = journée de présence, **Type** = type d'absence, **Sol.** = solde, **Dem.** = demande d'absence, **HS** = heures sup., **Pér.** = période / feuille de temps.

| # | Fonction | Hor. | Fér. | Pt | Jour | Type | Sol. | Dem. | HS | Pér. |
|---|----------|------|------|----|------|------|------|------|----|------|
| S01 | Création | Oui : code, nom, nature, jours et plages | Oui : date, nom, chômé | Oui : employé, heure, sens, source | Calculée | Oui : code, nom, unité, comportement | Calculée ; ouverture par import | Oui : type, dates, demi-journées, motif | Calculées ; saisie manuelle par le responsable | Créée par la tâche mensuelle |
| S02 | Modification | Libre si non affecté ; sinon nouvelle version datée | Oui jusqu'à la clôture de la période | Non : correction (F05) | Non : correction | Oui ; comportement verrouillé si utilisé (RG06) | Ajustement motivé seulement | En brouillon ; ensuite F11 | Avant approbation | Non après clôture |
| S03 | Duplication | Oui | Oui : copier une année | Non | Non | Oui | Non | Oui (« redemander ») | Non | Non |
| S04 | Archivage | Oui | — | — | — | Oui | — | — | — | — |
| S05 | Suppression | Si jamais affecté | Si période non clôturée | Non (annulation tracée) | Non | Si inutilisé | Non | Brouillon seulement | Brouillon seulement | Non |
| S06 | Numérotation | Non | Non | Non | Non | Non | Non | Oui : `CG-{YYYY}-{SEQ:5}` (P01) | Non | Non |
| S07 | Vues de liste | Liste | Liste par année | Par jour, par employé | Grille employé × jour | Liste | Par employé, par type | À approuver, mes demandes, toutes | À approuver | Par période |
| S08 | Vues enregistrées | Non | Non | Non | Oui | Non | Non | Oui | Non | Non |
| S09 | Recherche | Code, nom | — | Employé | Employé, unité, statut | — | Employé | Employé, type, statut | Employé | — |
| S10 | Actions groupées | — | Générer l'année | Saisie collective | Recalculer | — | Ajustement collectif | Approuver / refuser en lot | Approuver en lot | Clôturer |
| S11 | Import | Non | Oui (CSV, ICS) | Oui (CSV, simulation) | Non | Non | Oui (soldes initiaux) | Oui (historique) | Non | Non |
| S12 | Export | Non | ICS | CSV | CSV, Excel | Non | CSV | CSV, ICS | CSV | CSV (pour la paie) |
| S13 | Pièces jointes | — | — | — | — | — | — | Justificatif (T12) | — | Feuille signée (facultatif) |
| S14 | Discussion | — | — | — | — | — | — | Commentaires | Commentaire | — |
| S15 | Historique | Oui | Oui | Oui (corrections) | Oui | Oui | Mouvements (T4) | Oui | Oui | Oui |
| S16 | Activités | — | — | — | Tâche « régulariser » | — | — | Tâche « justificatif » (12) | — | Tâche « valider la feuille » |
| S17 | Notifications | — | N10 | N05 | N05 | — | N09 | N01–N04, N06, N07 | N08 | N11, N12 |
| S18 | Impression | — | — | — | — | — | Relevé de solde | Bon d'absence | — | Feuille de temps PDF |
| S19 | Étiquettes | — | — | — | — | Couleur | — | — | — | — |
| S20 | Champs personnalisés | Non | Non | Non | Non | Non | Non | Non (types suffisent) | Non | Non |
| S21 | Validation | — | — | — | — | — | Ajustement > P13 jours : 2e personne | 2 niveaux (F10) | Oui | Feuille : employé puis responsable |
| S22 | Multi-entité | Par entité | Par entité | Entité du contrat | — | Par entité | Par entité | — | — | Par entité |
| S23 | Multi-devise / langue | Libellés traduisibles | Idem | — | — | Idem | — | — | — | — |
| S24 | Portail externe | Non | Non | Non | Non | Non | Non | Non | Non | Non |
| S25 | Rapports | — | — | — | R01–R03 | — | R04, R05 | R06 | R07 | R08 |
| S26 | Tâches planifiées | — | Génération annuelle | — | Calcul nocturne | — | Acquisition mensuelle, expiration | Relance justificatif, rappel approbateur | — | Ouverture, rappel de clôture |
| S27 | API et événements | Oui | Oui | Oui | Oui | Oui | Oui | Oui | Oui | `attendance.period_closed` |
| S28 | Outils MCP | — | — | — | Lecture | — | Lecture (mon solde) | Créer une demande | — | — |
| S29 | Données personnelles | — | — | Conservation P17 | Conservation P17 | — | — | Motif médical confidentiel (RG21) | — | — |
| S30 | Hors-ligne | Non | Non | Non (add-on bornes) | Non | Non | Non | Non | Non | Non |
| S31 | Accessibilité | Grille au clavier | — | Bouton « Pointer » accessible | Grille lisible (texte, pas seulement couleur) | — | — | — | — | — |
| S32 | Type configurable | Nature (fixe, cyclique, flexible) | — | — | — | **T1** | — | — | Règle par tranche | — |
| S33 | Métadonnées | Non | Non | Non | Non | Non | Non | Non | Non | Non |
| S34 | Emplacement | — | — | Lieu (add-on) | — | — | — | — | — | — |
| S35 | Mouvements tracés | — | — | — | — | — | **T4** | — | Vers la banque d'heures | — |
| S36 | Panier | Non | Non | Non | Non | Non | Non | Non | Non | Non |
| S37 | Garde-fou | **T6** | Période clôturée | Jamais supprimé | — | **T6** | — | — | — | Clôture irréversible sauf réouverture |
| S38 | Versions | Version datée | — | — | — | — | — | — | — | — |
| S39 | Signature | — | — | — | — | — | — | — | — | Validation horodatée |
| S40 | Interopérabilité | — | ICS | CSV | — | — | CSV | ICS | — | CSV |
| S41 | Indexation | — | — | — | — | — | — | — | — | — |
| S42 | Quotas | — | — | Volume (stockage) | — | — | — | — | — | — |

---

## 3. Fiches détaillées

### F01 — Gérer les horaires de travail
**Objectif** : décrire le temps prévu de chaque employé. **Acteurs** : administrateur du module, gestionnaire RH. **Priorité** : Doit — MVP.
**Déroulement** : 1) code, nom, nature : *fixe* (une semaine type), *cyclique* (n semaines qui se répètent à partir d'une date de référence), *flexible* (plages fixes obligatoires + volume hebdomadaire) ; 2) pour chaque jour : travaillé ou repos, plages (début, fin, pause) ; 3) tolérance de retard et de départ anticipé (défaut P05) ; 4) enregistrement : durée hebdomadaire calculée.
**Variantes** : horaire de nuit (plage qui passe minuit, rattachée au jour de début) ; horaire à temps partiel.
**Exceptions** : durée hebdomadaire > durée légale du pack (P03) → avertissement ; aucun jour de repos → refus (RG02).
**Règles** : RG01, RG02, RG03. **Données** : `WorkSchedule`, `ScheduleDay`, `ScheduleSlot`. **Écrans** : Configuration → Horaires. **Paramètres** : P03, P05. **Droits** : `attendance.manage_reference`.
**Critères**
- Étant donné un horaire 8 h–12 h / 13 h–17 h du lundi au vendredi, quand il est enregistré, alors sa durée hebdomadaire est 40 h.
- Étant donné un horaire sans jour de repos, quand on l'enregistre, alors il est refusé (RG02).

### F01.1 — Affecter un horaire
**Déroulement** : choisir l'employé (ou une unité : tous ses employés actifs), l'horaire, la date de début, la date de fin facultative. **Règle** : sans affectation, l'horaire par défaut de l'entité (P04) s'applique, ajusté au `weekly_hours` du contrat `hr` (RG04). Si 78 Planning est installé, un quart publié remplace l'horaire ce jour-là (RG05). Deux affectations ne se chevauchent pas (RG03).
**Critères** : Étant donné une affectation du 1er au 31 mars, quand on en crée une seconde à partir du 15 mars, alors la première est close au 14 mars.

### F02 — Calendrier des jours fériés
**Objectif** : connaître les jours non travaillés. **Acteurs** : administrateur. **Déroulement** : 1) chaque année (tâche planifiée ou bouton), les fériés fixes du pack sont générés ; 2) les fériés mobiles (Pâques, Ascension, Aïd…) sont saisis ou importés (CSV, ICS) ; 3) chaque férié : date, nom, chômé et payé ; demi-journée possible.
**Règles** : RG07 (férié = jour non dû ; travaillé → heures classées « férié »), RG08 (férié tombant un dimanche : règle du pack ⚠). **Événement** : `attendance.holiday_changed` (10 Calendrier). **Notifications** : N10 (fériés mobiles de l'année non saisis au 1er décembre).
**Critères** : Étant donné le 20 mai férié, quand un employé pose un congé du 18 au 22 mai, alors 4 jours sont décomptés.

### F03 — Pointer
**Objectif** : enregistrer les entrées et sorties. **Acteurs** : employé (web), responsable (saisie manuelle), RH (import). **Priorité** : Doit — MVP.
**Déroulement** : 1) l'employé clique « Entrée » ou « Sortie » ; l'heure du serveur est retenue ; 2) source enregistrée (web, manuel, import, borne) ; 3) le calcul du jour (F04) est relancé.
**Variantes** : saisie manuelle par le responsable avec motif obligatoire (RG10) ; import CSV (matricule, date-heure, sens) avec simulation et rapport d'erreurs ; sens absent → déduit de l'alternance.
**Exceptions** : deux pointages identiques à moins de P06 minutes → le second est ignoré (RG09) ; période clôturée → refus ; employé sans contrat en vigueur → refus ; pointage non requis pour son type d'employé (P07) → bouton masqué.
**Règles** : RG09, RG10, RG11. **Événement** : `attendance.punched`. **Droits** : `attendance.punch` (soi-même), `attendance.manage_punches` (autres).
**Critères**
- Étant donné un employé actif, quand il pointe deux fois en 1 minute, alors un seul pointage est conservé.
- Étant donné un pointage manuel sans motif, quand le responsable l'enregistre, alors il est refusé.

### F04 — Calculer les journées
**Objectif** : obtenir pour chaque employé et chaque jour le temps prévu, réalisé et les écarts. **Acteur** : système (calcul nocturne et à chaque pointage, absence ou correction).
**Déroulement** : 1) temps prévu = horaire du jour (F01.1) sauf férié, repos, absence approuvée ou suspension `hr` ; 2) réalisé = somme des paires entrée/sortie, arrondi selon P08 ; 3) écarts : retard au-delà de la tolérance, départ anticipé, absence injustifiée (prévu > 0, aucun pointage, aucune absence), pointage manquant (nombre impair), heures sup. (réalisé > prévu au-delà de P09) ; heures de nuit (plage P10) ; 4) statut du jour : présent, absent justifié, absent injustifié, repos, férié, incomplet.
**Variantes** : pointage non requis (P07) → réalisé = prévu sauf absence. **Règles** : RG12–RG16. **Données** : `AttendanceDay`. **Événement** : `attendance.day_computed` (interne).
**Critères**
- Étant donné un horaire à 8 h avec tolérance 10 min, quand l'employé pointe à 8 h 15, alors un retard de 15 min est relevé.
- Étant donné un jour prévu sans pointage ni absence, quand le calcul nocturne passe, alors le jour est « absent injustifié » et une anomalie est créée.

### F05 — Anomalies et corrections
**Objectif** : traiter chaque écart avant la clôture. **Acteurs** : responsable, gestionnaire RH.
**Déroulement** : la liste des anomalies ouvertes (par unité) propose : ajouter un pointage manquant, justifier par une absence (ouvre F09 pré-rempli), accepter le retard, convertir en absence non payée, classer sans suite (motif). Chaque correction enregistre ancienne valeur, nouvelle valeur, motif, auteur, date (RG17).
**Exceptions** : période clôturée → régularisation (F17). Un employé ne corrige jamais ses propres pointages (SoD1).
**Notifications** : N05 (récapitulatif quotidien des anomalies au responsable). **Droits** : `attendance.correct`.
**Critères** : Étant donné une anomalie « pointage manquant », quand le responsable ajoute la sortie à 17 h avec un motif, alors l'anomalie est close et la correction apparaît dans l'historique.

### F06 — Types d'absence
**Champs** : code, nom, couleur, unité (jour, demi-jour, heure), payé, déduit d'un solde (oui → le type porte son compteur), justificatif exigé (et délai en jours), délai de prévenance, durée max par demande, plafond annuel, réservé à un sexe, confidentiel (motif masqué hors RH), compte comme service effectif (pour l'acquisition), décompte en jours ouvrables ou calendaires, approbation RH requise, protégé (lié à une suspension `hr`).
**Livrés par le pack** : congé annuel, maladie, maternité, paternité ⚠, mariage, naissance, décès, permission exceptionnelle, absence non payée, récupération, formation (lien 129), accident du travail.
**Règles** : RG06 (comportement verrouillé une fois utilisé). **Droits** : `attendance.manage_reference`.

### F07 — Règles d'acquisition
**Déroulement** : pour un type déduit d'un solde : jours acquis par mois de service (ex. 1,5 ⚠), arrondi, conditions facultatives (type de contrat, convention, ancienneté minimale, sexe, nombre d'enfants à charge, âge), bonus (ex. +2 jours par tranche de 5 ans d'ancienneté ⚠), plafond annuel. Les mois comptent si le salarié a travaillé au moins P11 jours ou si l'absence « compte comme service ».
**Règles** : RG18, RG19. **Critères** : Étant donné une règle 1,5 j/mois et un employé embauché le 1er janvier, quand l'acquisition de février passe, alors son solde vaut 3 jours.

### F08 — Soldes
**Déroulement** : solde par employé × type × période de référence (P12). Mouvements tracés : acquisition (mensuelle, tâche planifiée), prise (absence approuvée), report (à la fin de période, plafonné P14), expiration (P15), ajustement manuel motivé (au-delà de P13 jours : seconde personne), solde initial (import).
**Calcul** : disponible = acquis + reports + ajustements − pris − en attente (demandes soumises). Solde négatif autorisé jusqu'à P16 (0 par défaut).
**Événements** : `attendance.balance_changed`. **Notifications** : N09 (jours qui vont expirer dans 30 jours). **Droits** : `attendance.adjust_balance`.
**Critères** : Étant donné un solde de 10 jours et une demande soumise de 4 jours, quand l'employé consulte son solde, alors il voit 6 jours disponibles et 4 en attente.

### F09 — Demander une absence
**Acteurs** : employé (pour lui), responsable ou RH (pour un employé). **Déroulement** : 1) type ; 2) dates de début et de fin avec demi-journées (ou heures) ; 3) la durée est calculée en jours dus (horaire, fériés, repos) et affichée avec le solde après ; 4) motif (obligatoire si le type l'exige), justificatif ; 5) soumission → numéro P01, statut « soumise », N01 à l'approbateur.
**Exceptions** : chevauchement avec une autre absence → refus (RG20) ; solde insuffisant au-delà de P16 → refus ; délai de prévenance non respecté → avertissement, ou refus si P18 = bloquant ; durée max ou plafond annuel dépassé → refus ; type réservé à l'autre sexe → refus ; période clôturée → refus.
**Règles** : RG20–RG24. **Événement** : `attendance.leave_requested`.
**Critères**
- Étant donné un employé avec 2 jours de solde et P16 = 0, quand il demande 3 jours de congé annuel, alors la demande est refusée avec « Solde insuffisant ».
- Étant donné une absence approuvée du 3 au 5, quand il demande le 5 au 7, alors la demande est refusée (chevauchement).

### F10 — Approuver ou refuser
**Déroulement** : niveau 1 = responsable hiérarchique (unité de l'employé dans `hr`, ou délégué F13) ; niveau 2 = RH si le type l'exige ou si P19 = oui. Approuver, refuser (motif obligatoire), demander une modification. Approbation définitive → jours décomptés, journées recalculées, `attendance.leave_approved` (10 Calendrier affiche l'absence).
**Variantes** : approbation groupée depuis la liste. **Exceptions** : l'approbateur ne peut pas approuver sa propre demande (SoD2) ; sans responsable identifié → la demande va directement aux RH.
**Notifications** : N02 (décision à l'employé), N03 (rappel à l'approbateur après P21 jours), N04 (absence approuvée à l'équipe si P22). **Droits** : `attendance.approve`, `attendance.approve_hr`.
**Critères** : Étant donné une demande soumise par un responsable pour lui-même, quand il tente de l'approuver, alors c'est refusé et la demande va à son propre responsable.

### F11 — Annuler ou modifier
Brouillon ou soumise : l'employé annule librement. Approuvée et non commencée : demande d'annulation approuvée par le même circuit ; les jours reviennent au solde. Commencée : retour anticipé (date de fin raccourcie, approuvé par le responsable). Période clôturée : régularisation. **Événement** : `attendance.leave_cancelled`.

### F12 — Justificatifs
Fichier (types et taille comme `hr` P14/P29) joint à la demande ; si exigé et absent après P23 jours → N06 à l'employé, tâche (12) au gestionnaire RH, puis conversion possible en absence non payée (décision humaine). Justificatif d'un type confidentiel : visible des RH seulement (RG21).

### F13 — Déléguer l'approbation
Un responsable désigne un délégué pour une période ; les demandes de son périmètre vont au délégué pendant cette période ; les deux sont tracés. Délégation automatique proposée quand le responsable pose une absence.

### F14 — Heures supplémentaires
**Déroulement** : écarts positifs de F04 au-delà de P09 → `OvertimeEntry` proposée, classée par tranche (`OvertimeRule` du pack : jour, nuit, dimanche, férié, et tranches hebdomadaires ⚠) ; approbation par le responsable (ou pré-autorisation datée) ; non approuvée → non transmise à la paie. **Plafonds** : hebdomadaire et annuel (P24) → avertissement ou refus. **Événement** : inclus dans `attendance.period_closed`. **Notifications** : N08. **Critères** : Étant donné 2 h au-delà de l'horaire un dimanche, quand le calcul passe, alors une entrée de 2 h « dimanche » est proposée au responsable.

### F15 — Banque d'heures (si P20)
Les heures sup. approuvées peuvent être versées dans un compteur « récupération » (choix de l'employé ou règle P20) au lieu d'être payées ; la récupération se pose comme une absence (F09) de type « Récupération » ; plafond du compteur P25.

### F16 — Feuille de temps
À la fin du mois : récapitulatif par employé (jours prévus, travaillés, absences par type, retards, heures sup. approuvées) ; validation par l'employé (facultative, P26) puis par le responsable ; PDF. Anomalie ouverte → validation impossible (RG25).

### F17 — Périodes et régularisations
**Déroulement** : période ouverte automatiquement ; rappel N11 avant échéance ; clôture par le gestionnaire RH : contrôle (aucune anomalie ouverte, feuilles validées ou forcées avec motif), verrouillage, événement `attendance.period_closed` (charge utile : par employé, jours et heures par catégorie). Réouverture : droit `attendance.reopen`, motif, seulement si la paie de la période n'est pas validée (consulté via l'interface de 32 si installé). Correction après clôture → `Regularization` portée sur la période ouverte suivante (RG26).
**Critères** : Étant donné une période avec une anomalie ouverte, quand on tente de la clôturer, alors la clôture est refusée avec la liste des anomalies.

### F18 — Absences collectives
Le gestionnaire RH pose une absence (type, dates) pour une sélection (entité, unités, employés) ; une demande approuvée est créée par employé ; les erreurs (solde, chevauchement) sont listées sans bloquer les autres ; annulation collective possible.

### F19 — Calendrier d'équipe
Vue mois ou semaine : employés d'une unité × jours, absences approuvées et en attente, fériés ; conflit signalé quand plus de P27 % de l'unité est absente. Motif confidentiel affiché « Absent ».

### F20 — Import et export
Import pointages (CSV), soldes initiaux, historique des absences, fériés (CSV, ICS), toujours avec simulation. Export CSV (journées, absences, soldes, période clôturée pour la paie), flux iCalendar par employé et par unité (lien signé).

### F21 — Rapports et tableau de bord
Voir §6. Tableau de bord : présents aujourd'hui, absents, en retard, demandes à approuver, anomalies ouvertes, prochaine clôture.

### F22 — Réactions aux événements RH
`hr.employee_hired` → affectation de l'horaire par défaut, solde ouvert ; `hr.contract_suspended` / `hr.contract_resumed` → jours non dus pendant la suspension, acquisition selon « compte comme service » ; `hr.employee_left` → acquisitions arrêtées, demandes futures annulées, solde de fin transmis (`attendance.final_balance`) ; `hr.amendment_applied` (horaire) → durée prévue recalculée.

### F23 — Valeurs par défaut et tâches planifiées
`defaults.install` (types, règles, horaire 40 h, fériés de l'année, règles d'heures sup.) idempotent ; tâches : calcul nocturne, acquisition mensuelle, reports et expirations, relances, ouverture des périodes, génération des fériés.

### F24 — Libre-service employé
« Mon temps » : bouton Pointer, mes journées du mois, mes soldes, mes demandes (créer, annuler), ma feuille de temps à valider, mon flux agenda.

---

## 4. Règles de gestion

| Code | Règle | Paramètre | F |
|------|-------|-----------|---|
| RG01 | Durée hebdomadaire = somme des plages moins les pauses | — | F01 |
| RG02 | Un horaire a au moins un jour de repos par semaine (cycle) | — | F01 |
| RG03 | Les affectations d'horaire d'un employé ne se chevauchent pas ; une nouvelle clôt la précédente | — | F01.1 |
| RG04 | Sans affectation : horaire par défaut, ajusté au temps de travail du contrat | P04 | F01.1 |
| RG05 | Quart publié de 78 prioritaire sur l'horaire | — | F04 |
| RG06 | Comportement d'un type d'absence ou d'un horaire utilisé non modifiable (nouvelle version) | — | F01, F06 |
| RG07 | Férié chômé = 0 h prévue ; travaillé → heures « férié » | — | F02, F04 |
| RG08 | Férié un dimanche : règle du pack | pack | F02 |
| RG09 | Pointages en double à moins de P06 min ignorés | P06 | F03 |
| RG10 | Pointage manuel ou correction : motif obligatoire | — | F03, F05 |
| RG11 | Aucun pointage sur période clôturée ou sans contrat en vigueur | — | F03 |
| RG12 | Retard = arrivée − début − tolérance, si > 0 | P05 | F04 |
| RG13 | Réalisé arrondi selon P08 | P08 | F04 |
| RG14 | Absence injustifiée = prévu > 0 sans pointage ni absence | — | F04 |
| RG15 | Heures sup. = réalisé − prévu au-delà de P09 | P09 | F04, F14 |
| RG16 | Heures de nuit = intersection avec la plage P10 | P10 | F04 |
| RG17 | Toute correction conserve l'ancienne et la nouvelle valeur | — | F05 |
| RG18 | Acquisition = taux × mois de service validés + bonus, plafonnée | P11 | F07 |
| RG19 | Mois validé si ≥ P11 jours travaillés ou assimilés | P11 | F07 |
| RG20 | Deux absences d'un employé ne se chevauchent pas | — | F09 |
| RG21 | Motif et justificatif d'un type confidentiel visibles des RH seulement | — | F09, F12 |
| RG22 | Disponible = acquis + reports + ajustements − pris − en attente ; ≥ −P16 | P16 | F08, F09 |
| RG23 | Durée d'une demande en jours dus (horaire, fériés, repos) | — | F09 |
| RG24 | Délai de prévenance : avertissement ou blocage | P17, P18 | F09 |
| RG25 | Feuille non validable avec une anomalie ouverte | — | F16 |
| RG26 | Après clôture : régularisation sur la période suivante, jamais de modification | — | F17 |
| RG27 | Report en fin de période plafonné à P14 ; excédent expiré | P14, P15 | F08 |
| RG28 | Ajustement > P13 jours : approuvé par une seconde personne | P13 | F08 |
| RG29 | Heures sup. non approuvées non transmises à la paie | — | F14 |
| RG30 | Pas d'acquisition après la sortie ni pendant une suspension non assimilée | — | F22 |
| RG31 | Pause prévue déduite du réalisé quand elle n'est pas pointée (une arrivée, un départ), sans descendre sous le prévu | — | F04 |

**Séparation des tâches** : SoD1 — un employé ne corrige pas ses propres pointages ; SoD2 — nul n'approuve sa propre demande ; SoD3 — l'auteur d'un ajustement > P13 ne l'approuve pas.

---

## 5. Notifications

| Code | Événement | Destinataires | Canaux | Répétition |
|------|-----------|---------------|--------|------------|
| N01 | Demande soumise | Approbateur du niveau | In-app, email | Immédiat |
| N02 | Demande approuvée / refusée | Employé | In-app, email | Immédiat |
| N03 | Demande en attente depuis P21 jours | Approbateur, puis RH | In-app, email | Quotidien |
| N04 | Absence approuvée | Équipe (si P22) | In-app | Immédiat |
| N05 | Anomalies du jour | Responsable | In-app, email | Quotidien 8 h |
| N06 | Justificatif manquant | Employé, puis RH | In-app, email | J+P23 |
| N07 | Demande d'annulation | Approbateur | In-app | Immédiat |
| N08 | Heures sup. à approuver | Responsable | In-app | Quotidien |
| N09 | Jours qui expirent dans 30 jours | Employé | In-app, email | Mensuel |
| N10 | Fériés mobiles non saisis | Administrateur | In-app | 1er décembre |
| N11 | Clôture dans P28 jours, anomalies restantes | Gestionnaire RH | In-app, email | Quotidien |
| N12 | Période clôturée | Gestionnaire paie (32) | In-app | Immédiat |

Envoyées par l'événement `attendance.alert` (règle du module 5), comme `hr.alert`.

## 6. Rapports et indicateurs

| Code | Rapport | Mesure | Filtres |
|------|---------|--------|---------|
| R01 | Présences du jour | Présents, absents, retards, non pointés | Entité, unité, date |
| R02 | Absentéisme (ISO 30414) | Heures d'absence (hors congés annuels, fériés, formation) / heures prévues | Période, unité, type, sexe |
| R03 | Retards | Nombre, minutes cumulées, par employé | Période, unité |
| R04 | Soldes | Acquis, pris, en attente, disponible, à expirer, par type | Date, unité |
| R05 | Passif de congés | Jours dus × salaire journalier (fourni par 32 si installé, sinon jours seulement) | Date |
| R06 | Absences par type | Jours, nombre, durée moyenne | Période, unité |
| R07 | Heures supplémentaires | Heures par tranche, approuvées / en attente, plafonds atteints | Période, unité |
| R08 | Clôture | État des feuilles et anomalies par unité | Période |
| R09 | Délai d'approbation | Moyenne et médiane, par approbateur (objectif < 48 h) | Période |
| R10 | Calendrier d'équipe | Absences et taux d'absence par jour | Unité, mois |

## 7. Matrice des droits par défaut

| Action | Employé | Responsable | Gestionnaire RH | Responsable RH | Administrateur |
|--------|---------|-------------|-----------------|----------------|----------------|
| Pointer pour soi, voir son temps et ses soldes | ✓ | ✓ | ✓ | ✓ | ✓ |
| Demander une absence pour soi | ✓ | ✓ | ✓ | ✓ | ✓ |
| Voir l'équipe, approuver (niveau 1) | — | ✓ (son unité) | ✓ (périmètre) | ✓ | — |
| Approuver niveau RH | — | — | ✓ | ✓ | — |
| Saisir / corriger les pointages des autres | — | ✓ (son unité) | ✓ | ✓ | — |
| Ajuster un solde | — | — | ✓ | ✓ | — |
| Clôturer une période | — | — | ✓ | ✓ | — |
| Rouvrir une période | — | — | — | ✓ | — |
| Motifs et justificatifs confidentiels | — | — | ✓ | ✓ | — |
| Rapports | — | Son unité | ✓ | ✓ | — |
| Configuration (horaires, types, règles, fériés) | — | — | — | — | ✓ |

Périmètre : le responsable est déterminé par l'unité de l'employé dans `hr` (et ses sous-unités) ; le gestionnaire RH suit les périmètres délégués `hr.HrScope`.

## 8. Décision demandée

Valider cet arbre (F01–F24, 3 hors périmètre vers add-ons), les 30 règles et la matrice des droits ; puis lancer l'étape 3 (configuration).
