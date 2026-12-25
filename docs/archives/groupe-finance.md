# Groupe Finance de base — 25 Comptabilité, 26 Moteur fiscal, 27 Trésorerie

Statut : **livré** (21/12/2026). Cadrage validé le 21/12/2026, puis modules codés et testés. Spécifications détaillées : [25 Comptabilité](../modules/accounting/docs/SPEC.md), [26 Moteur fiscal](../modules/tax_engine/docs/SPEC.md), [27 Trésorerie](../modules/treasury/docs/SPEC.md) ; add-on `treasury_accounting_link` ; packs pays `cm` et `fr`.

État actuel : les trois dossiers `modules/accounting`, `modules/tax_engine` et `modules/treasury` ne contiennent qu'un manifeste (aucun modèle, service, API, écran ni test). Le pack `country_packs/cm` déclare SYSCOHADA, XAF et un taux de TVA, sans données.

## 1. Cadrage

| # | | 25 Comptabilité (`accounting`) | 26 Moteur fiscal (`tax_engine`) | 27 Trésorerie (`treasury`) |
|---|---|---|---|---|
| 1 | Type | Transversal, socle financier | Transversal, service de calcul | Transversal |
| 2 | Problème résolu | Tenir une comptabilité légale en partie double et produire les états financiers | Calculer toutes les taxes d'un document, une seule fois et de la même façon partout | Savoir à tout moment combien il y a en banque et en caisse, et ce qui va entrer ou sortir |
| 3 | Objectifs mesurables | Balance toujours équilibrée ; clôture mensuelle en moins de 5 jours ; états SYSCOHADA générés sans retraitement | Zéro écart de calcul entre ventes, achats et déclarations ; déclaration de TVA préremplie | Rapprochement bancaire mensuel à 100 % ; écart de caisse détecté le jour même |
| 4 | Utilisateurs | Comptable, chef comptable, directeur financier, commissaire aux comptes (lecture) | Fiscaliste, comptable ; utilisé surtout **par les autres modules** (17 Ventes, 18 Achats, 32 Paie) | Caissier, trésorier, directeur financier |
| 5 | Requiert | 4 Localisation, pack pays | 4 Localisation, pack pays | — (aucun, conformément au catalogue) |
| 6 | Add-ons | Obligatoire : aucun. Facultatifs : `accounting_consolidation`, `accounting_ifrs_ledger` (référentiel parallèle), `accounting_einvoice_archive` | Facultatifs : `tax_einvoicing_<pays>` (un par pays), `tax_withholding` (retenues à la source) | Recommandé : `treasury_accounting_link` (existe déjà en coquille). Facultatifs : `treasury_bank_feeds` (relevés automatiques), `treasury_forecast` |
| 7 | Contraintes | Acte uniforme OHADA (AUDCIF), plan SYSCOHADA révisé, conservation 10 ans, irréversibilité des écritures validées | Code général des impôts du pays, dates d'effet des taux, arrondis légaux | Secret bancaire, séparation des tâches (celui qui saisit ne valide pas) |
| 8 | MVP | Plan de comptes, journaux, exercices et périodes, écritures (brouillon → validée → extournée), lettrage, balance, grand livre, bilan et compte de résultat SYSCOHADA, clôture | Taxes, groupes de taxes, règles par pays et date, calcul, arrondis, comptes associés, rapport de TVA collectée et déductible | Comptes (banque, caisse, Mobile Money), mouvements, virements internes, import de relevés CSV et OFX, rapprochement, arrêtés de caisse, solde et prévision simple |
| 8b | Hors MVP | Consolidation multi-pays, IFRS en parallèle, analytique (→ 119), immobilisations (→ 30), budgets (→ 29) | Télédéclaration, facturation électronique (add-ons pays) | Flux bancaires automatiques, connecteurs Mobile Money (→ 28 Paiements) |
| 9 | Volumes | 1 000 à 50 000 lignes d'écriture par mois et par entité | Calcul en moins de 50 ms pour un document de 200 lignes | 100 à 5 000 mouvements par mois |

**Dépendances légères.** Le moteur fiscal ne connaît pas la comptabilité : il renvoie des codes de compte, et c'est la comptabilité qui les résout. La trésorerie fonctionne sans comptabilité. Le passage en écritures se fait par l'add-on `treasury_accounting_link`, qui requiert `accounting` **configuré**. Profondeur maximale : 1.

**Interfaces publiques (et rien d'autre entre modules) :**
- `tax_engine.services.compute(entity_id, date, lines, partner_regime)` → lignes de taxe : base, montant, compte de rattachement, mention ;
- `accounting.services.post_entry(...)` et `accounting.services.reverse_entry(...)` : seule porte d'entrée pour les autres modules et add-ons ;
- événements : `journal_entry.posted`, `journal_entry.reversed`, `period.closed`, `fiscal_year.closed`, `cash_movement.recorded`, `bank_statement.imported`, `reconciliation.done`, `cash_count.closed`.

## 2. Normes et référentiels (étape 1b.1)

| Norme / format | Élément | Décision | Où |
|---|---|---|---|
| AUDCIF (Acte uniforme OHADA relatif au droit comptable, révisé 2017) | Partie double, pièce justificative, irréversibilité, exercice de 12 mois | Oui | `JournalEntry`, état « validée » non modifiable, extourne seule correction possible |
| SYSCOHADA révisé | Plan de comptes classes 1 à 9 | Oui, livré par le pack `cm` (données datées) | `Account`, `ChartTemplate` |
| SYSCOHADA révisé | Système normal : bilan, compte de résultat, tableau des flux de trésorerie, notes annexes | Bilan et compte de résultat au MVP ; TFT et notes en version suivante | `reports.py`, gabarits d'états déclaratifs fournis par le pack |
| SYSCOHADA révisé | Système minimal de trésorerie (SMT) pour les très petites entités | Paramétrable (P : `regime = normal / smt`) | `accounting` P03 |
| IFRS / PCG / US GAAP | Autres référentiels | Structure prête (`Ledger` par référentiel) ; contenu par add-on ou pack | `Ledger` |
| ISO 4217 | Devises | Oui (devise de l'entité + devise de la pièce, cours du jour) | `JournalLine.currency`, `amount_currency` |
| CGI Cameroun | TVA 19,25 % (taux de 17,5 % + centimes additionnels communaux), exonérations, retenues à la source | Oui, **données du pack, datées, à vérifier sur la loi de finances en vigueur** avant livraison | `TaxRule` |
| ISO 20022 camt.053 / MT940 / OFX / CSV | Relevés bancaires | OFX et CSV au MVP ; camt.053 en version suivante | `treasury.interop` |
| EN 16931 / UBL (Peppol) | Facture électronique | Hors MVP (add-on pays) | — |

## 3. Logiciels de référence (étape 1b.2)

| Fonction |   | Sage 100 (Afrique) | Décision Omni |
|---|---|---|---|
| Plans comptables par pays | Oui (l10n) | SYSCOHADA natif | Retenu, via les packs pays |
| Écritures modifiables après validation | Non (verrouillage par date) | Non | Retenu : irréversible, extourne |
| Lettrage | Oui | Oui | Retenu, manuel et automatique (montant + référence) |
| Taxes « prix TTC / HT », taxe sur taxe | Oui | Partiel | Retenu (centimes additionnels = taxe sur taxe) |
| Rapprochement bancaire avec règles | Oui | Oui | Retenu, règles de rapprochement configurables |
| Arrêté de caisse avec billetage | Non (PdV seulement) | Partiel | **Amélioré** : billetage par coupure selon la devise |
| Mobile Money comme compte de trésorerie | Non natif | Non | **Amélioré** : type de compte « Mobile Money » |

## 4. Glossaire (fixe les noms des classes)

| Terme | Classe | Module |
|---|---|---|
| Plan de comptes / compte | `ChartTemplate`, `Account` | 25 |
| Référentiel (livre) | `Ledger` | 25 |
| Journal (achats, ventes, banque, caisse, OD, à-nouveaux) | `Journal` | 25 |
| Exercice, période | `FiscalYear`, `Period` | 25 |
| Écriture, ligne d'écriture | `JournalEntry`, `JournalLine` | 25 |
| Extourne | `JournalEntry.reversal_of` | 25 |
| Lettrage | `Reconciliation` | 25 |
| Tiers comptable (compte auxiliaire) | `JournalLine.partner` → `contacts.Party` si installé, sinon libellé | 25 |
| Taxe, groupe de taxes, règle (taux daté) | `Tax`, `TaxGroup`, `TaxRule` | 26 |
| Régime fiscal du tiers (assujetti, exonéré, export) | `TaxRegime` | 26 |
| Position fiscale (substitution de taxe) | `TaxMapping` | 26 |
| Compte de trésorerie (banque, caisse, Mobile Money) | `CashAccount` | 27 |
| Mouvement, virement interne | `CashMovement`, `InternalTransfer` | 27 |
| Relevé, ligne de relevé | `BankStatement`, `StatementLine` | 27 |
| Règle de rapprochement | `MatchingRule` | 27 |
| Arrêté de caisse, billetage | `CashCount`, `CashCountLine` | 27 |
| Prévision | `CashForecast` | 27 |

## 5. Liste de profondeur (D01–D18)

| # | Dimension | 25 Comptabilité | 26 Moteur fiscal | 27 Trésorerie |
|---|---|---|---|---|
| D01 | Référentiels | Plan, journaux, exercices | Taxes, groupes, régimes, règles | Types de comptes, coupures, catégories de mouvements |
| D02 | Types configurables | Type de journal (préfixe, séquence, comptes autorisés) | Type de taxe (pourcentage, fixe, taxe sur taxe) | Type de compte (banque, caisse, Mobile Money) |
| D03 | Métadonnées | Exclu (structure légale fixe) | Exclu | Exclu |
| D04 | Entrée | Saisie, import CSV, `post_entry` des autres modules | Règles livrées par le pack, import | Saisie, import de relevés |
| D05 | Vie | Brouillon → validée → extournée ; lettrage | Versions datées des taux | Mouvement → rapproché |
| D06 | Physique | Exclu | Exclu | Caisse physique : billetage |
| D07 | Numérique | Pièce justificative jointe (14 Archivage si installé) | Exclu | Relevé joint |
| D08 | Mouvements | Exclu (la trésorerie les porte) | Exclu | Virements internes, dépôts, retraits |
| D09 | Masse | Validation groupée, lettrage automatique | Recalcul d'un lot | Rapprochement automatique |
| D10 | Sortie | Clôture de période et d'exercice, à-nouveaux | Taux archivés par date de fin | Clôture d'un compte (solde nul obligatoire) |
| D11 | Conformité | AUDCIF, conservation 10 ans, séquences sans trou | CGI, arrondis légaux | Séparation des tâches, plafond de caisse |
| D12 | Organisation | Cloisonnement par entité, droits par journal | Règles par pays et par entité | Comptes rattachés à une unité, caissiers désignés |
| D13 | Collaboration | Validation par un autre que l'auteur (paramétrable) | — | Validation des virements au-delà d'un seuil |
| D14 | Interopérabilité | Export FEC-like CSV, import d'écritures | Export du rapport de TVA | OFX, CSV ; camt.053 ensuite |
| D15 | Publication | Exclu | Exclu | Exclu |
| D16 | Recherche et IA | Recherche des écritures ; suggestion de compte (validation humaine) | — | Suggestion de rapprochement |
| D17 | Pilotage | Balance, grand livre, bilan, résultat, balance âgée | Rapport TVA collectée / déductible | Position de trésorerie, prévision à 30/60/90 jours |
| D18 | Exploitation | `defaults.py` (journaux et exercice), plan installé depuis le pack | `defaults.py` depuis le pack | `defaults.py` (caisse principale) |

**Estimation** : 25 Comptabilité environ 14 classes, 26 Moteur fiscal environ 7, 27 Trésorerie environ 10. Le domaine est grand, mais le MVP reste en dessous des 20 classes par module : l'analytique, les immobilisations, les budgets et la consolidation sont des **modules séparés** du catalogue (119, 30, 29) ou des add-ons.

## 6. Règles clés pressenties (détaillées à l'étape 2)

- **25** : une écriture validée est équilibrée (débit = crédit, dans la devise de l'entité) et non modifiable ; seule l'extourne la corrige. Aucune écriture dans une période close. Numérotation sans trou par journal et par exercice. Les comptes de tiers exigent un tiers. Clôture d'exercice : génère les à-nouveaux et le report du résultat.
- **26** : le taux appliqué est celui en vigueur à la date du document. Arrondi par ligne ou par document (paramètre du pack). Taxe sur taxe calculée dans l'ordre déclaré. Une taxe utilisée ne se supprime pas : on la clôt par une date de fin.
- **27** : le solde d'une caisse n'est jamais négatif (paramétrable). Un virement interne crée deux mouvements liés. Un mouvement rapproché n'est plus modifiable. L'écart d'arrêté de caisse est tracé et exige un motif. Au-delà d'un seuil, il faut une double validation.

## 7. Ordre de construction proposé

1. **26 Moteur fiscal** (sans dépendance financière) avec les données du pack `cm` ;
2. **25 Comptabilité** avec le plan SYSCOHADA du pack `cm` ;
3. **27 Trésorerie** ;
4. finalisation de l'add-on `treasury_accounting_link` (mouvement → écriture).

Chaque module suit ensuite les étapes 2 à 11 (spécification, configuration, diagrammes, modèle, code, écrans, tests, docs), comme les modules du noyau.

## 8. Couverture mondiale (décision du 21/12/2026)

Tous les pays du monde sont à couvrir. Conséquences sur la conception :

- **Aucune règle de pays dans le code des modules.** Plans comptables, taxes, taux, arrondis, états financiers, formats de relevés et mentions légales sont des **données** livrées par les packs pays (`country_packs/<iso>`), versionnées et datées. Les modules 25, 26 et 27 sont des moteurs génériques.
- **Comptabilité multi-référentiels** : un `Ledger` par référentiel (SYSCOHADA, PCG, IFRS, US GAAP, HGB…), plan de comptes hiérarchique de longueur libre, exercices décalés (début à n'importe quel mois, exercice de 4 à 24 mois pour le premier ou le dernier), états financiers décrits par des gabarits fournis par le pack.
- **Moteur fiscal générique** : TVA, GST et HST, taxes de vente américaines par juridiction (État, comté, ville), taxes en cascade (taxe sur taxe), taxes fixes par unité, prix TTC ou HT, autoliquidation, exonérations par régime du tiers, retenues à la source ; juridictions hiérarchiques (pays → région → ville) et taux datés.
- **Multi-devise obligatoire** : toute pièce peut être en devise étrangère, avec le cours du jour, la réévaluation à la clôture et les écarts de change réalisés et latents (ISO 4217, devises à 0, 2 ou 3 décimales).
- **Calendriers et langues** : dates fiscales selon le calendrier de l'entité (module 4), libellés de comptes et de taxes traduisibles.
- **Packs livrés au MVP** : le pack `cm` complet (référence SYSCOHADA, zone OHADA) et un pack de **démonstration générique** qui prouve qu'un second pays ne demande aucun code (par exemple `fr` : PCG, TVA à plusieurs taux). Les autres pays s'ajoutent comme packs, sans toucher aux modules ; un gabarit de pack et un guide de création sont livrés.
- **Séparation des tâches** : paramètre `posting.require_other_validator`, désactivé par défaut (petites structures) et que le pack pays ou l'administrateur peut imposer.

## 9. Point restant

Valider ce cadrage pour passer aux spécifications détaillées et au code.
