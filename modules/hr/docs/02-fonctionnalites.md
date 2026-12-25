# 31 Dossiers RH — Étape 2 : spécification fonctionnelle détaillée

Statut : **proposé** (21/12/2026). Entrées validées : `01-cadrage.md`, `01b-referentiel.md` (intérim dans `hr` ; listes de contrôle internes, liées à 12 Tâches si installé).

Les codes de paramètres `P..` sont définis à l'étape 3 ; ceux cités ici sont réservés.

---

## 1. Arbre des fonctionnalités

| Code | Fonctionnalité | SD | MoSCoW | Cible |
|------|----------------|----|--------|-------|
| F01 | Gérer le catalogue des emplois (familles, CITP-08, catégorie par défaut) | SD01 | Doit | MVP |
| F02 | Gérer les conventions collectives et grilles (catégorie × échelon, minima datés), règles d'essai et de préavis | SD02 | Doit | MVP |
| F03 | Créer et tenir le dossier employé | SD03 | Doit | MVP |
| F03.1 | Attribuer le matricule | SD03 | Doit | MVP |
| F03.2 | Détecter les doublons | SD03 | Doit | MVP |
| F03.3 | Coordonnées bancaires et pièce d'identité principale | SD03 | Doit | MVP |
| F04 | Gérer ayants droit et personnes à prévenir | SD04 | Doit | MVP |
| F05 | Établir un contrat (brouillon, génération du PDF) | SD05 | Doit | MVP |
| F06 | Signer et mettre en vigueur un contrat | SD05 | Doit | MVP |
| F07 | Établir un avenant (salaire, poste, durée, temps de travail, échelon) | SD05 | Doit | MVP |
| F08 | Suspendre et reprendre un contrat | SD05 | Doit | MVP |
| F09 | Confirmer, renouveler ou rompre la période d'essai | SD05 | Doit | MVP |
| F10 | Embaucher (entrée, depuis 34 ou directe, liste de contrôle d'entrée) | SD06 | Doit | MVP |
| F11 | Enregistrer un mouvement de carrière (mutation, promotion, reclassement, détachement, inter-entités) | SD07 | Doit | MVP |
| F12 | Désigner un intérim sur un poste | SD07 | Devrait | MVP |
| F13 | Gérer la sortie (notification, préavis, liste de sortie, certificat, solde) | SD08 | Doit | MVP |
| F14 | Gérer les pièces du dossier et leur complétude | SD09 | Doit | MVP |
| F15 | Alerter sur les échéances (fin de CDD, d'essai, de suspension, pièces expirées, anniversaires d'ancienneté) | SD05, SD09 | Doit | MVP |
| F16 | Proposer les avancements d'échelon à l'ancienneté | SD02 | Devrait | MVP |
| F17 | Produire le registre du personnel et la DSMO | SD11 | Doit | MVP |
| F18 | Importer et exporter (Excel/CSV, HR Open Standards JSON) | SD14 | Doit | MVP |
| F19 | Protéger les données personnelles (journal d'accès sensible, export du dossier, anonymisation) | SD13 | Doit | MVP |
| F20 | Déléguer la gestion RH par périmètre | SD12 | Devrait | MVP |
| F21 | Profils de métadonnées par type d'employé | SD10 | Devrait | MVP |
| F22 | Tableau de bord et indicateurs RH | SD15 | Doit | MVP |
| F23 | Annuaire interne | SD03 | Pourrait | MVP |
| F24 | Libre-service employé | — | Pourrait | Add-on `hr_portal` |
| F25 | Organigramme graphique | — | Pourrait | Add-on `hr_org_chart` |
| F26 | Procédures disciplinaires | — | Pourrait | Add-on `hr_disciplinary` |
| F27 | Gestion de la paie, des présences, du recrutement | — | Ne fera pas | Modules 32, 33, 34 |

---

## 2. Grille des fonctionnalités standard

Objets : **Emp** Employee · **Ctr** Contract · **Amd** ContractAmendment · **Mvt** CareerMovement · **Ext** Exit · **Doc** EmployeeDocument · **Ref** référentiels (Job, PayGrade, types, motifs, listes).

| # | Standard | Emp | Ctr | Amd | Mvt | Ext | Doc | Ref |
|---|----------|-----|-----|-----|-----|-----|-----|-----|
| S01 | Création | Oui : nom, prénoms, sexe, date de naissance, type, entité ; création rapide depuis 34 | Oui : type, employé, début, emploi, poste, échelon, salaire, temps de travail | Oui, sur contrat en vigueur | Oui | Oui, depuis la fiche | Oui | Oui |
| S02 | Modification | Oui ; identité modifiable avec motif tracé ; matricule jamais | Brouillon seulement ; ensuite par avenant | Brouillon seulement | Brouillon seulement | Avant confirmation | Métadonnées oui ; fichier : nouvelle version | Oui ; code figé après usage |
| S03 | Duplication | Non (personne unique) | Oui : « renouveler » copie les conditions sur un nouveau contrat | Non | Non | Non | Non | Oui |
| S04 | Archivage | Oui, automatique à la sortie + délai P | Non (historique) | Non | Non | Non | Oui (remplacée) | Oui |
| S05 | Suppression | Brouillon sans contrat seulement ; sinon interdite (T6) | Brouillon seulement | Brouillon seulement | Brouillon seulement | Annulation avant effet | Corbeille, purge P | Si non utilisé, sinon archivage |
| S06 | Numérotation | Matricule P01 (gapless non requis) | Numéro P02 | Numéro `{CONTRACT}-A{SEQ:2}` | Non | Non | Non | Code saisi |
| S07 | Vues de liste | Liste, cartes (trombinoscope), regroupement par unité / type / statut | Liste, filtre échéance | Dans le contrat | Chronologie | Liste | Liste + matrice de complétude | Liste |
| S08 | Vues enregistrées | Oui | Oui | — | — | — | Oui | — |
| S09 | Recherche | Nom, prénom, matricule, téléphone, email pro, poste ; recherche globale (122) sans champs sensibles | Numéro, employé | — | — | — | Type, employé | Code, libellé |
| S10 | Actions groupées | Changer d'unité (mouvement), imprimer un document, exporter, ajouter à une liste de contrôle | Générer les PDF, avenant de revalorisation par grille | — | Valider en masse | — | Relancer les pièces manquantes | Activer / archiver |
| S11 | Import | Oui (F18) avec simulation | Oui | Non | Non (historique initial : oui, mode reprise) | Non (reprise : oui) | Non | Oui (CITP, grilles) |
| S12 | Export | Excel, CSV, PDF, JSON HR Open Standards ; champs sensibles selon droits | Oui | Oui | Oui | Oui | Liste | Oui |
| S13 | Pièces jointes | Via Doc | Contrat signé scanné | Avenant signé | Décision | Lettre de démission / licenciement | Fichier protégé (T12), 14 si `hr_documents` | — |
| S14 | Discussion | Commentaires internes RH (non visibles de l'employé) | Oui | — | Oui | Oui | — | — |
| S15 | Historique | Champ par champ (6 Audit) | Oui | Oui | Oui | Oui | Oui | Oui |
| S16 | Activités | Listes de contrôle ; tâches (12) si installé | Rappels d'échéance | — | — | Liste de sortie | Rappel d'expiration | — |
| S17 | Notifications | Voir § 5 | Oui | Oui | Oui | Oui | Oui | — |
| S18 | Impression | Fiche employé, attestation de travail | Contrat (121) | Avenant | Décision de mouvement | Certificat de travail, accusé de démission | — | — |
| S19 | Étiquettes | Oui (libres) | — | — | — | — | — | — |
| S20 | Champs personnalisés | Oui (Studio 81) + T2 | Oui (Studio) | — | — | — | — | — |
| S21 | Validation | — | Signature | Validation si P10 | Validation par type (P11) ; 16 Workflows si installé | Validation si licenciement | — | — |
| S22 | Multi-entité | Employé d'une entité ; mutation inter-entités par mouvement | Contrat par entité | — | Oui | — | — | Référentiels par organisation, surchargés par entité |
| S23 | Multi-devise / langue | Salaire en devise de l'entité | Devise de l'entité | Idem | — | — | — | Libellés traduisibles |
| S24 | Portail | Add-on `hr_portal` | Lecture de ses contrats | Idem | Lecture | Démission en ligne (add-on) | Dépôt de pièces (add-on) | — |
| S25 | Rapports | § 6 | § 6 | — | § 6 | § 6 | § 6 | — |
| S26 | Tâches planifiées | Statuts quotidiens, anonymisation | Échéances, activation des contrats datés | Activation à la date d'effet | Application à la date d'effet | Sortie effective à la date | Expirations | — |
| S27 | API / webhooks | Oui | Oui | Oui | Oui | Oui | Oui | Lecture |
| S28 | MCP | Lecture (sans champs sensibles) | Lecture | — | — | — | — | Lecture |
| S29 | Données personnelles | F19 | Conservation légale | Idem | Idem | Idem | Durée par type | — |
| S30 | Hors-ligne | Non | Non | Non | Non | Non | Non | Non |
| S31 | Accessibilité | WCAG AA | Idem | Idem | Idem | Idem | Idem | Idem |
| S32 | Type configurable | `EmployeeType` | `ContractType` | type d'avenant (liste) | `MovementType` | `ExitReason` | `DocumentType` | — |
| S33 | Profil de métadonnées | Oui (F21) | Non (Studio suffit) | Non | Non | Non | Non | — |
| S34 | Emplacement physique | Non (D06 exclue) | Non | Non | Non | Non | Non (14) | — |
| S35 | Mouvements tracés | Via Mvt | — | — | Oui (T4) | Oui | — | — |
| S36 | Panier | Non (actions groupées) | Non | — | — | — | — | — |
| S37 | Garde-fou | Oui (T6) | Oui | Oui | Oui | Oui | Corbeille | Oui |
| S38 | Versions | — | Avenants = versions des conditions | — | — | — | Versions de fichier | Grilles datées |
| S39 | Signature | — | Date et signataires ; électronique par add-on Signature | Idem | — | — | — | — |
| S40 | Interopérabilité | HR Open Standards, DSMO | HR Open Standards | — | — | DSMO | — | CITP-08 |
| S41 | Indexation | Étiquettes | — | — | — | — | Type | — |
| S42 | Quotas | Nombre d'employés actifs du forfait Omni Cloud : création refusée au-delà, message clair | — | — | — | — | Stockage | — |

---

## 3. Fiches détaillées

### F01 — Gérer le catalogue des emplois
**Objectif** : disposer d'emplois normalisés pour les postes, les statistiques et les compétences. **Acteurs** : responsable RH. **Priorité** : Doit — MVP.
**Déroulement** : 1) créer un emploi : code, intitulé (traduisible), famille, code CITP-08 (liste à 4 chiffres), catégorie conventionnelle par défaut, description ; 2) rattacher des postes du noyau (`org.Position.job`) ; 3) archiver un emploi inutilisé.
**Exceptions** : code CITP inconnu → refus ; emploi utilisé par un poste ou un contrat actif → archivage refusé (RG31).
**Règles** : RG01, RG31. **Écrans** : Configuration › Emplois. **Paramètres** : P20 (CITP obligatoire). **Droits** : `hr.manage_reference`.
**Critères d'acceptation**
- Étant donné un responsable RH, quand il crée l'emploi « Comptable » avec le code CITP 2411, alors l'emploi est actif et proposé dans les contrats.
- Étant donné un emploi utilisé par un contrat en vigueur, quand on tente de l'archiver, alors l'action est refusée (RG31).

### F02 — Gérer conventions, grilles, règles d'essai et de préavis
**Objectif** : appliquer les minima et durées légales ou conventionnelles sans valeur en dur. **Acteurs** : responsable RH ; valeurs initiales livrées par le pack. **Priorité** : Doit — MVP.
**Déroulement** : 1) choisir la convention de l'entité (P21) ; 2) consulter ou ajouter les échelons : catégorie, échelon, salaire minimum, date d'effet, délai d'avancement ; 3) une revalorisation crée **de nouvelles lignes datées** (l'ancienne n'est pas modifiée) ; 4) règles d'essai (type de contrat × catégorie → durée max, renouvellements) et de préavis (catégorie × tranche d'ancienneté → durée).
**Exceptions** : chevauchement de dates pour un même échelon → refus (RG02) ; ligne livrée par le pack (`is_system`) → modifiable seulement par une nouvelle date d'effet.
**Règles** : RG02, RG03. **Paramètres** : P21, P22. **Événement** : `hr.pay_grade_changed` (lu par 32). **Droits** : `hr.manage_reference`.
**Critères**
- Étant donné l'échelon 5A à 100 000 au 01/01/2026, quand on saisit 110 000 au 01/07/2026, alors un contrat du 15/03/2026 est contrôlé contre 100 000, et un avenant du 15/08/2026 contre 110 000.
- Étant donné deux lignes 5A aux mêmes dates, alors la seconde est refusée.

### F03 — Créer et tenir le dossier employé
**Objectif** : un dossier unique, complet et à jour par personne. **Acteurs** : gestionnaire RH (crée, modifie dans son périmètre), responsable RH. **Priorité** : Doit — MVP.
**Déclencheur** : embauche (F10), import (F18), conversion depuis 34.
**Déroulement** : 1) saisie de l'identité : nom, prénoms, nom d'usage, sexe (ISO 5218), date et lieu de naissance, nationalité(s), situation matrimoniale, photo ; 2) coordonnées : adresse, téléphones (E.164), emails perso et pro ; 3) type d'employé ; 4) champs sensibles : n° CNPS, pièce d'identité principale (type, n°, expiration), coordonnées bancaires (IBAN ou banque + compte, Mobile Money) ; 5) niveau d'études, langues ; 6) métadonnées du type (F21) ; 7) enregistrement : matricule attribué (F03.1), contrôle de doublon (F03.2).
**Variantes** : 7a. Doublon probable → écran de comparaison, choix « c'est la même personne » (ouvre le dossier existant) ou « personne différente » (motif tracé). 7b. Réembauche : dossier existant réactivé, nouveau contrat ; ancienneté reprise selon P07.
**Exceptions** : employé mineur sous l'âge minimum du pack (P23) → refus ; âge entre minimum et majorité → avertissement + pièce « autorisation parentale » exigée (RG06) ; quota du forfait atteint → refus (RG30).
**Règles** : RG04, RG05, RG06, RG07, RG30. **Données** : `Employee.*`. **Écrans** : Employés (liste, fiche onglets Identité, Contrats, Carrière, Famille, Pièces, Historique), formulaire. **Notifications** : N01. **Paramètres** : P01, P07, P23. **Événements** : `hr.employee_created`, `hr.employee_updated`. **Droits** : `hr.add_employee`, `hr.change_employee`, `hr.view_sensitive`.
**Critères**
- Étant donné un gestionnaire RH, quand il enregistre un employé complet, alors un matricule au format P01 est attribué et `hr.employee_created` est émis une fois après validation de la transaction.
- Étant donné un employé « Mbarga Jean, né le 02/03/1990 » existant, quand on saisit la même personne, alors un avertissement de doublon s'affiche avant l'enregistrement.
- Étant donné un utilisateur sans `hr.view_sensitive`, quand il ouvre une fiche, alors n° CNPS, banque et pièce d'identité sont masqués dans l'écran et l'API.

### F04 — Ayants droit et personnes à prévenir
**Déroulement** : ajouter un ayant droit (lien : conjoint, enfant, autre ; nom, sexe, date de naissance, à charge du… au…, scolarisé, handicap, pièce justificative) ; ajouter 1 à 3 personnes à prévenir (nom, lien, téléphone ; lien facultatif à une `Party`).
**Règles** : RG08 (enfant à charge jusqu'à l'âge P24, prolongé si scolarisé jusqu'à P25 ou handicap), RG09 (au plus P26 conjoints déclarés, défaut 1 ; le pack peut l'augmenter). **Événement** : `hr.dependents_changed` (32, 33). **Droits** : `hr.change_employee` + `hr.view_sensitive`.
**Critères** : Étant donné un enfant né il y a 21 ans, non scolarisé, P24 = 21, alors il n'est plus compté à charge ; scolarisé avec P25 = 23, il l'est.

### F05 — Établir un contrat
**Objectif** : formaliser les conditions d'emploi conformes. **Acteurs** : gestionnaire RH. **Priorité** : Doit — MVP.
**Préconditions** : employé non sorti ; aucun autre contrat en vigueur sur la période dans la même entité (RG10).
**Déroulement** : 1) choisir le type ; 2) dates : début, fin (obligatoire pour CDD) ; 3) emploi, poste, unité, lieu de travail ; 4) convention, catégorie, échelon (défaut : celui de l'emploi) ; 5) salaire de base (pré-rempli au minimum de la grille), devise de l'entité ; 6) temps de travail (heures / semaine ou horaire de 33) ; 7) période d'essai (durée proposée par `ProbationRule`) ; 8) clauses (texte libre, clauses types) ; 9) enregistrer en brouillon, numéro attribué ; 10) générer le PDF depuis le modèle du type.
**Variantes** : 4a. Salaire < minimum : avertissement ou blocage selon P22 (RG03). 7a. Essai > maximum légal → refus (RG12). 2a. CDD au-delà de la durée max du type → refus (RG11).
**Règles** : RG10–RG13, RG03. **Écrans** : fiche employé › Contrats › Nouveau. **Paramètres** : P02, P22. **Droits** : `hr.add_contract`.
**Critères**
- Étant donné un CDD de 30 mois et un type plafonné à 24 mois, alors l'enregistrement est refusé avec le message RG11.
- Étant donné un employé ayant un CDI en vigueur dans l'entité, quand on crée un second contrat qui chevauche, alors c'est refusé (RG10).

### F06 — Signer et mettre en vigueur un contrat
**Déroulement** : 1) déposer le contrat signé (ou signature électronique par add-on) ; 2) saisir la date de signature, et le visa si le type l'exige (RG14) ; 3) action « Signer » → état `signed` ; 4) à la date de début (immédiat si passée), tâche planifiée → `active` ; l'employé passe à `probation` si essai, sinon `active`.
**Exceptions** : pièces exigées bloquantes manquantes (P12) → refus de la signature (RG15).
**Événements** : `hr.contract_signed`, `hr.contract_activated` (32, 33, 78). **Notifications** : N02. **Droits** : `hr.sign_contract`.
**Critères** : Étant donné un contrat signé débutant demain, quand la tâche planifiée tourne demain, alors il passe `active` et l'événement est émis une seule fois.

### F07 — Établir un avenant
**Déroulement** : 1) sur un contrat en vigueur, choisir le type d'avenant (salaire, échelon, poste/emploi, temps de travail, prolongation, autre) ; 2) saisir les nouvelles valeurs et la date d'effet (≥ début du contrat) ; 3) brouillon → validé (si P10) → signé → appliqué à la date d'effet ; 4) les **conditions en vigueur à une date** sont recalculées (le contrat garde l'historique).
**Exceptions** : prolongation d'un CDD au-delà du nombre de renouvellements ou de la durée max → refus (RG11) avec proposition de requalification en CDI ; date d'effet antérieure à une paie clôturée → autorisée avec avertissement « rappel de paie » (RG16).
**Événement** : `hr.amendment_applied`. **Notifications** : N03. **Droits** : `hr.add_contract`, validation `hr.approve_amendment`.
**Critères** : Étant donné un avenant de salaire au 01/09, alors les conditions au 31/08 restent l'ancien salaire et celles au 01/09 le nouveau.

### F08 — Suspendre et reprendre un contrat
**Déroulement** : motif (liste : maladie, maternité, accident du travail, mise à pied, service national, congé sans solde, détention, autre — livrée par le pack), dates prévues, pièce ; état de l'emploi `suspended` pendant la période ; reprise à la date de fin ou manuelle.
**Règles** : RG17 (pendant une suspension pour maternité ou accident du travail, une sortie pour licenciement est bloquée sauf motif listé par le pack), RG18 (une fin de CDD pendant suspension reste à sa date, signalée). **Événements** : `hr.contract_suspended`, `hr.contract_resumed`. **Droits** : `hr.suspend_contract`.

### F09 — Période d'essai
**Déroulement** : alerte N04 à J-P05 de la fin d'essai ; actions : confirmer (employé `active`), renouveler (une fois si la règle le permet, durée ≤ max), rompre (ouvre F13 avec motif « rupture pendant l'essai », préavis selon le pack).
**Règles** : RG12. Sans action à la date, l'essai est **réputé concluant** (RG19) et l'employé passe `active` automatiquement (P06 permet de désactiver l'automatisme et de garder une alerte).
**Critères** : Étant donné un essai finissant hier sans décision et P06 = oui, alors l'employé est `active` et l'événement `hr.probation_confirmed` est émis.

### F10 — Embaucher
**Objectif** : faire entrer un employé de façon complète et contrôlée. **Acteurs** : gestionnaire RH ; 34 Recrutement (événement). **Priorité** : Doit — MVP.
**Déroulement** : 1) dossier (F03) existant ou créé ; 2) contrat (F05) ; 3) lancement de la liste de contrôle d'entrée du type d'employé (déclaration CNPS avec date et référence, visite médicale, matériel remis, compte utilisateur, présentation…), chaque élément avec responsable et échéance ; tâches créées dans 12 si installé ; 4) signature (F06) ; 5) mouvement « embauche » enregistré.
**Variantes** : 1a. Depuis 34 : sur `recruitment.hired`, un dossier et un contrat **brouillons** sont préparés (aucune activation sans le gestionnaire RH) et N05 est envoyée. 3a. Compte utilisateur : création proposée si P08.
**Règles** : RG15, RG20 (alerte si la déclaration d'embauche n'est pas cochée dans le délai P09). **Événements** : `hr.employee_hired`. **Notifications** : N05, N06. **Droits** : `hr.hire`.
**Critères** : Étant donné une embauche du 01/02 et P09 = 8 jours, quand le 10/02 la déclaration CNPS n'est pas cochée, alors N06 est envoyée au gestionnaire RH.

### F11 — Mouvement de carrière
**Déroulement** : 1) type : mutation (unité / lieu), promotion (emploi + catégorie), reclassement, changement d'échelon, changement de poste, détachement (vers entité ou organisation externe, dates), mutation inter-entités ; 2) valeurs nouvelles, date d'effet, motif, pièce (décision) ; 3) validation si le type l'exige (P11 ; 16 Workflows si installé) ; 4) application à la date : nouvelle `Assignment`, et **avenant généré** si salaire, échelon, emploi ou temps de travail change (RG21).
**Variantes** : mutation inter-entités : clôture du contrat dans l'entité A (motif « mutation », sans sortie de l'organisation), nouveau contrat dans B, matricule conservé, ancienneté reprise (RG22).
**Exceptions** : poste cible occupé et non multiple → avertissement ; date d'effet antérieure à la dernière affectation → refus.
**Événements** : `hr.movement_applied` (avec type). **Notifications** : N07. **Droits** : `hr.add_movement`, `hr.approve_movement`.
**Critères** : Étant donné une promotion validée au 01/03 qui change l'échelon, alors au 01/03 une affectation et un avenant sont créés et `hr.movement_applied` est émis.

### F12 — Intérim sur un poste
**Déroulement** : désigner un employé pour exercer un poste (titulaire absent ou vacant), dates, motif ; affectation `acting` qui s'ajoute à l'affectation principale ; fin automatique.
**Règles** : RG23 (l'intérimaire ne peut pas être le titulaire ; dates dans son contrat). **Événement** : `hr.acting_started/ended` (le noyau peut en déduire des droits temporaires). **Droits** : `hr.add_movement`.

### F13 — Sortie
**Objectif** : terminer la relation de travail de façon conforme et traçable. **Priorité** : Doit — MVP.
**Déroulement** : 1) motif (`ExitReason` du pack : démission, licenciement économique, licenciement pour motif personnel, faute lourde, fin de CDD, fin d'essai, retraite, décès, rupture d'un commun accord, abandon de poste, mutation sortante) ; 2) date de notification ; 3) préavis proposé par `NoticeRule` (catégorie, ancienneté), modifiable avec motif (dispense, préavis payé) ; 4) date de sortie effective ; 5) validation (si licenciement : `hr.approve_exit`) ; 6) liste de contrôle de sortie (restitution du matériel, désactivation du compte, entretien) ; 7) à la date effective : contrat `terminated`, employé `left`, événement vers 32 (solde de tout compte) et 33 (fin des droits) ; 8) certificat de travail généré ; 9) « réembauchable » oui/non avec motif (sensible).
**Exceptions** : RG17 (protection pendant suspension) ; motif exigeant un motif écrit (RG24) ; décès : pas de préavis, ayants droit signalés à la paie.
**Événements** : `hr.exit_notified`, `hr.exit_confirmed`. **Notifications** : N08, N09. **Paramètres** : P13 (désactivation du compte à J+n). **Droits** : `hr.manage_exit`, `hr.approve_exit`.
**Critères**
- Étant donné un licenciement pour motif personnel sans motif écrit, alors la validation est refusée (RG24).
- Étant donné une sortie effective aujourd'hui, alors le certificat est disponible, le compte est désactivé selon P13 et `hr.exit_confirmed` est émis une seule fois.

### F14 — Pièces du dossier et complétude
**Déroulement** : déposer une pièce (type, fichier, n°, dates de délivrance et d'expiration) ; pièces exigées calculées selon le type d'employé, le type de contrat, la nationalité (≠ pays de l'entité) ; taux de complétude ; une pièce plus récente du même type remplace l'ancienne (archivée).
**Règles** : RG25 (types de fichiers et taille max, P14), RG26 (complétude = pièces exigées valides / pièces exigées). **Paramètres** : P12, P14. **Droits** : `hr.manage_documents` ; types confidentiels (casier judiciaire, médical) : `hr.view_sensitive`.
**Critères** : Étant donné un étranger en CDD et la règle « permis de travail exigé pour les non-nationaux », alors le permis apparaît manquant et la complétude est < 100 %.

### F15 — Alertes d'échéance
**Déroulement** : tâche quotidienne (P15 heure) ; génère N04 (fin d'essai), N10 (fin de CDD à J-P03), N11 (pièce expirée ou à J-P04), N12 (fin de suspension), N13 (anniversaire d'ancienneté, facultatif) ; une alerte par objet et seuil (pas de répétition quotidienne sauf N10 si P16).
**Règles** : RG27. **Critères** : relancée deux fois le même jour, la tâche n'envoie aucune alerte en double.

### F16 — Avancement d'échelon à l'ancienneté
**Déroulement** : tâche mensuelle ; pour chaque contrat dont l'ancienneté dans l'échelon atteint `next_step_after_months`, crée un **mouvement brouillon** « changement d'échelon » ; le gestionnaire valide en masse.
**Règles** : RG28. Jamais appliqué sans validation.

### F17 — Registre du personnel et DSMO
**Déroulement** : registre (R01) : par ordre d'entrée, matricule, identité, nationalité, emploi, catégorie, dates d'entrée et de sortie, type de contrat, n° CNPS ; sortie PDF ou Excel ; « figer » produit un `RegisterSnapshot` horodaté avec empreinte (non modifiable). DSMO (R07) : année, effectifs début / fin, entrées, sorties par catégorie, sexe, nationalité, format du pack.
**Droits** : `hr.report`. **Critères** : un registre figé n'est plus modifiable et son empreinte est vérifiable.

### F18 — Import et export
**Déroulement** : modèle Excel fourni (employés, contrats, ayants droit, historique pour reprise) ; correspondance des colonnes ; **simulation** avec rapport ligne par ligne ; import en une transaction par lot ; export Excel, CSV, JSON HR Open Standards (Person, Employment), avec champs sensibles seulement si droit.
**Règles** : mêmes RG que la saisie (pas de contournement) ; RG29 (import identifie par matricule : mise à jour si existe, sinon création). **Droits** : `hr.import`, `hr.export`.
**Critères** : une simulation sur un fichier avec 2 erreurs n'écrit rien et renvoie les 2 lignes avec leur message.

### F19 — Données personnelles
**Déroulement** : 1) toute **consultation** de champ sensible est journalisée (qui, quand, quel employé) ; 2) export complet du dossier d'un employé (demande d'accès) en PDF + JSON ; 3) après la sortie + P17 années, anonymisation planifiée des données non légales (coordonnées, famille, banque, photo, pièces), registre conservé selon P18.
**Règles** : RG32. **Droits** : `hr.view_sensitive`, `hr.export_personal_data`.
**Critères** : Étant donné un employé sorti depuis plus que P17, quand la tâche tourne, alors adresse, téléphone, banque et photo sont effacés, le registre reste lisible.

### F20 — Gestion déléguée
**Déroulement** : affecter à un gestionnaire RH un périmètre (unités, avec ou sans sous-unités, ou entités), daté ; toutes les listes, recherches, exports et rapports sont filtrés.
**Règles** : RG33. **Critères** : un gestionnaire limité à l'unité Douala ne voit pas un employé de Yaoundé, même par l'API ou la recherche globale.

### F21 — Profils de métadonnées par type d'employé
**Déroulement** : l'administrateur définit des champs (code, type, obligatoire, liste, recherchable) par type d'employé ; le formulaire et l'API les valident dynamiquement (T2).
**Critères** : un champ obligatoire manquant renvoie une erreur sur ce champ.

### F22 — Tableau de bord RH
Indicateurs (§ 6), filtres par entité, unité, période ; rafraîchissement à la demande avec cache de 15 minutes.

---

## 4. Règles de gestion

| Code | Règle | Formule ou condition | Paramètre | F |
|------|-------|----------------------|-----------|---|
| RG01 | Code CITP-08 valide | appartient à la liste de référence | P20 | F01 |
| RG02 | Grilles sans chevauchement | pour (convention, catégorie, échelon) les périodes [effet, effet suivant[ sont disjointes | — | F02 |
| RG03 | Salaire ≥ minimum conventionnel | salaire de base ≥ minimum de l'échelon à la date | P22 (avertir / bloquer) | F02, F05, F07 |
| RG04 | Matricule unique et immuable | unique par organisation ; jamais modifié | P01 | F03 |
| RG05 | Doublon probable | même nom normalisé + date de naissance, ou même n° CNPS, ou même n° de pièce | — | F03.2 |
| RG06 | Âge minimum | âge à la date d'embauche ≥ P23 ; avertissement + pièce exigée si < majorité | P23 | F03, F10 |
| RG07 | Ancienneté | somme des périodes de contrat dans l'organisation (réembauche selon P07), moins les suspensions non assimilées du pack | P07 | F13, F16 |
| RG08 | Enfant à charge | âge < P24, ou < P25 si scolarisé, ou handicap | P24, P25 | F04 |
| RG09 | Nombre de conjoints | ≤ P26 | P26 | F04 |
| RG10 | Un contrat en vigueur | pas deux contrats non terminés qui se chevauchent pour le même employé et la même entité | — | F05 |
| RG11 | Limites des CDD | durée cumulée ≤ `max_duration_months` et renouvellements ≤ `max_renewals` du type | pack | F05, F07 |
| RG12 | Essai | durée ≤ max de `ProbationRule`, renouvellements ≤ max | pack | F05, F09 |
| RG13 | Fin obligatoire | type à durée déterminée ⇒ date de fin requise ; CDI ⇒ pas de date de fin | — | F05 |
| RG14 | Visa | si `ContractType.requires_visa` ou employé non national et P27, visa requis avant activation | P27 | F06 |
| RG15 | Pièces bloquantes | pièces exigées marquées bloquantes présentes et valides avant signature | P12 | F06, F10 |
| RG16 | Effet rétroactif | date d'effet < dernière période de paie clôturée ⇒ avertissement, événement avec `retroactive=true` | — | F07, F11 |
| RG17 | Protection pendant suspension | licenciement refusé pendant suspension maternité / accident du travail, sauf motifs autorisés par le pack | pack | F08, F13 |
| RG18 | Fin de CDD pendant suspension | la fin reste à sa date ; alerte | — | F08 |
| RG19 | Essai réputé concluant | à fin d'essai sans décision ⇒ confirmé si P06 | P06 | F09 |
| RG20 | Déclaration d'embauche | élément « déclaration CNPS » coché ≤ embauche + P09 jours, sinon alerte | P09 | F10 |
| RG21 | Mouvement → avenant | si salaire, échelon, emploi ou temps de travail change, un avenant est créé avec la même date d'effet | — | F11 |
| RG22 | Mutation inter-entités | matricule conservé, ancienneté reprise, contrat A clos sans sortie d'organisation | — | F11 |
| RG23 | Intérim | intérimaire ≠ titulaire ; période incluse dans son contrat | — | F12 |
| RG24 | Motif écrit | motifs marqués `requires_motive` ⇒ texte ≥ 20 caractères et pièce | — | F13 |
| RG25 | Fichiers | extension ∈ P14 ; taille ≤ P14 ; contrôle du type réel | P14 | F14 |
| RG26 | Complétude | pièces exigées valides / pièces exigées | P12 | F14 |
| RG27 | Unicité des alertes | une alerte par (objet, type, seuil) | P03, P04, P16 | F15 |
| RG28 | Avancement proposé | mois dans l'échelon ≥ `next_step_after_months` ⇒ mouvement brouillon | — | F16 |
| RG29 | Clé d'import | matricule ; sinon création avec contrôle de doublon | — | F18 |
| RG30 | Quota | employés actifs < limite du forfait | forfait | F03 |
| RG31 | Garde-fou référentiel | référentiel utilisé ⇒ archivage seulement | — | F01, F02 |
| RG32 | Anonymisation | sortie + P17 ans ⇒ effacement des champs non légaux ; registre conservé P18 ans | P17, P18 | F19 |
| RG33 | Périmètre | un gestionnaire ne voit que les employés dont l'affectation en vigueur est dans son périmètre | — | F20 |

---

## 5. Notifications

| Code | Événement | Destinataires | Canaux | Modèle | Désactivable | Fréquence |
|------|-----------|---------------|--------|--------|--------------|-----------|
| N01 | Dossier créé | Responsable hiérarchique | In-app | `hr_employee_created` | Admin | Immédiat |
| N02 | Contrat en vigueur | Gestionnaire RH, responsable, employé (si compte) | In-app, email | `hr_contract_active` | Admin | Immédiat |
| N03 | Avenant appliqué | Gestionnaire paie (32), employé | In-app, email | `hr_amendment_applied` | Admin | Immédiat |
| N04 | Fin d'essai proche | Responsable, gestionnaire RH | In-app, email | `hr_probation_ending` | Admin | J-P05, une fois |
| N05 | Embauche à finaliser (depuis 34) | Gestionnaire RH | In-app, email | `hr_hire_pending` | Non | Immédiat |
| N06 | Déclaration d'embauche en retard | Gestionnaire RH | In-app, email | `hr_declaration_late` | Admin | J+P09 puis tous les 3 jours |
| N07 | Mouvement à valider / appliqué | Valideur ; employé et responsable | In-app, email | `hr_movement` | Admin | Immédiat |
| N08 | Sortie notifiée | Responsable, paie, informatique (liste de sortie) | In-app, email | `hr_exit_notified` | Non | Immédiat |
| N09 | Sortie effective | Paie, 33, gestionnaire RH | In-app | `hr_exit_confirmed` | Non | Immédiat |
| N10 | Fin de CDD proche | Responsable, gestionnaire RH | In-app, email | `hr_fixed_term_ending` | Admin | J-P03 ; répétée si P16 |
| N11 | Pièce expirée / à expirer | Gestionnaire RH ; employé si `hr_portal` | In-app, email | `hr_document_expiring` | Admin | J-P04 et à expiration |
| N12 | Fin de suspension | Gestionnaire RH, responsable | In-app | `hr_suspension_ending` | Admin | J-3 |
| N13 | Anniversaire d'ancienneté | Responsable | In-app | `hr_seniority_anniversary` | Admin (désactivé par défaut) | Jour J |

---

## 6. Rapports et indicateurs

| Code | Rapport / indicateur | Mesure et formule | Filtres | Regroupements | Export | Droits |
|------|----------------------|-------------------|---------|---------------|--------|--------|
| R01 | Registre du personnel | Liste chronologique (F17) | Entité, période | — | PDF, Excel ; figé avec empreinte | `hr.report` |
| R02 | Effectif | Nombre d'employés avec contrat en vigueur à une date ; ETP = Σ temps de travail / durée légale (P19) ; effectif moyen = moyenne des effectifs de fin de mois | Entité, unité, type, contrat, date | Unité, emploi, catégorie, sexe | Excel, PDF | `hr.report` |
| R03 | Entrées et sorties | Nombre par période, par motif | Période | Motif, unité, type de contrat | Excel | `hr.report` |
| R04 | Taux de rotation | (entrées + sorties) / 2 / effectif moyen × 100 ; taux de départ = sorties / effectif moyen × 100 | Période | Unité | Excel | `hr.report` |
| R05 | Pyramide des âges et ancienneté | Effectif par tranche (P28) et sexe ; ancienneté moyenne | Date | Sexe, unité | Excel, PDF | `hr.report` |
| R06 | Échéances | CDD, essais, suspensions, pièces arrivant à échéance dans N jours | Horizon | Type d'échéance | Excel | `hr.view_employee` |
| R07 | DSMO | Format du pack | Année | — | Format pack, Excel | `hr.report` |
| R08 | Complétude des dossiers | % moyen, liste des dossiers incomplets | Unité, type | Pièce manquante | Excel | `hr.view_employee` |
| R09 | Postes vacants | Postes sans affectation en vigueur ; durée de vacance | Unité | Emploi | Excel | `hr.report` |
| R10 | Répartition | Sexe, nationalité, type de contrat, catégorie | Date | — | Excel | `hr.report` |

Tableau de bord par défaut : effectif et ETP, entrées / sorties du mois, rotation sur 12 mois, CDD et essais à échéance sous 30 jours, dossiers incomplets, postes vacants. Rafraîchissement : à l'ouverture, cache 15 min.

---

## 7. Matrice des droits par défaut

Périmètre : **P** = ses propres données ; **E** = son équipe (subordonnés) ; **S** = périmètre délégué (F20) ; **T** = toute l'entité.

| Action (permission) | Employé | Responsable hiérarchique | Gestionnaire RH | Responsable RH | Direction | Admin du module |
|---------------------|---------|--------------------------|-----------------|----------------|-----------|-----------------|
| Voir les fiches (`view_employee`) | P (portail) | E | S | T | T | T |
| Voir les champs sensibles (`view_sensitive`) | P | — | S | T | — | — |
| Créer / modifier un employé (`add_employee`, `change_employee`) | — | — | S | T | — | T |
| Contrats et avenants (`add_contract`) | — | — | S | T | — | — |
| Signer un contrat (`sign_contract`) | — | — | — | T | T | — |
| Valider un avenant (`approve_amendment`) | — | — | — | T | T | — |
| Mouvements (`add_movement`) | — | Proposer (E) | S | T | — | — |
| Valider un mouvement (`approve_movement`) | — | — | — | T | T | — |
| Suspendre (`suspend_contract`) | — | — | S | T | — | — |
| Sortie (`manage_exit`) | — | — | S | T | — | — |
| Valider un licenciement (`approve_exit`) | — | — | — | T | T | — |
| Pièces (`manage_documents`) | Déposer (portail) | — | S | T | — | — |
| Rapports (`report`) | — | E (hors sensibles) | S | T | T | T |
| Import / export (`import`, `export`) | — | — | S | T | — | T |
| Export de données personnelles (`export_personal_data`) | — | — | — | T | — | — |
| Référentiels (`manage_reference`) | — | — | — | T | — | T |
| Configuration (`admin`) | — | — | — | — | — | T |

**Séparation des tâches** : celui qui établit un avenant de salaire ou un mouvement ne peut pas le valider (SoD1) ; celui qui prépare une sortie pour licenciement ne peut pas la valider (SoD2). **Interdit** : l'administrateur du module ne voit pas les champs sensibles par défaut (configuration ≠ données) ; personne ne modifie un matricule ni un registre figé.
