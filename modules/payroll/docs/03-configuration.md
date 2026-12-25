# 32 Paie — Étape 3 : spécification de la configuration

Statut : **proposé** (21/12/2026). Entrées : `02-fonctionnalites.md` (§ 2.8), `01b-referentiel.md` (§ 7, 8).

Lecture typée par `omni.core.settings.resolve("payroll", clé, entity=)`, écriture par `set_setting` (droit `payroll.admin`, trace ancienne et nouvelle valeur). Résolution : entité → organisation → défaut du pack → défaut du module. Aucun paramètre au niveau utilisateur ou unité : la paie d'une entité obéit à une seule règle.

## 3.1 Paramètres

| Code | Clé | Libellé | Type | Défaut | Portée | Validation | Effet | Verrouillé après usage | Section |
|------|-----|---------|------|--------|--------|------------|-------|------------------------|---------|
| P01 | `currency` | Devise de paie | Choix ISO 4217 | Devise du pack pays de l'entité (XAF) | Entité | Code ISO connu | RG16 | **Oui** (après la 1ʳᵉ clôture) | Général |
| P02 | `numbering.payslip_pattern` | Format du n° de bulletin | Gabarit | `BP-{ENTITY}-{YYYY}-{SEQ:6}` | Entité | Doit contenir `{SEQ}` ; jetons connus | RG12 | Oui (pour l'année en cours après la 1ʳᵉ clôture) | Numérotation |
| P03 | `payment.day` | Jour de paiement | Entier | 28 | Organisation, entité | 1–31 (dernier jour si le mois est plus court) | Date prévue des périodes, bulletin | Non | Général |
| P04 | `proration.method` | Méthode de prorata | Choix : `calendar`, `thirty` | Valeur du pack (`thirty` pour CM, VERIFY) | Entité | — | RG06 | Non (s'applique aux calculs suivants) | Calcul |
| P05 | `checks.net_gap_percent` | Seuil d'écart de net vs mois précédent | Décimal (%) | 20 | Organisation, entité | 0–100 (0 = désactivé) | Anomalie A06 | Non | Contrôles |
| P06 | `import.mapping` | Correspondances présences et planning → rubriques | JSON validé | Livré par le pack (voir 3.6) | Entité | Schéma : clé source connue → code de rubrique existant et actif | F08 | Non | Intégrations |
| P07 | `import.require_closed_attendance` | Exiger la clôture des présences avant calcul définitif | Booléen | Oui | Entité | — | RG07 | Non | Calcul |
| P08 | `profile.default` | Profil de paie par défaut | Texte (code d'un `PayProfile`) | `STANDARD` (pack) | Entité | Profil actif de l'entité | F06 | Non | Général |
| P09 | `declarations.reminder_days` | Rappel d'échéance de déclaration | Entier (jours) | 5 | Organisation, entité | 0–30 (0 = aucun) | N05 | Non | Notifications |
| P10 | `compute.async_threshold` | Calcul en tâche de fond au-delà de | Entier (bulletins) | 50 | Organisation | 1–5 000 | F10, N01 | Non | Exploitation |
| P11 | `distribution.auto` | Diffuser les bulletins à la clôture | Booléen | Non | Entité | — | F16, N04 | Non | Notifications |
| P12 | `privacy.keep_years` | Conservation des bulletins et livres | Entier (années) | 10 (VERIFY : obligation la plus longue entre travail et OHADA) | Organisation, entité | 5–50 | RG15, purge | Non (jamais plus court que le pack) | Données personnelles |
| P13 | `checks.block_unverified` | Bloquer la validation si une valeur « à vérifier » est utilisée | Booléen | Non | Organisation, entité | — | A08 devient bloquante | Non | Contrôles |
| P15 | `payslip.reviewed` | Présentation du bulletin relue | Booléen | Non | Entité | — | Contrôle C08 | Non | Général |
| P14 | `rounding.default` | Arrondi par défaut | Choix : `unit`, `ten`, `hundred`, `none` | `unit` (au franc) | Entité | — | RG09 (surchargé par rubrique) | Oui (après la 1ʳᵉ clôture de l'année) | Calcul |

Le pack peut **imposer** une valeur (P01, P04, P12 minimum) : elle s'affiche « imposée par le pack » et n'est plus modifiable au niveau entité.

## 3.2 Données de référence

Toutes sont des modèles `OmniModel` par entité, `code` unique, archivables si utilisées (T6), traduisibles pour le libellé.

| Liste | Livré par `payroll_cm` | Champs | Modifiable par | Règles |
|-------|------------------------|--------|----------------|--------|
| Rubriques (`PayItem` + `PayItemVersion`) | Salaire de base, sursalaire, ancienneté, heures sup. (par taux), indemnités de transport et de logement, avantages en nature, absences non payées, PVID salarial/patronal, prestations familiales, accidents du travail, IRPP, CAC, CFC salarial/patronal, FNE, RAV, TDL, net à payer, rappels | Code, libellé, nature, ordre, imprimable, arrondi, système ; version : du / au, mode, formule, assiettes alimentées, compte | Admin paie ; rubriques système : pack seulement | RG01–RG04 |
| Assiettes (`Base`) | BRUT, COTIS_CNPS, IMPOSABLE, CFC, TDL_BASE | Code, libellé, plafond éventuel (constante) | Admin paie | Une assiette système n'est pas supprimable |
| Constantes (`Constant` + `ConstantValue`) | SMIG, PLAFOND_CNPS, taux PVID, PF (par régime), AT (par classe), CFC, FNE, CAC, ABATTEMENT_FRAIS, DEDUCTION_ANNUELLE, SEUIL_IRPP | Code, libellé, unité (montant, %) ; valeur : du / au, valeur, source, à vérifier | Admin paie ; système : pack | RG05 |
| Barèmes (`Scale` + `ScaleBracket`) | IRPP (progressif annuel), RAV (à seuil), TDL (à seuil), QUOTITE_SAISISSABLE, AVANTAGES_NATURE | Code, mode (progressif / à seuil) ; tranches : de, à, taux ou montant ; du / au ; source ; à vérifier | idem | Tranches contiguës, sans chevauchement |
| Profils (`PayProfile` + `PayProfileItem`) | STANDARD, CADRE, STAGIAIRE | Code, libellé, rubriques ordonnées | Admin paie | Un profil utilisé n'est pas supprimable |
| Grilles (`SalaryGrid` + `GridCell`) | Aucune (dépend de la convention) | Catégorie, échelon, montant, du / au | Admin paie | Facultatif |
| Organismes (`Agency`) | CNPS, DGI, Commune (TDL), CRTV (RAV) | Code, nom, identifiant employeur | Admin paie | — |
| Déclarations (`DeclarationType`) | DIPE (mensuelle), RECAP_ANNUEL | Code, organisme, périodicité, échéance (jour), colonnes (rubriques / assiettes) | Pack ; colonnes ajoutables | — |
| Régime de l'entité | Paramètres d'entité du pack : régime PF (général, agricole, enseignement privé), classe de risque AT (A, B, C), n° employeur CNPS, NIU | — | Admin paie | Requis : contrôle C04 |

## 3.3 Séquences

| Séquence | Gabarit | Jetons | Remise à zéro | Portée | Sans trou |
|----------|---------|--------|---------------|--------|-----------|
| Bulletin | P02 `BP-{ENTITY}-{YYYY}-{SEQ:6}` | `{ENTITY}`, `{YYYY}`, `{YY}`, `{MM}`, `{SEQ:n}` | Annuelle | Entité | **Oui** : attribuée dans la transaction de clôture, verrou de ligne |

L'écran affiche l'aperçu du prochain numéro.

## 3.4 Modèles

| Modèle | Usage | Format | Variables | Modifiable par |
|--------|-------|--------|-----------|----------------|
| `payslip` | Bulletin (mentions L1) | PDF (HTML → PDF) | `entity` (nom, adresse, NIU, n° CNPS), `employee` (nom, matricule, n° CNPS, catégorie, échelon, poste, date d'entrée), `period`, `lines` (imprimables), `totals` (brut, retenues, net, coût employeur), `cumuls`, `payment_date`, `number`, `hash` | Admin paie (copie du modèle du pack) |
| `final_receipt` | Reçu pour solde de tout compte | PDF | `employee`, `exit_date`, `lines`, `net` | Admin paie |
| `work_certificate` | Certificat de travail | PDF | `employee`, `start`, `end`, `positions` | Admin paie |
| N01–N06 | Notifications | In-app, email | `period`, `count`, `link`, `due_date` | Admin paie |

## 3.5 Éléments livrés comme modèles

- **Postes par défaut** : `payroll_clerk` (gestionnaire : view, prepare, recall, report), `payroll_manager` (responsable : view, prepare, validate, close, recall, report), `cfo` (DAF : view, report), `payroll_admin` (manage_reference, admin — aucun montant).
- **Données de démonstration** : 10 employés fictifs, 2 mois calculés et clos, 1 rappel, 1 solde de tout compte.

## 3.6 Correspondances P06 livrées

| Source | Rubrique par défaut |
|--------|---------------------|
| `attendance.overtime.<règle>` (par taux) | `HS_<taux>` |
| `attendance.unpaid_absence` (jours) | `ABS_NP` |
| `shifts.night_minutes` | `PRIME_NUIT` (inactive par défaut : dépend de la convention) |
| `shifts.on_call_minutes` | `ASTREINTE` (inactive par défaut) |

## 3.7 Contrôles « module configuré »

| # | Contrôle | Bloquant | Message |
|---|----------|----------|---------|
| C01 | Un pack paie installé pour le pays de l'entité | Oui | « Installez le pack paie du pays (Configuration → Installer le pack). » |
| C02 | Au moins une rubrique de nature « net » et un profil actif | Oui | « Aucun profil de paie actif. » |
| C03 | Gabarit P02 valide | Oui | « Le format du numéro doit contenir {SEQ}. » |
| C04 | Régime de l'entité renseigné (régime PF, classe AT, n° CNPS employeur, NIU) | Oui | « Complétez le régime social et fiscal de l'entité. » |
| C05 | Constantes et barèmes valides à la date de la période ouverte | Oui | « Aucune valeur de <code> au <date>. » |
| C06 | Valeurs « à vérifier » encore présentes | Non | « N valeurs du pack sont à faire confirmer. » |
| C07 | Correspondances P06 vers des rubriques actives | Non | « Correspondance vers une rubrique inconnue : <clé>. » |
| C08 | Modèle de bulletin relu | Non | Indicateur posé par l'admin |

## 3.8 Assistant de configuration

1. Contrôle C01 → bouton « Installer le pack Cameroun ».
2. Régime de l'entité (C04).
3. Paramètres essentiels pré-remplis : P02, P03, P04, P08.
4. Revue des valeurs « à vérifier » : liste avec source, bouton « confirmer » (retire le marqueur, trace qui et quand).
5. Profils et grilles.
6. Postes et droits.
7. Récapitulatif C01–C08 et ouverture de la première période.

Reprenable à tout moment ; aucune étape ne perd les saisies.

## 3.9 Add-ons et packs

| Add-on | Ajoute |
|--------|--------|
| `payroll_cm` (obligatoire au Cameroun) | Toutes les données de 3.2, P04 et P12 imposés, modèle de bulletin, déclaration DIPE, correspondances P06 |
| `payroll_accounting_link` | Comptes par version de rubrique (`AccountingMap`), journal comptable cible ; contrôle : 25 configuré |
| `payroll_bank_transfer` | Mode de paiement par employé, format de fichier bancaire, opérateur Mobile Money |
| `payroll_loans` | Rubrique de remboursement, échéanciers |
| `payroll_portal` | Diffusion en ligne (rend P11 effectif côté portail) |

Une nouvelle version du pack (ex. loi de finances) ajoute des **versions datées** ; elle ne modifie jamais une valeur déjà utilisée par une période close.

## 3.10 Transport

Export / import YAML de la configuration (paramètres, rubriques et versions, assiettes, constantes, barèmes, profils, grilles, organismes, correspondances), sans aucun montant de salarié. Import en simulation d'abord, refus si un code système diffère du pack installé.

## 3.11 Valeurs par défaut idempotentes

`payroll.defaults.install(entity_id)` charge le pack du pays de l'entité : `get_or_create` par code, ajout des versions datées manquantes, aucune modification d'une rubrique client, compteurs non nuls renvoyés. Appelé par l'assistant, la commande `payroll_defaults` et l'activation du module.

## 3.12 Navigation

| Nœud | Écran | Droit minimal |
|------|-------|---------------|
| Paie → Mes bulletins | F21 | (soi-même) |
| Paie → Période | Bulletins, variables, anomalies, actions | `payroll.view` |
| Paie → Variables | Saisie et import | `payroll.prepare` |
| Paie → Rappels | F14 | `payroll.recall` |
| Paie → Déclarations et rapports | R01–R08 | `payroll.report` |
| Paie → Configuration | Rubriques, constantes, barèmes, profils, grilles, organismes, paramètres, assistant | `payroll.manage_reference` |

## 3.13 Écarts entre la spécification et la version 0.1.0

- **P10 (calcul en tâche de fond)** est déclaré mais pas encore utilisé : le calcul est synchrone. Il reste rapide jusqu'à quelques centaines de bulletins ; le passage à Celery est prévu en 0.2.
- **Modèle de bulletin** : la mise en page est fixe (`pdf.py`, mentions du Code du travail). Un modèle modifiable passera par le module 121 Documents en 0.2.
- **Cumuls annuels** : ils sont calculés à la demande à partir des bulletins clos (fonction `cumul()`), sans table dédiée.
- **Grilles salariales** : modèle et prise en compte dans le calcul présents ; écran et API de saisie en 0.2.
- **Transport YAML de la configuration (3.10)** et **assistant pas à pas (3.8)** : en 0.2. L'écran Configuration regroupe déjà les étapes (pack, immatriculation, valeurs à vérifier, rubriques, constantes, dossiers).
