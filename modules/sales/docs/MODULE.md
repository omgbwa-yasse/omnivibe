# 17 — Sales (`sales`)

Sales documents (module 17): quotes, invoices and credit notes share one model, `SalesDocument`.

**Dépend de** : contacts, tax_engine, products  
**Version** : 0.2.0

## Objets

| Classe | Champs |
|---|---|
| `SalesDocument` | kind, number, state, customer, date, due_date, currency, origin, source, untaxed, tax, total, paid, notes |
| `SalesLine` | document, product, label, quantity, unit_price, discount_percent, tax_rate, subtotal |
| `Payment` | document, date, amount, method, reference |

## Règles de gestion

Sales services (module 17). Public interface used by the sector modules:

    create_invoice(entity=, lines=[{label, quantity, unit_price, product?, tax_rate?, discount_percent?}],
                   customer=None, origin="", post=True, actor=None) -> SalesDocument
    register_payment(doc, amount=, method=, actor=)
    credit_note(invoice, lines=None, reason="")

RG01 a document is posted with at least one line; RG02 posted documents are locked (totals frozen);
RG03 a payment never exceeds the balance; RG04 a credit note never exceeds the invoice total;
RG05 a paid or partially paid invoice cannot be cancelled (issue a credit note).

## Services (interface publique)

- `create_document()`
- `create_invoice()`
- `post_document()`
- `accept_quote()`
- `register_payment()`
- `credit_note()`
- `cancel()`
- `outstanding()`

## Paramètres

- **P01** `numbering.invoice_pattern` (template, défaut `FA-{ENTITY}-{YYYY}-{SEQ:5}`)
- **P02** `numbering.quote_pattern` (template, défaut `DV-{ENTITY}-{YYYY}-{SEQ:5}`)
- **P03** `invoice.payment_days` (integer, défaut `30`)

## Droits

- `sales.operate` : Valider, encaisser et annuler les pièces de vente
- `sales.view` : Consulter les données du module
- `sales.manage` : Créer et modifier les fiches et référentiels du module

## Événements émis

- `invoice.posted`
- `invoice.paid`
- `credit_note.posted`
- `quote.accepted`

## API

CRUD sur `/api/v1/sales/<objet>s` pour chaque classe (lecture `sales.view`, écriture `sales.manage` ; états, numéros et montants calculés non modifiables).

- `POST /api/v1/sales/<SalesDocument>/<id>/post` (`sales.operate`)
- `POST /api/v1/sales/<SalesDocument>/<id>/accept` (`sales.operate`)
- `POST /api/v1/sales/<SalesDocument>/<id>/pay` (`sales.operate`)
- `POST /api/v1/sales/<SalesDocument>/<id>/credit-note` (`sales.operate`)
- `POST /api/v1/sales/<SalesDocument>/<id>/cancel` (`sales.operate`)

## Tests

`modules/sales/tests/test_services.py`
