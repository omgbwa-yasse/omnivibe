from omni.vertical import VResource

from . import services as s
from .models import (AllocationKey, Assembly, Budget, BudgetLine, CallShare, Condominium, Expense, FundCall,
                     KeyShare, Lot, Resolution, Vote, Works)
from .workflows import assembly_flow, budget_flow, call_flow, works_flow

M = "condominium"
R = []


def res(model, endpoint, label, fields, writable, filters, **kw):
    R.append(VResource(model=model, endpoint=f"{M}/{endpoint}", module=M, label=label,
                       fields=["id", "entity_id", *fields], writable=writable, filters=set(filters), **kw))


res(Condominium, "condominiums", "Copropriétés", ["code", "name", "address", "registration", "works_fund_rate"],
    ["code", "name", "address", "registration", "works_fund_rate"], ["code"], ordering="code",
    actions={"balances": lambda c, a, d: {"owners": [{**r, "called": str(r["called"]), "unpaid": str(r["unpaid"])}
                                                     for r in s.owner_balances(condominium_id=c.pk)]}})
res(Lot, "lots", "Lots", ["condominium_id", "number", "kind", "floor", "owner_id", "shares"],
    ["condominium_id", "number", "kind", "floor", "owner_id", "shares"], ["condominium_id", "owner_id", "kind"],
    ordering="number")
res(AllocationKey, "keys", "Clés de répartition", ["condominium_id", "code", "name", "is_general"],
    ["condominium_id", "code", "name", "is_general"], ["condominium_id"])
res(KeyShare, "key-shares", "Tantièmes par clé", ["key_id", "lot_id", "shares"], ["key_id", "lot_id", "shares"],
    ["key_id", "lot_id"])
res(Budget, "budgets", "Budgets prévisionnels", ["condominium_id", "year", "total", "status"],
    ["condominium_id", "year"], ["condominium_id", "year", "status"], workflow=budget_flow,
    actions={"regularisation": s.regularisation})
res(BudgetLine, "budget-lines", "Lignes de budget", ["budget_id", "key_id", "label", "amount"],
    ["budget_id", "key_id", "label", "amount"], ["budget_id"])
res(FundCall, "calls", "Appels de fonds", ["number", "condominium_id", "kind", "budget_id", "fraction", "key_id",
                                           "amount", "label", "due_date", "total", "status"],
    ["condominium_id", "kind", "budget_id", "fraction", "key_id", "amount", "label", "due_date"],
    ["condominium_id", "status", "kind", "due_date"], workflow=call_flow)
res(CallShare, "call-shares", "Quotes-parts appelées", ["call_id", "lot_id", "owner_id", "amount", "invoice_id"], [],
    ["call_id", "lot_id", "owner_id"])
res(Expense, "expenses", "Dépenses", ["condominium_id", "budget_id", "key_id", "supplier_id", "date", "label",
                                      "amount", "account", "entry_ref"],
    ["condominium_id", "budget_id", "key_id", "supplier_id", "date", "label", "amount", "account"],
    ["condominium_id", "budget_id", "key_id", "date"], validate=s.record_expense, actions={"post": s.post_expense})
res(Assembly, "assemblies", "Assemblées générales", ["condominium_id", "kind", "date", "place", "convened_on",
                                                     "present_shares", "minutes", "status"],
    ["condominium_id", "kind", "date", "place", "minutes"], ["condominium_id", "status", "date"],
    workflow=assembly_flow)
res(Resolution, "resolutions", "Résolutions", ["assembly_id", "order", "title", "text", "majority", "shares_for",
                                                "shares_against", "shares_abstain", "result"],
    ["assembly_id", "order", "title", "text", "majority"], ["assembly_id", "result"],
    actions={"votes": s.cast_votes}, action_perms=("record_vote",))
res(Vote, "votes", "Votes", ["resolution_id", "lot_id", "choice", "proxy_id"], [], ["resolution_id", "lot_id"])
res(Works, "works", "Travaux", ["condominium_id", "title", "resolution_id", "contractor_id", "budget_amount",
                                "status", "status_reason"],
    ["condominium_id", "title", "resolution_id", "contractor_id", "budget_amount"], ["condominium_id", "status"],
    workflow=works_flow)

urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/condominium)

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("condominium", "calls", "expenses", "assemblies")
