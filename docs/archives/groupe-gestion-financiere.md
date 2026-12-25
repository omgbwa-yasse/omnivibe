# Groupe Gestion financière — 119 Analytique, 29 Budgets, 30 Immobilisations, 28 Paiements, 126 Recouvrement

Statut : **cadrage à valider** (22/12/2026). Prolonge le groupe Finance de base ([groupe-finance.md](groupe-finance.md) : 25 Comptabilité, 26 Moteur fiscal, 27 Trésorerie, livrés).

État de départ : 119, 29 et 30 n'existent pas ; 28 Paiements (v0.2.0) et 126 Recouvrement (v0.1.0) sont des coquilles verticales (un modèle, écrans génériques `/apps`).

Ordre de construction : **119 → 29 → 30 → 28 → 126** (le budget se suit par axe analytique ; les immobilisations passent leurs dotations en comptabilité et en analytique ; le recouvrement s'appuie sur les paiements).

## 1. Cadrage

| # | | 119 Analytique (`analytic`) | 29 Budgets (`budgets`) | 30 Immobilisations (`fixed_assets`) | 28 Paiements (`payments`) | 126 Recouvrement (`collections`) |
|---|---|---|---|---|---|---|
| 1 | Type | Transversal | Transversal | Transversal | Transversal (existant, refonte) | Transversal (existant, refonte) |
| 2 | Problème | Savoir ce que coûte et rapporte chaque service, projet, site ou activité | Prévoir, voter, engager et suivre la consommation des crédits | Tenir le registre des biens durables, leurs amortissements et leurs sorties | Encaisser et décaisser par tous les moyens (espèces, chèque, virement, Mobile Money, carte) avec preuve | Relancer les impayés de façon graduée, jusqu'au contentieux |
| 3 | Objectifs | 100 % des charges et produits ventilés ; résultat par axe sans retraitement | Aucun engagement au-delà du crédit disponible (sauf dépassement autorisé et tracé) ; taux d'exécution à jour chaque jour | Dotations calculées et passées sans saisie manuelle ; inventaire physique rapproché du registre | Chaque paiement rattaché à une pièce et à un mouvement de trésorerie ; remboursement tracé | Délai moyen de recouvrement (DSO) suivi ; aucune créance échue sans action |
| 4 | Utilisateurs | Contrôleur de gestion, comptable, responsables de centre (lecture) | Ordonnateur, contrôleur budgétaire, responsables de service, organe délibérant (vote) | Comptable, gestionnaire du patrimoine, agents d'inventaire | Caissier, comptable, trésorier, tiers (reçu) | Chargé de recouvrement, comptable, juriste |
| 5 | Requiert | 25 Comptabilité **configurée** | 25 Comptabilité ; 119 facultatif (budget par axe) | 25 Comptabilité **configurée** | 27 Trésorerie, 9 Contacts | 9 Contacts, 25 Comptabilité (créances échues) |
| 6 | Add-ons | `analytic_allocation_keys` (clés de répartition) | `budgets_public_sector` (nomenclature par nature et fonction, mandats/titres), `budgets_projects` | `fixed_assets_inventory_scan` (codes-barres) | `payments_mobile_money_<opérateur>`, `payments_card` | `collections_legal` (passage en contentieux → 117 Juridique) |
| 7 | Contraintes | SYSCOHADA classe 9 (comptabilité analytique de gestion, facultative) ; aucune règle de pays dans le code | Principes budgétaires (annualité, spécialité, sincérité) ; pour le secteur public : engagement → liquidation → ordonnancement → paiement, séparation ordonnateur / comptable | SYSCOHADA : amortissement linéaire ou dégressif, approche par composants, plus ou moins-values de cession ; taux fiscaux datés par pack pays | Plafond de paiement en espèces par pays (pack), reçus numérotés sans trou | Pénalités de retard et indemnité forfaitaire selon le pack pays ; données personnelles (125) |
| 8 | MVP | Axes et sections hiérarchiques ; règles de ventilation automatique (compte → section, avec pourcentages) ; ventilation manuelle d'une ligne d'écriture ; lignes analytiques créées à la validation des écritures (événement `journal_entry.posted`) et extournées avec elles ; résultat par section ; balance analytique | Exercice budgétaire ; budget par version (initial, rectificatif) ; lignes par compte ou nature et par axe ; circuit préparation → soumis → voté → exécutoire ; engagements (réservation de crédit) ; consommation réelle lue en comptabilité ; virements de crédits ; état d'exécution ; alertes de seuil | Catégories (compte d'immobilisation, compte d'amortissement, méthode et durée par défaut) ; fiche de bien (acquisition, composants, localisation, responsable) ; plan d'amortissement calculé ; dotations périodiques passées par `accounting.post_entry` ; cession et mise au rebut avec plus ou moins-value ; réévaluation simple ; inventaire physique | Paiement entrant et sortant ; moyens de paiement configurables ; rattachement à une ou plusieurs pièces (ventes, achats, factures) ; mouvement de trésorerie créé par l'interface publique de 27 ; reçu PDF ; remboursement ; annulation motivée ; lot de paiements | Échéancier des créances (lu en comptabilité ou fourni par les modules de vente) ; scénarios de relance (niveaux, délais, canal, modèle) ; relances générées chaque nuit ; promesses de paiement et échéanciers négociés ; litiges qui suspendent les relances ; balance âgée ; passage en contentieux |
| 8b | Hors MVP | Coûts complets et coûts standards, imputation rationnelle | Budget pluriannuel (autorisations de programme), consolidation | Crédit-bail (IFRS 16), consolidation | Connecteurs réels des opérateurs (add-ons) | Agences de recouvrement externes, scoring de risque |
| 9 | Volumes | 1 à 5 lignes analytiques par ligne d'écriture | 100 à 5 000 lignes budgétaires par exercice | 50 à 20 000 biens par entité | 100 à 20 000 paiements par mois | 100 à 10 000 créances ouvertes |

## 2. Interfaces publiques (et rien d'autre entre modules)

- **119** : `analytic.services.distribute(entity_id, account_code, amount, date)` renvoie la ventilation proposée ; écoute `journal_entry.posted` et `journal_entry.reversed` ; émet `analytic_line.created`.
- **29** : `budgets.services.check_available(entity_id, account_code, axis_codes, amount, date)` et `budgets.services.commit(...)` / `release(...)` pour les modules d'achats ; lit le réalisé par `accounting.selectors.balances` ; émet `budget.voted`, `budget.threshold_reached`.
- **30** : appelle `accounting.services.post_entry` pour les dotations et les cessions ; émet `asset.acquired`, `asset.depreciated`, `asset.disposed`.
- **28** : `request_payment`, `confirm_payment`, `refund_payment`, `payments_for` (déjà déclarés) ; appelle `treasury.services.record_movement` ; émet `payment.confirmed`, `payment.refunded`.
- **126** : écoute `payment.confirmed` pour solder les créances ; émet `dunning.sent`, `receivable.litigation`, `receivable.legal_action` (consommé par 117 via l'add-on).

## 3. Normes et références

| Référence | Élément | Décision |
|---|---|---|
| SYSCOHADA révisé | Classe 9 (analytique), comptes 2x (immobilisations), 28x (amortissements), 681/781 (dotations, reprises), 81/82 (cessions) | Oui, comptes fournis par le pack `cm` ; aucun code de compte en dur |
| IAS 16 / approche par composants | Composants, durée d'utilité, valeur résiduelle | Oui (composants au MVP ; IFRS 16 hors MVP) |
| Règlement général sur la comptabilité publique (zone CEMAC) | Engagement, liquidation, ordonnancement, paiement ; séparation ordonnateur / comptable | Circuit générique au MVP ; nomenclature publique par l'add-on `budgets_public_sector` |
| ISO 20022 pain.001 / pain.008 | Ordres de virement et de prélèvement | Export pain.001 en version suivante |
| Directive 2011/7/UE, Code de commerce (pack `fr`) | Pénalités de retard, indemnité forfaitaire de 40 € | Données du pack, pas de code |

## 4. Logiciels de référence

| Fonction |   | Sage | Décision Omni |
|---|---|---|---|
| Plans analytiques multiples, distribution en % | Oui | Oui (axes) | Retenu, plusieurs axes simultanés |
| Budget avec engagements | Partiel (budget simple) | Oui (Sage Budget) | **Amélioré** : engagement, alerte et blocage paramétrables |
| Amortissement par composants | Non | Oui | Retenu |
| Relances multi-niveaux | Oui (follow-up) | Oui | Retenu, avec promesses et litiges |
| Mobile Money natif | Non | Non | **Amélioré** : moyen de paiement de premier rang |

## 5. Estimation

119 : ~8 classes. 29 : ~10. 30 : ~9. 28 : ~7 (refonte). 126 : ~8 (refonte). Chaque module suit ensuite les étapes 2 à 11 du constructeur de modules (spécifications, configuration, diagrammes, modèle, code, écrans dédiés, tests, documentation, données de démonstration ajoutées à `seed_business_demo`).

## 6. Point restant

Valider ce cadrage pour enchaîner les cinq modules dans l'ordre 119 → 29 → 30 → 28 → 126.
