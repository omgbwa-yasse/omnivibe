"""Import from Sage (100 / Comptabilité / Gestion commerciale), through the import assistant of module 123.

Four import types are added to the assistant, whose columns recognise the headers of Sage exports (CG_Num,
CT_Intitule, AR_Design, JO_Num, EC_Montant…, or their French labels). Every row goes through the native
services: the accounts and entries through accounting, the third parties through the contacts importer, the
items through the products importer — same rights, same checks, same audit as a manual entry.

RG01 — an account already present is kept as it is (counted « déjà présent »), never overwritten.
RG02 — the kind of a new account comes from its class (SYSCOHADA / PCG numbering).
RG03 — the lines of one piece (journal + piece number + date) make one entry, written when balanced; a piece
left unbalanced is refused as a whole.
RG04 — the entries are kept as drafts unless P01 asks to post them.
RG05 — Sage third-party type 0 = customer, 1 = supplier, others = other: kept as a tag on the contact.
RG06 — amounts « EC_Montant » + « EC_Sens » (0 debit, 1 credit) or separate Débit / Crédit columns are both read.
"""
from __future__ import annotations

from django.utils.translation import gettext_lazy as _l

from omni import imports_ledger as L
from omni.core.settings import get_setting
from omni.imports import Column, Importer, parse_date

SOURCE = "import_sage"
TYPES = {"0": "client", "1": "fournisseur", "2": "salarié", "3": "autre"}


def account_row(*, actor, entity_id: int, row: dict, context: dict) -> str:
    return L.create_account(actor=actor, entity_id=entity_id, code=row.get("code", ""), name=row.get("name", ""))


def third_party_row(*, actor, entity_id: int, row: dict, context: dict) -> str:
    from modules.contacts.importer import IMPORTER as CONTACTS
    tag = TYPES.get(row.get("type", "").strip(), row.get("type", "").strip().lower())
    tags = ",".join(x for x in ("sage", tag, f"sage:{row.get('code', '').strip()}") if x)
    native = {"kind": "organisation", "name": row.get("name", ""), "email": row.get("email", ""),
              "phone": row.get("phone", ""), "address": row.get("address", ""), "city": row.get("city", ""),
              "country": row.get("country", ""), "tags": tags}
    return CONTACTS.create(actor=actor, entity_id=entity_id, row={k: v for k, v in native.items() if v},
                           context=context)


def item_row(*, actor, entity_id: int, row: dict, context: dict) -> str:
    from modules.products.importer import IMPORTER as PRODUCTS
    native = {"code": row.get("code", ""), "name": row.get("name", ""), "sale_price": row.get("sale_price", ""),
              "purchase_price": row.get("purchase_price", ""), "barcode": row.get("barcode", ""),
              "kind": "service" if row.get("type", "").strip() in {"1", "service"} else "product"}
    return PRODUCTS.create(actor=actor, entity_id=entity_id, row={k: v for k, v in native.items() if v},
                           context=context)


def entry_row(*, actor, entity_id: int, row: dict, context: dict) -> str:
    debit, credit = L.amount(row.get("debit", ""), "debit"), L.amount(row.get("credit", ""), "credit")
    if row.get("amount"):
        value = L.amount(row["amount"], "amount")
        debit, credit = (L.ZERO, value) if row.get("direction", "0").strip() in {"1", "C", "c", "crédit"} \
            else (value, L.ZERO)
    return L.add_line(actor=actor, entity_id=entity_id, context=context, journal=row.get("journal", "").strip(),
                      date=parse_date(row.get("date", ""), field_name="date"), ref=row.get("piece", "").strip(),
                      account=row.get("account", "").strip(), label=row.get("label", ""), debit=debit,
                      credit=credit, partner=row.get("partner", "").strip(), source=SOURCE,
                      post=bool(get_setting("import_sage", "post_entries", entity=entity_id)))


IMPORTERS = [
    Importer(code="sage_accounts", module="import_sage", label=_l("Sage — plan comptable"),
             permission="accounting.admin", create=account_row,
             help=_l("Export « Plan comptable » de Sage. Les comptes déjà présents sont gardés."),
             fields=[Column("code", _l("N° compte"), required=True, aliases=("cg_num", "numero de compte", "compte")),
                     Column("name", _l("Intitulé"), required=True, aliases=("cg_intitule", "intitule", "libelle"))],
             example=[{"CG_Num": "411100", "CG_Intitule": "Clients Douala"}]),
    Importer(code="sage_third_parties", module="import_sage", label=_l("Sage — tiers"),
             permission="contacts.add_contact", create=third_party_row,
             help=_l("Export « Tiers » : clients, fournisseurs. Le type Sage devient une étiquette."),
             fields=[Column("code", _l("N° tiers"), aliases=("ct_num", "numero tiers", "code tiers")),
                     Column("name", _l("Intitulé"), required=True, aliases=("ct_intitule", "intitule", "raison sociale")),
                     Column("type", _l("Type"), aliases=("ct_type", "type tiers")),
                     Column("email", _l("E-mail"), aliases=("ct_email", "email", "courriel")),
                     Column("phone", _l("Téléphone"), aliases=("ct_telephone", "telephone")),
                     Column("address", _l("Adresse"), aliases=("ct_adresse", "adresse")),
                     Column("city", _l("Ville"), aliases=("ct_ville", "ville")),
                     Column("country", _l("Pays"), aliases=("ct_pays", "pays"))],
             example=[{"CT_Num": "CLI001", "CT_Intitule": "SOCIETE ALPHA", "CT_Type": "0", "CT_Ville": "Douala"}]),
    Importer(code="sage_items", module="import_sage", label=_l("Sage — articles"),
             permission="products.add_product", create=item_row,
             fields=[Column("code", _l("Référence"), aliases=("ar_ref", "reference")),
                     Column("name", _l("Désignation"), required=True, aliases=("ar_design", "designation")),
                     Column("type", _l("Type"), aliases=("ar_type",)),
                     Column("sale_price", _l("Prix de vente"), aliases=("ar_prixven", "prix de vente")),
                     Column("purchase_price", _l("Prix d'achat"), aliases=("ar_prixach", "prix d achat")),
                     Column("barcode", _l("Code-barres"), aliases=("ar_codebarre", "code barre"))],
             example=[{"AR_Ref": "PAP-A4", "AR_Design": "Ramette A4", "AR_PrixVen": "3500"}]),
    Importer(code="sage_entries", module="import_sage", label=_l("Sage — écritures"),
             permission="accounting.enter_entries", create=entry_row,
             help=_l("Export des écritures, une ligne par ligne d'écriture, triées par pièce."),
             fields=[Column("journal", _l("Code journal"), required=True, aliases=("jo_num", "journal")),
                     Column("date", _l("Date"), required=True, aliases=("ec_date", "date d ecriture")),
                     Column("piece", _l("N° pièce"), aliases=("ec_piece", "piece", "numero de piece")),
                     Column("account", _l("N° compte"), required=True, aliases=("cg_num", "compte general")),
                     Column("partner", _l("N° tiers"), aliases=("ct_num", "compte tiers")),
                     Column("label", _l("Libellé"), aliases=("ec_intitule", "libelle", "intitule")),
                     Column("debit", _l("Débit"), aliases=("debit",)),
                     Column("credit", _l("Crédit"), aliases=("credit",)),
                     Column("amount", _l("Montant"), aliases=("ec_montant", "montant")),
                     Column("direction", _l("Sens"), aliases=("ec_sens", "sens"))],
             example=[{"JO_Num": "VTE", "EC_Date": "02/01/2026", "EC_Piece": "FA001", "CG_Num": "411100",
                       "EC_Intitule": "Facture Alpha", "EC_Montant": "119250", "EC_Sens": "0"}]),
]


def register() -> None:
    from omni.imports import register as add
    for importer in IMPORTERS:
        add(importer)
