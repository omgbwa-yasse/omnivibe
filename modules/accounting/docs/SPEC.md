# Module 25 — Comptabilité générale (`accounting`)

Version 1.0.0 · module transversal · cadrage et référentiel : [docs/groupe-finance.md](../../../docs/groupe-finance.md).

## Rôle

Tenir la comptabilité en partie double d'une entité, pour n'importe quel pays : plan de comptes, journaux, exercices et périodes, écritures (saisie, validation, extourne), lettrage, clôtures, devises, états. Le référentiel comptable (SYSCOHADA révisé, PCG, IFRS…) n'est jamais écrit dans le code : il vient du **pack pays** de l'entité (`country_packs/<iso>/finance.py`). Sans pack, le module fonctionne avec un plan de comptes libre.

**Dépendances** : noyau (organisations, utilisateurs, registre, audit). Le moteur fiscal (26) est facultatif. La trésorerie (27) se branche par l'add-on `treasury_accounting_link`.

## Fonctionnalités

| Code | Fonctionnalité | Service | Écran |
|------|----------------|---------|-------|
| F01.1 | Créer un compte (sous-compte du plan du pack ou plan libre) | `create_account` | Plan de comptes |
| F01.2 | Modifier, activer ou désactiver un compte | `update_account` | Plan de comptes |
| F01.3 | Créer ou modifier un journal | `save_journal` | Admin |
| F02.1 | Ouvrir un exercice (1 à 24 mois) et ses périodes mensuelles | `open_fiscal_year` | Onglet Exercices et clôtures |
| F03.1 | Saisir une écriture brouillon, en devise si besoin | `create_entry` | Onglet Nouvelle écriture |
| F03.2 | Modifier ou supprimer un brouillon | `update_draft`, `delete_draft` | Fiche écriture |
| F04.1 | Valider une écriture (numérotation sans trou) | `post` | Fiche écriture |
| F04.2 | Extourner une écriture validée | `reverse_entry` | Fiche écriture |
| F05.1 | Lettrer des lignes | `reconcile`, `unreconcile` | API |
| F05.2 | Lettrage automatique par tiers | `auto_reconcile` | API |
| F06.1 | Clôturer et rouvrir une période | `close_period`, `reopen_period` | Onglet Exercices et clôtures |
| F06.2 | Clôturer l'exercice (résultat, à-nouveaux) | `close_fiscal_year` | Onglet Exercices et clôtures |
| F07.1 | Saisir un cours de change | `set_rate` | Onglet Exercices et clôtures |
| F07.2 | Réévaluer les créances et dettes en devises | `revalue` | Onglet Exercices et clôtures |
| T11 | Installer plan, journaux et exercice du pack (idempotent) | `install_defaults` | Bouton « Installer » |
| — | Interface publique pour les autres modules | `post_entry` | — |

**Rapports** (`reports.py`) : balance générale, grand livre, bilan et compte de résultat (présentation fournie par le pack), balance des tiers, déclaration de TVA (collectée, déductible, due), export CSV des écritures.

## Règles de gestion

| Code | Règle |
|------|-------|
| RG01 | Une écriture validée est équilibrée (débit = crédit dans la devise du grand livre) et compte au moins deux lignes. Un écart d'arrondi de conversion est porté sur la plus grosse ligne. |
| RG02 | Une écriture validée n'est jamais modifiée ni supprimée ; seule une extourne, unique, la corrige. |
| RG03 | Aucune écriture dans une période clôturée ni hors d'un exercice ouvert. |
| RG04 | Numéro attribué à la validation, sans trou, par journal et par année (P02). |
| RG05 | Les comptes clients et fournisseurs exigent un tiers sur la ligne. |
| RG06 | Si P01 est activé, l'auteur d'une écriture ne la valide pas (SoD1). |
| RG07 | Lignes sur des comptes actifs du grand livre ; une ligne est au débit ou au crédit, jamais négative. |
| RG08 | Un lettrage regroupe des lignes validées d'un même compte lettrable dont le solde est nul. |
| RG09 | Une période ne se clôture que sans brouillon ; un exercice clôturé ne se rouvre pas. |
| RG10 | Clôture : soldes de charges et produits virés au compte de résultat (bénéfice ou perte), puis à-nouveaux des comptes de bilan dans l'exercice suivant. |
| RG11 | Lignes en devise : montant = montant en devise × cours de l'écriture ; la réévaluation porte l'écart sur les comptes de gain ou de perte de change (P07, P08). |

## Paramètres

| Code | Clé | Défaut | Effet |
|------|-----|--------|-------|
| P01 | `posting.require_other_validator` | non | RG06 ; une écriture reçue par `post_entry` avec un auteur reste brouillon |
| P02 | `numbering.pattern` | `{TYPE}-{YYYY}-{SEQ:5}` | RG04 (`{TYPE}` = code du journal) ; verrouillé après usage |
| P03 | `fiscal_year.start_month` | 1 | Exercice créé par `install_defaults` |
| P04 | `statements.regime` | normal | Système d'états |
| P05, P06 | `closing.result_profit`, `closing.result_loss` | pack | RG10 |
| P07, P08 | `fx.gain_account`, `fx.loss_account` | pack | RG11 |
| P09 | `suspense_account` | pack | Compte d'attente utilisé par l'add-on de liaison trésorerie |

Une valeur vide retombe sur celle du pack pays (`settings.value`).

**Contrôles de configuration** : C01 plan de comptes installé ; C02 exercice ouvert couvrant la date du jour ; C03 journaux de ventes, d'achats et d'opérations diverses actifs ; C04 comptes de clôture et de change renseignés.

## Droits

`accounting.view_accounting`, `accounting.enter_entries`, `accounting.post_entries`, `accounting.close_periods`, `accounting.admin`. Séparation des tâches SoD1 (P01). Cloisonnement par entité sur chaque requête.

## Événements émis

`journal_entry.posted`, `journal_entry.reversed`, `period.closed`, `period.reopened`, `fiscal_year.closed`, `accounting.defaults_installed`.

## API (`/api/v1/accounting/…`)

`setup`, `install`, `accounts`, `accounts/{id}`, `accounts/{id}/auto-reconcile`, `journals`, `journals/{id}`, `fiscal-years`, `fiscal-years/{id}/close`, `periods/{id}/close|reopen`, `rates`, `revalue`, `entries`, `entries/{id}`, `entries/{id}/post|reverse`, `reconcile`, `reconciliations/{id}`, `reports/{trial-balance|general-ledger|balance-sheet|income-statement|partners|taxes}`, `export.csv`.

## Interface web

`/accounting` (onglets Écritures, Nouvelle écriture, Balance, États financiers, TVA, Exercices et clôtures), `/accounting/entries/{id}`, `/accounting/accounts` (plan de comptes et grand livre), `/accounting/export`.

## Tests

`tests/test_accounting.py` (parcours nominaux, rapports, droits, cloisonnement, API) et `tests/test_accounting_edges.py` (cas limites de chaque règle). Couverture de `services.py` : 97 %.

## Points ouverts

- Les packs livrent les **comptes principaux** du plan (SYSCOHADA, PCG), pas l'intégralité des sous-comptes : l'entité complète par F01.1.
- Les présentations du bilan et du compte de résultat sont simplifiées (regroupement par préfixe de compte) ; les liasses fiscales officielles relèvent d'un add-on par pays.
