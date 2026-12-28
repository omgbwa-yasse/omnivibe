import json

from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.vertical import VResource, _error, side_menu

from . import services as s
from .models import CustomerCredit, Packaging, Preorder, SupplierReturn
from .workflows import preorder_flow, return_flow

M = "sales_retail"
R = []


def res(**kw):
    kw.setdefault("filters", set())
    R.append(VResource(module=M, **kw))


res(
    model=Packaging,
    endpoint=f"{M}/packagings",
    label="Conditionnements",
    group="Catalogue",
    validate=s.validate_packaging,
    fields=["id", "entity_id", "product_id", "name", "units", "sale_price", "barcode", "is_active"],
    writable=["product_id", "name", "units", "sale_price", "barcode", "is_active"],
    filters={"barcode"},
)
res(
    model=CustomerCredit,
    endpoint=f"{M}/credits",
    label="Crédit clients",
    group="Clients",
    fields=["id", "entity_id", "customer_id", "limit", "days", "blocked", "notes"],
    writable=["customer_id", "limit", "days", "blocked", "notes"],
    actions={"situation": s.credit_situation},
)
res(
    model=Preorder,
    endpoint=f"{M}/preorders",
    label="Précommandes",
    group="Clients",
    workflow=preorder_flow,
    validate=s.validate_preorder,
    fields=[
        "id",
        "entity_id",
        "number",
        "customer_id",
        "product_id",
        "quantity",
        "unit_price",
        "deposit",
        "expected_on",
        "invoice_id",
        "status",
        "status_reason",
    ],
    writable=["customer_id", "product_id", "quantity", "unit_price", "deposit", "expected_on"],
    filters={"number"},
)
res(
    model=SupplierReturn,
    endpoint=f"{M}/supplier-returns",
    label="Retours fournisseurs",
    group="Fournisseurs",
    workflow=return_flow,
    validate=s.validate_return,
    fields=[
        "id",
        "entity_id",
        "number",
        "supplier_id",
        "product_id",
        "quantity",
        "unit_cost",
        "reason",
        "credit_reference",
        "status",
        "status_reason",
    ],
    writable=["supplier_id", "product_id", "quantity", "unit_cost", "reason", "credit_reference"],
    filters={"number", "reason"},
)


@csrf_exempt
def sale(request):
    """POST /api/v1/sales_retail/sale {entity_id, customer_id?, paid?, method?, items: [{code, quantity}]}"""
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "POST only"}, status=405)
    from omni.core.models import Entity
    from omni.core.permissions import accessible_entities

    try:
        body = json.loads(request.body or b"{}")
        entity = accessible_entities(request.user).get(pk=int(body["entity_id"]))
        customer = None
        if body.get("customer_id"):
            from modules.contacts.models import Contact

            customer = Contact.objects.get(pk=body["customer_id"], entity=entity)
        inv = s.quick_sale(
            actor=request.user,
            entity=entity,
            customer=customer,
            items=body.get("items", []),
            paid=body.get("paid"),
            method=body.get("method", "cash"),
        )
        return JsonResponse(
            {"invoice_id": inv.pk, "number": inv.number, "total": str(inv.total), "balance": str(inv.balance)},
            status=201,
        )
    except (KeyError, ValueError, Entity.DoesNotExist):
        return JsonResponse({"message": "entity_id and items are required"}, status=400)
    except Exception as exc:  # noqa: BLE001
        return _error(exc)


def overdue(request):
    if denied := _auth(request):
        return denied
    from omni.core.permissions import ensure_perm

    try:
        eid = int(request.GET["entity"])
        ensure_perm(request.user, f"{M}.view_customercredit", entity_id=eid)
        return JsonResponse({"items": s.overdue_customers(entity_id=eid)})
    except (KeyError, ValueError):
        return JsonResponse({"message": "entity is required"}, status=400)
    except Exception as exc:  # noqa: BLE001
        return _error(exc)


urlpatterns = [path(f"{M}/sale", sale), path(f"{M}/overdue", overdue), *[u for r in R for u in r.urls()]]

from . import dashboard  # noqa: E402,F401

side_menu(M, "preorders", "credits", "supplier-returns", counts={"preorders": "status=arrived"})
