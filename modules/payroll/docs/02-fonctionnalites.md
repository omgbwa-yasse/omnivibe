# 32 Paie — Étape 2 : spécification fonctionnelle détaillée

Statut : **proposé** (21/12/2026). Entrées : `01-cadrage.md`, `01b-referentiel.md` (décisions § 8).

## 2.1 Arbre des fonctionnalités

| F | Fonctionnalité | MoSCoW | Cible |
|---|----------------|--------|-------|
| F01 | Rubriques et versions datées | Doit | MVP |
| F02 | Assiettes | Doit | MVP |
| F03 | Constantes et barèmes datés | Doit | MVP |
| F04 | Profils de paie | Doit | MVP |
| F05 | Grilles salariales | Devrait | MVP |
| F06 | Dossier de paie de l'employé et éléments fixes | Doit | MVP |
| F07 | Éléments variables (saisie, import) | Doit | MVP |
| F08 | Reprise des présences et du planning (33, 78) | Doit | MVP |
| F09 | Périodes de paie | Doit | MVP |
| F10 | Calcul et simulation | Doit | MVP |
| F11 | Bulletin explicable (détail ligne à ligne) | Doit | MVP |
| F12 | Contrôles et anomalies | Doit | MVP |
| F13 | Validation (SoD1) et clôture | Doit | MVP |
| F14 | Rappels et régularisations | Doit | MVP |
| F15 | Solde de tout compte | Doit | MVP |
| F16 | Bulletins PDF et diffusion | Doit | MVP |
| F17 | Livre et journal de paie | Doit | MVP |
| F18 | Déclarations (DIPE, récapitulatif annuel) | Doit | MVP |
| F19 | Tableau de bord et rapports | Devrait | MVP |
| F20 | Installation du pack et valeurs par défaut | Doit | MVP |
| F21 | Mon bulletin (lecture par l'employé) | Devrait | MVP (consultation simple ; portail complet = add-on) |
| F22 | Calcul net → brut | Devrait | Version suivante |
| F23 | Écritures comptables | Ne fera pas | Add-on `payroll_accounting_link` |
| F24 | Virements et Mobile Money | Ne fera pas | Add-on `payroll_bank_transfer` |
| F25 | Prêts et avances | Ne fera pas | Add-on `payroll_loans` |
| F26 | Télétransmission DIPE | Ne fera pas | Après obtention du format officiel |

## 2.2 Grille standard (Payslip, PayRun, PayItem, VariableElement, références)

| # | Décision |
|---|----------|
| S01 Création | Rubrique : code, libellé, nature, formule, ordre. Variable : employé, rubrique, période, quantité / taux / montant. Bulletin : uniquement par calcul |
| S02 Modification | Rubrique : nouvelle version datée (jamais rétroactive sur une période close). Bulletin : jamais à la main, on corrige les entrées puis on recalcule ; figé après clôture |
| S03 Duplication | Rubrique et profil copiables (code nouveau) |
| S04 Archivage | Rubriques, profils, barèmes, grilles : archivés si utilisés |
| S05 Suppression | Rubriques système interdites ; rubrique, constante, barème utilisés : refus (T6). Variables : supprimables tant que la période est ouverte. Bulletins clos : jamais |
| S06 Numérotation | Bulletin : `BP-{ENTITY}-{YYYY}-{SEQ:6}`, attribué à la clôture, sans trou (P02) |
| S07 Listes | Bulletins de la période (filtres unité, statut, anomalies) ; variables par période ; rubriques par nature |
| S08 Vues enregistrées | Non au MVP |
| S09 Recherche | Employé (nom, matricule), rubrique, période |
| S10 Actions groupées | Calculer, recalculer, valider, clôturer, diffuser une population |
| S11 Import | CSV des variables `matricule;rubrique;quantite;taux;montant` avec simulation (F07) ; import des rubriques et barèmes du pack (F20) |
| S12 Export | Livre de paie, journal, état DIPE, cumuls : CSV et Excel ; bulletins PDF |
| S13 Pièces jointes | Justificatif sur une variable (facultatif, T12) |
| S14 Discussion | Commentaire sur une anomalie, motif de rappel |
| S15 Historique | Versions de rubriques ; audit de chaque calcul, validation, clôture, consultation de bulletin |
| S16 Activités | Non |
| S17 Notifications | N01–N06 |
| S18 Impression | Bulletin (modèle du pack), livre de paie |
| S19 Étiquettes | Nature et catégorie de rubrique |
| S20 Champs personnalisés | Rubriques propres au client (pas de champs libres) |
| S21 Validation | Circuit calcul → contrôle → validation (autre personne) → clôture |
| S22 Multi-entité | Une entité = une devise = un pack (H2) ; cloisonnement strict |
| S23 Multidevise / multilingue | Devise de l'entité (XAF) ; libellés de rubriques traduisibles |
| S24 Portail | Lecture de ses bulletins clos (F21) ; portail complet = add-on |
| S25 Rapports | R01–R08 |
| S26 Tâches planifiées | Rappel d'échéance DIPE (P09) ; purge selon conservation (P12) |
| S27 API | REST + événements `payroll.*` |
| S28 MCP | `my_payslips` (lecture, soi-même) ; rien d'autre (données sensibles) |
| S29 Données personnelles | Montants sensibles : droit `payroll.view` requis, audit des consultations, conservation P12 |
| S30 Hors-ligne | Non |
| S31 Accessibilité | Bulletin HTML en tableau, PDF balisé si possible |
| S32 Type configurable | Nature de rubrique, type de bulletin (normal, rappel, solde, simulation) |
| S33 Profil de métadonnées | Non |
| S34 Emplacement | Non |
| S35 Mouvements tracés | Rappels (`Recall`) |
| S36 Panier | Population d'une campagne (filtres enregistrés sur la campagne) |
| S37 Garde-fou | Rubriques système, références utilisées, périodes closes |
| S38 Versions | Versions datées des rubriques, constantes, barèmes |
| S39 Signature | Empreinte SHA-256 du bulletin à la clôture |
| S40 Interopérabilité | CSV/Excel, DIPE CSV |
| S41 Indexation | Non |
| S42 Quotas | Nombre de bulletins par mois selon le forfait (message clair) |

## 2.3 Fiches

### F01 — Rubriques et versions datées

**Objectif** : décrire chaque ligne de bulletin sans code. **Acteurs** : administrateur paie ; le pack livre les rubriques système.
**Données** : `PayItem` (code, libellé, nature : gain, retenue, cotisation, base, cumul, information ; ordre ; imprimable ; arrondi ; système) ; `PayItemVersion` (valable du / au, mode de calcul, formule, assiettes alimentées, compte de schéma comptable).
**Modes de calcul** : montant fixe ; quantité × taux ; base × taux (salarial et patronal) ; barème (`scale`) sur une base ; expression.
**Langage d'expression** (décision 1) : nombres, `+ - * /`, comparaisons, `si(cond, a, b)`, `min`, `max`, `arrondi(x, n)`, `plafond(x, p)`, `base("CODE")`, `rub("CODE")`, `const("CODE")`, `bareme("CODE", x)`, `cumul("CODE")`, variables `jours_payes`, `jours_periode`, `heures`, `anciennete_mois`, `categorie`. Analysé en arbre et évalué par un interpréteur limité ; aucune fonction Python appelable.
**Règles** : RG01, RG02, RG03, RG04.
**Critères**
- Étant donné une rubrique système, quand on tente de la supprimer ou de modifier sa formule, alors c'est refusé ; seule une nouvelle version datée est possible (par le pack).
- Étant donné une formule qui référence une rubrique calculée plus tard, quand on l'enregistre, alors l'erreur « ordre de calcul » est renvoyée (RG03).
- Étant donné l'expression `__import__('os')`, quand on l'enregistre, alors elle est refusée comme syntaxe inconnue.

### F02 / F03 — Assiettes, constantes, barèmes

Assiette = somme des rubriques qui l'alimentent (brut, cotisable CNPS, imposable). Constante et barème : valeurs datées, sans chevauchement (RG05), avec **source obligatoire** (texte et article) et marqueur « à vérifier ». Barème : tranches `de`, `à`, taux ou montant forfaitaire, mode progressif (par tranche) ou à seuil (montant de la tranche atteinte : RAV, TDL).
**Critère** : la constante « plafond CNPS » valable au 01/01/2026 est appliquée à un calcul de janvier 2026, l'ancienne valeur à un rappel de décembre 2025.

### F04 / F05 — Profils et grilles

Profil = liste ordonnée des rubriques d'une population (cadres, non-cadres, stagiaires, expatriés). L'employé reçoit un profil ; des rubriques peuvent être ajoutées ou exclues pour lui (F06). Grille : catégorie × échelon → salaire de base, datée ; le salaire de base vient de la grille si le contrat la référence, sinon du contrat (`hr`).

### F06 — Dossier de paie de l'employé

Créé à la première paie à partir de `hr.interface.situation` (contrat, catégorie, salaire, temps de travail, n° CNPS, unité). Porte : profil, mode de paiement, éléments fixes datés (prime de transport, logement, etc.), rubriques exclues. **Lecture seule** des données du contrat : on les corrige dans `hr`.
**Critère** : employé sans contrat en vigueur sur la période → exclu de la campagne avec l'anomalie A01.

### F07 / F08 — Éléments variables

Saisie (employé, rubrique, quantité, taux, montant, justificatif) ou import CSV avec simulation. Reprise automatique à l'ouverture et au recalcul : heures supplémentaires validées et absences non payées de la période de présence clôturée (33), heures de nuit et astreintes du planning verrouillé (78), chacune vers la rubrique désignée par le paramètre de correspondance (P06). Les reprises sont marquées « source : présences / planning » et ne sont pas modifiables à la main (on corrige à la source).
**Règle** : RG07 (période de présence clôturée, sauf simulation).

### F09 — Périodes de paie

Une par mois et par entité : `ouverte → calculée → validée → close`. Une seule période ouverte à la fois (RG08). Date de paiement prévue (P03).

### F10 / F11 — Calcul, simulation, bulletin explicable

1. Le gestionnaire choisit la population (tous, unité, liste) et lance le calcul (asynchrone au-delà de P10 bulletins).
2. Pour chaque employé : prorata (entrée, sortie, suspension) → rubriques du profil dans l'ordre → assiettes → cotisations → impôts (cumuls annuels) → net → arrondi.
3. Chaque ligne garde base, taux, montants salarial et patronal **et la trace** : version de rubrique, constantes et barèmes utilisés.
4. Recalcul = suppression et refaite des bulletins non validés (idempotent).
**Simulation** : même moteur, pour un employé et des valeurs hypothétiques, rien n'est enregistré.
**Règles** : RG06, RG07, RG09, RG10. **Événement** : `payroll.calculated`.
**Critères**
- Étant donné un salaire de 300 000 et les constantes du pack, quand on calcule, alors chaque ligne cite la constante et la version utilisées et le net = brut − retenues salariales.
- Étant donné un employé entré le 16 d'un mois de 30 jours, alors `jours_payes` = 15 et le salaire de base est proratisé.

### F12 — Contrôles

| Code | Anomalie | Bloquante |
|------|----------|-----------|
| A01 | Pas de contrat en vigueur | Oui (exclu) |
| A02 | Net négatif | Oui |
| A03 | Salaire de base < SMIG proratisé | Oui |
| A04 | Retenues > quotité saisissable (barème du pack) | Oui |
| A05 | N° CNPS absent | Non |
| A06 | Écart de net > P05 % par rapport au mois précédent | Non |
| A07 | Rubrique sans version valide à la date | Oui |
| A08 | Constante ou barème marqué « à vérifier » utilisé | Non (bandeau) |

Une anomalie non bloquante peut être **acquittée** avec un commentaire.

### F13 — Validation et clôture

Validation par un utilisateur qui **n'a pas lancé le dernier calcul** (SoD1, RG11), sans anomalie bloquante. Clôture : numérotation sans trou (RG12), empreinte SHA-256 du bulletin, figement des cumuls et des déclarations, période close (RG13). Réouverture impossible : on corrige par rappel (F14). **Événements** : `payroll.validated`, `payroll.closed` (totaux par rubrique et par employé, pour comptabilité et virements).

### F14 — Rappels

Sur une période close : recalcul avec les entrées corrigées (ou une nouvelle version de règle datée), différence par rubrique portée sur la période ouverte en lignes « rappel » (`Recall` : période d'origine, motif, auteur). Le bulletin d'origine reste intact.
**Critère** : une prime de 20 000 oubliée en mars, saisie en rappel en avril, produit en avril une ligne « Rappel mars : prime » et les cotisations et l'IRPP correspondants recalculés sur les cumuls.

### F15 — Solde de tout compte

Déclenché par `hr.exit_confirmed` (ou à la main) : bulletin de type « final » de la période de sortie, prorata, indemnité compensatrice de congés (solde de 33 via son interface), préavis payé ou non effectué, indemnité de licenciement ou de départ (formule du pack selon motif et ancienneté). Reçu pour solde de tout compte et certificat de travail (modèle) générés à la clôture.

### F16 — Bulletins PDF et diffusion

PDF selon le modèle du pack (mentions L1), généré à la clôture, stocké protégé (T12). Diffusion : marquage « diffusé » et notification N04 ; téléchargement par l'employé de **ses** bulletins clos (F21).

### F17 — Livre et journal de paie

Livre : un tableau employés × rubriques imprimables de la période. Journal : totaux par rubrique (salarial, patronal) et par compte du schéma comptable. Exports CSV et Excel.

### F18 — Déclarations

Définies par le pack : organisme, périodicité, rubriques et colonnes. Cameroun : **DIPE mensuelle** (par salarié : brut, cotisable, imposable, IRPP, CAC, CNPS salarial et patronal, CFC, FNE, RAV, TDL) et récapitulatif annuel. Générées à la clôture, figées, exportées en CSV ; échéance rappelée (N05).

### F20 — Pack et valeurs par défaut

`defaults.install` charge les rubriques, assiettes, constantes, barèmes, profils et déclarations de l'add-on du pays de l'entité ; idempotent par code ; n'écrase jamais une rubrique client. Sans pack : contrôle bloquant C01.

## 2.4 Règles de gestion

| Code | Règle | Paramètre |
|------|-------|-----------|
| RG01 | Rubrique système : ni suppression ni modification hors nouvelle version du pack | — |
| RG02 | Versions d'une rubrique sans chevauchement ; une version utilisée par une période close n'est plus modifiable | — |
| RG03 | Une formule ne référence que des rubriques d'ordre inférieur, assiettes, constantes, barèmes, variables connues ; pas de cycle | — |
| RG04 | Langage d'expression limité (liste fermée de fonctions) | — |
| RG05 | Valeurs datées d'une constante ou d'un barème sans chevauchement ; source obligatoire | — |
| RG06 | Prorata = jours payés / jours de la période (méthode du pack : calendaire ou 30 jours) | P04 |
| RG07 | Calcul définitif seulement si la période de présence (33) est clôturée ; simulation toujours possible | P07 |
| RG08 | Une seule période ouverte par entité | — |
| RG09 | Arrondi par rubrique (défaut : au franc) | — |
| RG10 | Impôts calculés sur cumuls annuels (annualisation selon le pack) | — |
| RG11 | SoD1 : le dernier calculateur ne valide pas | — |
| RG12 | Numéro de bulletin attribué à la clôture, sans trou ni doublon | P02 |
| RG13 | Période close : aucune modification ; correction par rappel | — |
| RG14 | Contrôles bloquants A01–A04, A07 empêchent la validation | P05 |
| RG15 | Conservation : aucun bulletin purgé avant P12 années | P12 |
| RG16 | Montants en Decimal, devise de l'entité | — |

## 2.5 Notifications

| Code | Événement | Destinataires |
|------|-----------|---------------|
| N01 | Calcul terminé (asynchrone) | Gestionnaire qui l'a lancé |
| N02 | Campagne prête à valider | Responsables paie (sauf le calculateur) |
| N03 | Période close | Gestionnaires, DAF |
| N04 | Bulletin disponible | Employé |
| N05 | Échéance de déclaration à J−P09 | Responsables paie |
| N06 | Sortie confirmée : solde à calculer | Gestionnaires |

## 2.6 Rapports

| Code | Rapport | Filtres |
|------|---------|---------|
| R01 | Livre de paie | Période, unité |
| R02 | Journal de paie (par rubrique, par compte) | Période |
| R03 | Masse salariale et coût employeur | Période, unité, catégorie |
| R04 | État des cotisations par organisme | Période |
| R05 | DIPE | Période |
| R06 | Cumuls annuels par employé | Année |
| R07 | Écarts mois à mois | Période |
| R08 | Anomalies | Période, statut |

## 2.7 Droits

| Action | Employé | Gestionnaire paie | Responsable paie | DAF | Admin paie |
|--------|---------|-------------------|------------------|-----|------------|
| Voir ses bulletins clos | ✓ | ✓ | ✓ | ✓ | ✓ |
| Voir les bulletins du périmètre (`payroll.view`) | — | ✓ | ✓ | ✓ | — |
| Saisir variables, calculer (`payroll.prepare`) | — | ✓ | ✓ | — | — |
| Valider (`payroll.validate`, SoD1) | — | — | ✓ | — | — |
| Clôturer, diffuser (`payroll.close`) | — | — | ✓ | — | — |
| Rappels (`payroll.recall`) | — | ✓ | ✓ | — | — |
| Rapports et déclarations (`payroll.report`) | — | ✓ | ✓ | ✓ | — |
| Rubriques, constantes, profils, pack (`payroll.manage_reference`) | — | — | — | — | ✓ |
| Paramètres (`payroll.admin`) | — | — | — | — | ✓ |

Périmètre : unité ou entité. L'administrateur paie ne voit aucun montant (séparation configuration / données). Toute consultation de bulletin est journalisée.

## 2.8 Paramètres pressentis (détaillés à l'étape 3)

P01 devise (de l'entité), P02 gabarit du numéro de bulletin, P03 jour de paiement, P04 méthode de prorata, P05 seuil d'écart (%), P06 correspondances présences/planning → rubriques, P07 exiger la clôture des présences, P08 profil par défaut, P09 délai de rappel de déclaration, P10 seuil de calcul asynchrone, P11 diffusion automatique à la clôture, P12 conservation (années).
