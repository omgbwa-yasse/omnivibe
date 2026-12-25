# Module 27 — Trésorerie (`treasury`)

Version 1.0.0 · module transversal · cadrage : [docs/groupe-finance.md](../../../docs/groupe-finance.md).

## Rôle

Suivre l'argent réellement disponible : comptes bancaires, caisses et portefeuilles Mobile Money, mouvements, virements internes, import des relevés (OFX, CSV), rapprochement bancaire, arrêtés de caisse par coupures, position et prévisions de trésorerie.

**Dépendances** : noyau uniquement. La comptabilisation automatique des mouvements est assurée par l'add-on `treasury_accounting_link` (requiert 25 et 27 configurés).

## Fonctionnalités

| Code | Fonctionnalité | Service |
|------|----------------|---------|
| F01 | Créer, modifier, clôturer un compte de trésorerie | `create_account`, `update_account`, `close_account` |
| F02.1 | Enregistrer un mouvement (interface publique, idempotente) | `record_movement` |
| F02.2 | Annuler un mouvement avec motif | `cancel_movement` |
| F03.1 | Demander un virement interne, entre devises si besoin | `request_transfer` |
| F03.2 | Approuver ou refuser un virement (SoD1) | `decide_transfer` |
| F04.1 | Importer un relevé OFX ou CSV, avec simulation | `import_statement`, `parse_ofx`, `parse_csv` |
| F05.1 | Rapprochement automatique (montant, dates, règles) | `auto_reconcile` |
| F05.2 | Rapprochement manuel ou création du mouvement depuis la ligne | `reconcile_line`, `unreconcile_line` |
| F06 | Arrêté de caisse (coupures × quantités ou total) | `count_cash`, `denominations` |
| F07 | Position par compte et devise, prévisions à 30/60/90 jours | `position`, `add_forecast` |

## Règles de gestion

| Code | Règle |
|------|-------|
| RG01 | Un mouvement n'est jamais supprimé : il est annulé avec un motif ; un mouvement rapproché ne peut pas être annulé. |
| RG02 | Après un paiement, le solde reste ≥ −découvert autorisé ; une caisse ne passe jamais en négatif sauf P01. Contrôle sous verrou de ligne. |
| RG03 | Un virement interne crée deux mouvements liés (sortie et entrée, convertie si les devises diffèrent) ; au-delà de P02 il attend l'approbation d'une autre personne. |
| RG04 | Une ligne de relevé n'est importée qu'une fois par compte (identifiant bancaire ou empreinte date, montant, libellé). |
| RG05 | Le rapprochement automatique associe une ligne à un seul mouvement ouvert de même montant dans un écart de P04 jours ; sinon une règle de rapprochement peut créer le mouvement. |
| RG06 | Arrêté de caisse : écart = compté − théorique ; au-delà de P03 un motif est exigé ; l'écart est enregistré comme mouvement. |
| RG07 | Un compte clôturé a un solde nul et ne reçoit plus de mouvement. |

## Paramètres et contrôles

| Code | Clé | Défaut |
|------|-----|--------|
| P01 | `cash.allow_negative` | non |
| P02 | `transfer.approval_threshold` | 0 (jamais) |
| P03 | `cash_count.reason_threshold` | 0 |
| P04 | `reconciliation.date_tolerance_days` | 3 |

C01 au moins un compte de trésorerie ; C02 au moins une catégorie de mouvement active. Les catégories par défaut (et leur compte comptable) viennent du pack pays.

## Droits et données sensibles

Droits : `treasury.view_treasury`, `treasury.record_movements`, `treasury.approve_transfers`, `treasury.reconcile`, `treasury.count_cash`, `treasury.admin`. Le numéro de compte (IBAN) est un champ sensible : l'API le masque (`•••• 1234`) pour qui n'est pas administrateur, et l'audit ne journalise pas sa valeur.

## Événements émis

`cash_movement.recorded`, `cash_movement.cancelled`, `transfer.done`, `bank_statement.imported`, `reconciliation.done`, `cash_count.closed`.

## API (`/api/v1/treasury/…`)

`position`, `accounts`, `accounts/{id}`, `accounts/{id}/close`, `accounts/{id}/statements`, `accounts/{id}/auto-reconcile`, `accounts/{id}/count`, `movements`, `movements/{id}/cancel`, `transfers`, `transfers/{id}/approve|reject`, `lines/{id}/reconcile|unreconcile`, `categories`, `rules`, `forecast`.

## Interface web

`/treasury` (position, nouveau mouvement, virement, virements à approuver, nouveau compte) et `/treasury/{id}` (mouvements, import de relevé, rapprochement, arrêté de caisse).

## Tests

`tests/test_treasury.py` et `tests/test_treasury_edges.py`. Couverture de `services.py` : 99 %. Add-on de liaison : `addons/treasury_accounting_link/tests/test_link.py`.
