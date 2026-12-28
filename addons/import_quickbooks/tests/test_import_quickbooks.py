from modules.accounting.models import Account, JournalEntry
from modules.accounting.tests.conftest import books  # noqa: F401
from addons.import_sage.tests.test_import_sage import _run


def test_accounts_types_and_number_required(books):  # noqa: F811
    res = _run(books.chief, books.entity, "quickbooks_accounts",
               "Account #,Account,Type\n521900,Banque Test,Bank\n,Sans numéro,Expense\n")
    assert res["created"] == 1 and res["failed"] == 1
    a = Account.objects.get(ledger=books.ledger, code="521900")
    assert (a.kind, a.nature) == ("asset", "bank")


def test_journal_account_by_name_or_number(books):  # noqa: F811
    name = Account.objects.get(ledger=books.ledger, code="701").name
    csv = ("Date,Transaction Type,Num,Name,Memo/Description,Account,Debit,Credit\n"
           f"10/03/2026,Invoice,1001,Alpha,Vente,411 Clients,\"1,500.00\",\n"
           f"10/03/2026,Invoice,1001,Alpha,Vente,{name},,1500\n")
    res = _run(books.chief, books.entity, "quickbooks_journal", csv)
    assert res["created"] == 2, res["errors"]
    e = JournalEntry.objects.get(source="import_quickbooks")
    assert e.journal.code == "QB" and e.reference == "invoice-1001"
