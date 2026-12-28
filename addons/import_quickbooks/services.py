"""Import from QuickBooks (Online and Desktop exports, CSV or Excel), through the import assistant of module 123.

Four import types are added to the assistant, whose columns recognise the headers of QuickBooks reports
(« Account List », « Customer Contact List », « Vendor Contact List », « Product/Service List », « Journal »).
Every row goes through the native services, as for a manual entry.

RG01 — QuickBooks account types (Bank, Accounts Receivable, Income, Expense…) give the kind of the account;
an account must have a number (set « Enable account numbers » in QuickBooks before the export).
RG02 — an account already present is kept; a journal line may name its account « 4111 Clients » or by its number.
RG03 — the lines of one transaction (type + number + date) make one entry, written when balanced.
RG04 — the entries are kept as drafts unless P01 asks to post them.
RG05 — customers and vendors are tagged « client » / « fournisseur » on the contact.
"""
from __future__ import annotations

import re

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _l

from omni import imports_ledger as L
from omni.core.settings import get_setting
from omni.imports import Column, Importer, normalize, parse_date

SOURCE = "import_quickbooks"
TYPES = {
    "bank": ("asset", "bank"), "accountsreceivable": ("asset", "receivable"), "accountsreceivablear": ("asset", "receivable"),
    "othercurrentasset": ("asset", "other"), "fixedasset": ("asset", "other"), "otherasset": ("asset", "other"),
    "accountspayable": ("liability", "payable"), "accountspayableap": ("liability", "payable"),
    "creditcard": ("liability", "other"), "othercurrentliability": ("liability", "other"),
    "longtermliability": ("liability", "other"), "equity": ("equity", "other"), "income": ("income", "other"),
    "otherincome": ("income", "other"), "costofgoodssold": ("expense", "other"), "expense": ("expense", "other"),
    "otherexpense": ("expense", "other"),
}
NUMBER = re.compile(r"^\s*([0-9A-Za-z.]{2,20})\s+(.*)$")


def account_row(*, actor, entity_id: int, row: dict, context: dict) -> str:
    code, name = row.get("number", "").strip(), row.get("name", "").strip()
    if not code and (m := NUMBER.match(name)) and any(ch.isdigit() for ch in m.group(1)):
        code, name = m.group(1), m.group(2)
    if not code:
        raise ValidationError({"number": ["Compte sans numéro : activez les numéros de compte dans QuickBooks."]})
    kind, nature = TYPES.get(normalize(row.get("type", "")), ("", ""))
    return L.create_account(actor=actor, entity_id=entity_id, code=code, name=name, kind=kind, nature=nature)


def _party(tag: str):
    def create(*, actor, entity_id: int, row: dict, context: dict) -> str:
        from modules.contacts.importer import IMPORTER as CONTACTS
        native = {"kind": "organisation", "name": row.get("name", ""), "email": row.get("email", ""),
                  "phone": row.get("phone", ""), "address": row.get("address", ""), "city": row.get("city", ""),
                  "tags": f"quickbooks,{tag}"}
        return CONTACTS.create(actor=actor, entity_id=entity_id, row={k: v for k, v in native.items() if v},
                               context=context)
    return create


def item_row(*, actor, entity_id: int, row: dict, context: dict) -> str:
    from modules.products.importer import IMPORTER as PRODUCTS
    native = {"code": row.get("code", ""), "name": row.get("name", ""), "sale_price": row.get("sale_price", ""),
              "purchase_price": row.get("purchase_price", ""),
              "kind": "service" if normalize(row.get("type", "")) == "service" else "product"}
    return PRODUCTS.create(actor=actor, entity_id=entity_id, row={k: v for k, v in native.items() if v},
                           context=context)


def _account_code(entity_id: int, value: str, context: dict) -> str:
    value = value.strip()
    if (m := NUMBER.match(value)) and any(ch.isdigit() for ch in m.group(1)):
        return m.group(1)
    names = context.get("qb_accounts")
    if names is None:
        from modules.accounting.models import Account
        from modules.accounting.services import primary_ledger
        names = {normalize(a.name): a.code for a in Account.objects.filter(ledger=primary_ledger(entity_id))}
        context["qb_accounts"] = names
    found = names.get(normalize(value))
    if not found:
        raise ValidationError({"account": [f"Compte « {value} » introuvable : importez d'abord le plan comptable."]})
    return found


def entry_row(*, actor, entity_id: int, row: dict, context: dict) -> str:
    kind = normalize(row.get("type", "")) or "journal"
    journal = str(get_setting("import_quickbooks", "journal_code", entity=entity_id) or "QB")
    return L.add_line(actor=actor, entity_id=entity_id, context=context, journal=journal,
                      date=parse_date(row.get("date", ""), field_name="date"),
                      ref=f"{kind[:12]}-{row.get('number', '').strip()}".strip("-"),
                      account=_account_code(entity_id, row.get("account", ""), context),
                      label=row.get("label", "") or row.get("name", ""),
                      debit=L.amount(row.get("debit", ""), "debit"), credit=L.amount(row.get("credit", ""), "credit"),
                      partner=row.get("name", "").strip()[:60], source=SOURCE,
                      post=bool(get_setting("import_quickbooks", "post_entries", entity=entity_id)))


PARTY = [Column("name", _l("Name"), required=True, aliases=("customer", "vendor", "display name", "company", "client",
                                                            "fournisseur", "nom")),
         Column("email", _l("Email"), aliases=("email address", "e-mail", "courriel")),
         Column("phone", _l("Phone"), aliases=("phone numbers", "telephone", "mobile")),
         Column("address", _l("Address"), aliases=("billing address", "street", "adresse de facturation")),
         Column("city", _l("City"), aliases=("billing address city", "ville"))]

IMPORTERS = [
    Importer(code="quickbooks_accounts", module="import_quickbooks", label=_l("QuickBooks — comptes"),
             permission="accounting.admin", create=account_row,
             help=_l("Rapport « Account List ». Chaque compte doit avoir un numéro."),
             fields=[Column("number", _l("Account #"), aliases=("account number", "number", "numero", "num")),
                     Column("name", _l("Account"), required=True, aliases=("full name", "account name", "compte")),
                     Column("type", _l("Type"), aliases=("account type", "type de compte"))],
             example=[{"Account #": "521100", "Account": "Banque Afriland", "Type": "Bank"}]),
    Importer(code="quickbooks_customers", module="import_quickbooks", label=_l("QuickBooks — clients"),
             permission="contacts.add_contact", create=_party("client"), fields=PARTY,
             example=[{"Customer": "Société Alpha", "Email": "compta@alpha.cm"}]),
    Importer(code="quickbooks_vendors", module="import_quickbooks", label=_l("QuickBooks — fournisseurs"),
             permission="contacts.add_contact", create=_party("fournisseur"), fields=PARTY,
             example=[{"Vendor": "Imprimerie Beta"}]),
    Importer(code="quickbooks_items", module="import_quickbooks", label=_l("QuickBooks — produits et services"),
             permission="products.add_product", create=item_row,
             fields=[Column("name", _l("Product/Service"), required=True, aliases=("name", "item", "product service")),
                     Column("code", _l("SKU"), aliases=("sku", "reference")),
                     Column("type", _l("Type"), aliases=("item type",)),
                     Column("sale_price", _l("Sales price"), aliases=("price", "sales price rate", "rate")),
                     Column("purchase_price", _l("Cost"), aliases=("purchase cost", "cost"))],
             example=[{"Product/Service": "Conseil", "Type": "Service", "Sales Price": "50000"}]),
    Importer(code="quickbooks_journal", module="import_quickbooks", label=_l("QuickBooks — journal"),
             permission="accounting.enter_entries", create=entry_row,
             help=_l("Rapport « Journal » : une ligne par ligne d'écriture."),
             fields=[Column("date", _l("Date"), required=True, aliases=("transaction date",)),
                     Column("type", _l("Transaction type"), aliases=("transaction type", "type")),
                     Column("number", _l("Num"), aliases=("num", "no", "number", "ref")),
                     Column("name", _l("Name"), aliases=("name", "nom")),
                     Column("label", _l("Memo/Description"), aliases=("memo description", "memo", "description")),
                     Column("account", _l("Account"), required=True, aliases=("account", "split", "compte")),
                     Column("debit", _l("Debit"), aliases=("debit",)),
                     Column("credit", _l("Credit"), aliases=("credit",))],
             example=[{"Date": "02/01/2026", "Transaction Type": "Invoice", "Num": "1001", "Account": "411100",
                       "Debit": "100000"}]),
]


def register() -> None:
    from omni.imports import register as add
    for importer in IMPORTERS:
        add(importer)
