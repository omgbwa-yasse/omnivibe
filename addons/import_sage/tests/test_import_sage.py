import pytest

from modules.accounting.models import Account, JournalEntry
from modules.accounting.tests.conftest import books  # noqa: F401
from modules.contacts.models import Contact
from modules.data_import import services as di
from omni.testing import PositionFactory, UnitFactory, holder


def _run(user, entity, code, csv):
    job = di.analyse(actor=user, entity_id=entity.pk, importer_code=code, file_name="x.csv", raw=csv.encode())
    return di.run(actor=user, job=job, mapping=job.mapping, dry_run=False)


def test_accounts_mapping_and_kind(books):  # noqa: F811
    res = _run(books.chief, books.entity, "sage_accounts", "CG_Num;CG_Intitule\n411900;Clients export\n658900;Charges diverses\n")
    assert res["created"] == 2
    assert Account.objects.get(ledger=books.ledger, code="411900").kind == "asset"
    assert Account.objects.get(ledger=books.ledger, code="658900").kind == "expense"
    again = _run(books.chief, books.entity, "sage_accounts", "CG_Num;CG_Intitule\n411900;Autre nom\n")
    assert again["sample"] == ["411900 (déjà présent)"]


def test_entries_by_piece_and_unbalanced_refused(books):  # noqa: F811
    csv = ("JO_Num;EC_Date;EC_Piece;CG_Num;CT_Num;EC_Intitule;EC_Montant;EC_Sens\n"
           "VE;10/03/2026;FA1;411;CLI1;Facture;1000;0\n"
           "VE;10/03/2026;FA1;701;;Facture;1000;1\n"
           "VE;11/03/2026;FA2;411;CLI1;Facture;500;0\n"
           "VE;12/03/2026;FA3;411;CLI1;Facture;300;0\n"
           "VE;12/03/2026;FA3;701;;Facture;300;1\n")
    res = _run(books.chief, books.entity, "sage_entries", csv)
    entries = JournalEntry.objects.filter(ledger=books.ledger, source="import_sage")
    assert entries.count() == 2 and all(e.state == "draft" for e in entries)
    assert res["failed"] == 1 and "FA2" in res["errors"][0]["messages"][0]


@pytest.mark.django_db
def test_third_parties_through_contacts():
    unit = UnitFactory()
    user = holder(PositionFactory(unit=unit), "contacts.add_contact")
    res = _run(user, unit.entity, "sage_third_parties", "CT_Num;CT_Intitule;CT_Type;CT_Ville\nF01;Imprimerie Beta;1;Douala\n")
    assert res["created"] == 1
    c = Contact.objects.get(name="Imprimerie Beta")
    assert "fournisseur" in c.tags and "sage:F01" in c.tags and c.kind == "company"
