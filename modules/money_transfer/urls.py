from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.vertical import REGISTRY, VResource

from . import services as s
from .models import (Agent, CommissionLine, CommissionStatement, Corridor, Correspondent, Currency, Exchange,
                     ExchangeRate, FeeBand, Float, FloatMovement, FloatRequest, IdDocumentType, PayoutAttempt,
                     SavedReceiver, Settlement, TillCount, Transfer, TransferAmendment, TransferPurpose)
from .workflows import (agent_flow, amendment_flow, count_flow, exchange_flow, request_flow, settlement_flow,
                        statement_flow, transfer_flow)

M = "money_transfer"
B = ["id", "entity_id"]
REF = ["code", "name", "order", "is_active"]
AG = ["code", "name", "country", "city", "kind", "parent_id", "license_number", "contract_start", "contract_end",
      "contact_person", "phone", "commission_share", "daily_send_limit", "can_send", "can_pay", "can_exchange"]
CO = ["code", "from_country", "to_country", "send_currency", "receive_currency", "correspondent_id",
      "max_per_transfer", "max_per_day", "max_per_month", "payout_methods", "is_active"]
TW = ["corridor_id", "send_agent_id", "sender_id", "sender_id_type_id", "sender_id_number", "receiver_name",
      "receiver_phone", "receiver_country", "receiver_relation", "payout_method", "payout_account",
      "purpose_type_id", "purpose", "funds_origin", "amount"]
EX = ["agent_id", "customer_id", "side", "foreign_currency", "foreign_amount", "id_document_type_id",
      "id_document_number", "purpose"]


def res(model, slug, label, group, fields, writable=(), **kw):
    return VResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, group=group, fields=[*B, *fields],
                     writable=list(writable), **kw)


R = [
    res(Transfer, "transfers", "Transferts", "Transferts",
        ["number", *TW, "fee", "rate", "payout_amount", "refunded", "pay_agent_id", "receiver_id_number",
         "aml_alerts", "payment_number", "sent_at", "expires_on", "paid_at", "blocked", "settlement_id", "status",
         "status_reason"], TW, workflow=transfer_flow, validate=s.validate_transfer,
        numbering={"setting": "numbering.transfer_pattern", "name": "transfer"},
        filters={"status", "sender_id", "corridor_id", "number", "send_agent_id", "pay_agent_id", "blocked"},
        actions={"quote": s.quote, "send": s.send, "pay_out": s.pay_out, "mark_paid_abroad": s.mark_paid_abroad,
                 "unblock": s.unblock, "refund_expired": s.refund_expired}, action_perms=("pay_transfer",)),
    res(TransferAmendment, "amendments", "Modifications du bénéficiaire", "Transferts",
        ["transfer_id", "new_receiver_name", "new_receiver_phone", "old_receiver_name", "reason", "fee", "status",
         "status_reason"], ["transfer_id", "new_receiver_name", "new_receiver_phone", "reason"],
        workflow=amendment_flow, validate=s.validate_amendment, filters={"transfer_id", "status"}),
    res(PayoutAttempt, "payout-attempts", "Tentatives de paiement", "Transferts",
        ["transfer_id", "agent_id", "success", "detail", "created_at"], filters={"transfer_id", "agent_id", "success"}),
    res(SavedReceiver, "saved-receivers", "Bénéficiaires habituels", "Transferts",
        ["sender_id", "name", "phone", "country", "relation"], ["sender_id", "name", "phone", "country", "relation"],
        filters={"sender_id"}),
    res(Exchange, "exchanges", "Opérations de change", "Change",
        ["number", *EX, "rate", "local_amount", "margin", "status", "status_reason"], EX, workflow=exchange_flow,
        validate=s.validate_exchange, filters={"agent_id", "side", "foreign_currency", "status"}),
    res(ExchangeRate, "rates", "Cours", "Change",
        ["base", "quote", "mid", "buy_margin", "sell_margin", "valid_from", "published_by_id"],
        ["base", "quote", "mid", "buy_margin", "sell_margin", "valid_from"], validate=s.validate_rate,
        filters={"base", "quote"}, actions={"publish": s.publish_rate}, action_perms=("publish_rate",)),
    res(Float, "floats", "Fonds de caisse", "Liquidité", ["agent_id", "currency", "balance", "low_alert", "high_alert"],
        ["agent_id", "currency", "low_alert", "high_alert"], filters={"agent_id", "currency"},
        actions={"positions": lambda f, actor, data: s.run_report("R02", entity_id=f.entity_id, actor=actor)},
        action_perms=("view_reports",)),
    res(FloatMovement, "float-movements", "Mouvements de caisse", "Liquidité",
        ["float_id", "kind", "amount", "balance_after", "reference", "created_at"], filters={"float_id", "kind"}),
    res(FloatRequest, "float-requests", "Approvisionnements", "Liquidité",
        ["agent_id", "currency", "direction", "amount", "reason", "status", "status_reason", "approved_by_id"],
        ["agent_id", "currency", "direction", "amount", "reason"], workflow=request_flow, validate=s.validate_request,
        filters={"agent_id", "status", "direction"}),
    res(TillCount, "till-counts", "Arrêtés de caisse", "Liquidité",
        ["agent_id", "currency", "date", "expected", "counted", "difference", "note", "status"],
        ["agent_id", "currency", "date", "counted", "note"], workflow=count_flow, validate=s.validate_count,
        filters={"agent_id", "currency", "status", "date"}),
    res(CommissionStatement, "commission-statements", "Relevés de commissions", "Commissions et règlements",
        ["agent_id", "start", "end", "transfers", "exchanges", "total", "status", "status_reason"],
        ["agent_id", "start", "end"], workflow=statement_flow, validate=s.validate_statement,
        filters={"agent_id", "status"}, actions={"compute": s.compute_statement}, action_perms=("manage_commissions",)),
    res(CommissionLine, "commission-lines", "Lignes de commission", "Commissions et règlements",
        ["statement_id", "transfer_id", "exchange_id", "role", "base", "amount"], filters={"statement_id", "role"}),
    res(Settlement, "settlements", "Règlements correspondants", "Commissions et règlements",
        ["correspondent_id", "start", "end", "count", "principal", "fee_due", "net", "reference", "status"],
        ["correspondent_id", "start", "end"], workflow=settlement_flow, validate=s.validate_settlement,
        filters={"correspondent_id", "status"}, actions={"compute": s.compute_settlement}),
    res(Agent, "agents", "Points de service", "Réseau", [*AG, "is_active", "status", "status_reason"], AG,
        workflow=agent_flow, validate=s.validate_agent, filters={"country", "kind", "status", "parent_id"}),
    res(Correspondent, "correspondents", "Correspondants", "Réseau",
        [*REF, "country", "settlement_currency", "settlement_account", "fee_share"],
        [*REF, "country", "settlement_currency", "settlement_account", "fee_share"], filters={"country", "is_active"}),
    res(Corridor, "corridors", "Corridors", "Paramétrage", CO, CO, filters={"to_country", "is_active",
                                                                           "correspondent_id"}),
    res(FeeBand, "fee-bands", "Grille de frais", "Paramétrage", ["corridor_id", "up_to", "fixed", "percent"],
        ["corridor_id", "up_to", "fixed", "percent"], filters={"corridor_id"}),
    res(Currency, "currencies", "Devises", "Paramétrage", [*REF, "for_exchange", "min_amount", "max_amount"],
        [*REF, "for_exchange", "min_amount", "max_amount"], filters={"is_active", "for_exchange"}),
    res(TransferPurpose, "purposes", "Motifs d'envoi", "Paramétrage", [*REF, "requires_proof"],
        [*REF, "requires_proof"], filters={"is_active"}),
    res(IdDocumentType, "id-documents", "Pièces d'identité", "Paramétrage", [*REF, "validity_years"],
        [*REF, "validity_years"], filters={"is_active"}),
]
REGISTRY[M].sort(key=lambda r: [x.endpoint for x in R].index(r.endpoint))


@csrf_exempt
def report_view(request, code: str):
    """GET /money_transfer/reports/<r01…r08>?entity=…&start_on=…&end_on=…"""
    from omni.api import _auth
    from omni.vertical import _error
    if denied := _auth(request):
        return denied
    try:
        entity_id = int(request.GET.get("entity") or request.headers.get("X-Omni-Entity") or 0)
        data = s.run_report(code.upper(), entity_id=entity_id, actor=request.user, data=request.GET.dict())
    except Exception as exc:  # noqa: BLE001 — rights and rule errors become 403 / 422
        return _error(exc)
    return JsonResponse({"code": code.upper(), "result": data}, json_dumps_params={"default": str})


urlpatterns = [u for r in R for u in r.urls()] + [path(f"{M}/reports/<slug:code>", report_view)]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/money_transfer)

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("money_transfer", "transfers", "exchanges", "floats", create="transfers")
