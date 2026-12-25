"""API of module 124: customer portal, operator, provider notifications."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from omni.core.models import Organisation
from omni.core.permissions import accessible_entities

from . import services as svc
from .gateways import SignatureError, all_classes
from .models import BillableItem, BillingAccount, GatewayAccount, Invoice, Payment, Plan, Price


def _org(request) -> Organisation:
    raw = request.query_params.get("organisation") or request.data.get("organisation")
    orgs = Organisation.objects.filter(entities__in=accessible_entities(request.user)).distinct()
    org = orgs.filter(pk=raw).first() if raw else orgs.first()
    if org is None:
        from rest_framework.exceptions import NotFound
        raise NotFound()
    return org


def _invoice(i: Invoice) -> dict:
    return {"id": str(i.pk), "number": i.number, "status": i.status, "currency": i.currency, "total": str(i.total),
            "subtotal": str(i.subtotal), "discount": str(i.discount), "tax": str(i.tax), "tax_rate": str(i.tax_rate),
            "issued_on": i.issued_on, "due_on": i.due_on, "period_start": i.period_start, "period_end": i.period_end,
            "paid_at": i.paid_at, "dunning_level": i.dunning_level,
            "lines": [{"description": line.description, "quantity": str(line.quantity.normalize()),
                       "unit_price": str(line.unit_price), "amount": str(line.amount)} for line in i.lines.all()]}


def _payment(p: Payment) -> dict:
    return {"id": str(p.pk), "status": p.status, "amount": str(p.amount), "currency": p.currency,
            "gateway": p.gateway.gateway, "checkout_url": p.checkout_url, "instructions": p.instructions,
            "error": p.error, "invoice": p.invoice.number}


@api_view(["GET", "POST"])
def account(request):
    """Customer portal: account, subscription, offers with prices, invoices, payment methods offered."""
    org = _org(request)
    if not svc.can_manage(request.user, org):
        return Response({"message": "Forbidden"}, status=403)
    if request.method == "POST":
        d = request.data
        svc.open_account(actor=request.user, organisation=org, legal_name=str(d.get("legal_name", "")),
                         country=str(d.get("country", "")), currency=str(d.get("currency", "")),
                         email=str(d.get("email", "")), tax_id=str(d.get("tax_id", "")),
                         address=str(d.get("address", "")))
    return Response(_portal(org))


def _portal(org: Organisation) -> dict:
    acc = BillingAccount.objects.filter(organisation=org).first()
    if acc is None:
        return {"organisation": {"id": org.pk, "name": org.name}, "account": None}
    sub = svc.current_subscription(acc)
    plans = []
    for p in Plan.objects.filter(is_active=True):
        item = BillableItem.objects.filter(code=f"seat-{p.code}").first()
        prices = {per: svc.price_for(item, acc, per, p) for per in ("month", "year")} if item else {}
        plans.append({"code": p.code, "name": p.name, "on_quote": p.on_quote, "trial_days": p.trial_days,
                      "prices": {k: str(v.amount) for k, v in prices.items() if v}})
    return {
        "organisation": {"id": org.pk, "name": org.name},
        "account": {"legal_name": acc.legal_name, "country": acc.country, "currency": acc.currency,
                    "email": acc.email, "tax_id": acc.tax_id, "address": acc.address},
        "subscription": sub and {"id": sub.pk, "plan": sub.plan.code, "plan_name": sub.plan.name, "status": sub.status,
                                 "seats": sub.seats, "period": sub.period, "trial_ends_at": sub.trial_ends_at,
                                 "current_period_end": sub.current_period_end,
                                 "cancel_at_period_end": sub.cancel_at_period_end},
        "plans": plans,
        "invoices": [_invoice(i) for i in acc.invoices.prefetch_related("lines")[:50]],
        "gateways": [{"id": g.pk, "gateway": g.gateway, "name": g.name} for g in svc.available_gateways(acc)]}


@api_view(["POST"])
def subscription(request):
    """A02 subscribe / A03 change offer or seats / A05 cancel."""
    org = _org(request)
    acc = get_object_or_404(BillingAccount, organisation=org)
    d = request.data
    action = str(d.get("action", "subscribe"))
    sub = svc.current_subscription(acc)
    if action == "subscribe":
        svc.subscribe(actor=request.user, account=acc, plan_code=str(d.get("plan", "")),
                      period=str(d.get("period", "month")), seats=int(d.get("seats", 1)),
                      coupon_code=str(d.get("coupon", "")))
    elif sub is None:
        return Response({"message": "No subscription"}, status=404)
    elif action == "change":
        svc.change_plan(actor=request.user, subscription=sub, plan_code=d.get("plan") or None,
                        seats=int(d["seats"]) if d.get("seats") else None)
    elif action == "cancel":
        svc.cancel(actor=request.user, subscription=sub)
    return Response(_portal(org))


@api_view(["POST"])
def pay(request, pk: str):
    """A09 — start a payment of an invoice with an offered provider."""
    invoice = get_object_or_404(Invoice, pk=pk)
    payment = svc.start_payment(actor=request.user, invoice=invoice,
                                gateway_account_id=int(request.data.get("gateway", 0)))
    if payment.status == Payment.Status.FAILED:
        return Response({"message": payment.error, "payment": _payment(payment)}, status=422)
    return Response(_payment(payment), status=201)


@api_view(["POST"])
def payment_return(request, pk: str):
    """A09b — back from the provider: server-side check."""
    payment = get_object_or_404(Payment, pk=pk)
    return Response(_payment(svc.confirm_return(actor=request.user, payment=payment,
                                                params={k: str(v) for k, v in request.data.items()})))


@api_view(["GET"])
def invoice_pdf(request, pk: str):
    invoice = get_object_or_404(Invoice, pk=pk)
    svc.ensure_manage(request.user, invoice.account)
    response = HttpResponse(svc.render_invoice_pdf(invoice), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{invoice.number}.pdf"'
    response["X-Content-Type-Options"] = "nosniff"
    return response


@csrf_exempt
@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def webhook(request, gateway: str):
    """A10 — provider notification (no session: authenticity proven by the signature or a server check)."""
    headers = {k.lower(): v for k, v in request.headers.items()}
    try:
        handled = svc.handle_notification(gateway=gateway, headers=headers, body=request.body)
    except SignatureError:
        return Response({"message": "invalid signature"}, status=400)
    return Response({"handled": handled})


# ---- operator -----------------------------------------------------------------------------------

@api_view(["GET", "POST"])
def operator_gateways(request):
    svc.ensure_operator(request.user)
    if request.method == "POST":
        d = request.data
        existing = GatewayAccount.objects.filter(pk=d.get("id")).first() if d.get("id") else None
        svc.save_gateway(actor=request.user, gateway=str(d.get("gateway", "")), name=str(d.get("name", "")),
                         secrets=d.get("secrets") if d.get("secrets") is not None else None,
                         options=d.get("options") or {}, test_mode=bool(d.get("test_mode", True)),
                         countries=d.get("countries") or [], currencies=d.get("currencies") or [],
                         priority=int(d.get("priority", 10)), is_active=bool(d.get("is_active")), account=existing)
    return Response({
        "available": [{"code": c.code, "label": c.label, "credentials": list(c.credentials)} for c in all_classes()],
        "accounts": [{"id": g.pk, "gateway": g.gateway, "name": g.name, "is_active": g.is_active,
                      "test_mode": g.test_mode, "countries": g.countries, "currencies": g.currencies,
                      "priority": g.priority, "has_secrets": bool(g.secret_encrypted), "options": g.options}
                     for g in GatewayAccount.objects.all()]})


@api_view(["POST"])
def operator_gateway_test(request, pk: int):
    error = svc.test_gateway(actor=request.user, account=get_object_or_404(GatewayAccount, pk=pk))
    return Response({"ok": not error, "error": error})


@api_view(["GET"])
def operator_overview(request):
    svc.ensure_operator(request.user)
    accounts = BillingAccount.objects.select_related("organisation").prefetch_related("subscriptions")
    return Response({
        "accounts": [{"id": a.pk, "name": a.legal_name, "country": a.country, "currency": a.currency,
                      "subscription": (lambda s: s and {"plan": s.plan.code, "status": s.status, "seats": s.seats})(
                          svc.current_subscription(a))} for a in accounts],
        "open_invoices": [_invoice(i) | {"account": i.account.legal_name}
                          for i in Invoice.objects.filter(status=Invoice.Status.OPEN).select_related("account")[:100]],
        "prices": [{"item": p.item.code, "plan": p.plan.code if p.plan else None, "country": p.country,
                    "currency": p.currency, "period": p.period, "amount": str(p.amount),
                    "included": str(p.included_quantity)} for p in Price.objects.select_related("item", "plan")]})


@api_view(["POST"])
def operator_action(request):
    """Operator actions: run the nightly billing, record a transfer, refund, credit note, install defaults."""
    svc.ensure_operator(request.user)
    d = request.data
    action = str(d.get("action", ""))
    if action == "run":
        return Response({"renewed": svc.renew_due(), **svc.dunning_run()})
    if action == "defaults":
        return Response(svc.install_defaults())
    try:
        amount = Decimal(str(d.get("amount", "0")))
    except InvalidOperation:
        amount = Decimal("0")
    if action == "transfer":
        p = svc.record_transfer(actor=request.user, invoice=get_object_or_404(Invoice, pk=d.get("invoice")),
                                reference=str(d.get("reference", "")))
        return Response(_payment(p))
    if action == "refund":
        note = svc.refund(actor=request.user, payment=get_object_or_404(Payment, pk=d.get("payment")), amount=amount,
                          reason=str(d.get("reason", "")))
        return Response({"credit_note": note.number})
    if action == "credit":
        note = svc.credit_note(actor=request.user, invoice=get_object_or_404(Invoice, pk=d.get("invoice")),
                               amount=amount, reason=str(d.get("reason", "")))
        return Response({"credit_note": note.number})
    return Response({"message": "Unknown action"}, status=400)
