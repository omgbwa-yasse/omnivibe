import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from . import services as s
from .models import Item, PriceList

VIEW, MANAGE = "sales.view", "sales.manage"


def _eid(request, perm, raw):
    try:
        eid = int(raw or 0)
    except (TypeError, ValueError):
        return None
    ok = accessible_entities(request.user).filter(pk=eid).exists() and has_perm(request.user, perm, entity_id=eid)
    return eid if ok else None


def _post(request):
    if denied := _auth(request):
        return None, denied
    if request.method != "POST":
        return None, JsonResponse({"message": "Method not allowed"}, status=405)
    try:
        return json.loads(request.body or b"{}"), None
    except json.JSONDecodeError:
        return None, JsonResponse({"message": "Invalid JSON"}, status=400)


def _list(request, pk):
    pl = PriceList.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if pl is None:
        return None, JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, MANAGE, entity_id=pl.entity_id):
        return None, JsonResponse({"message": "Forbidden"}, status=403)
    return pl, None


def _invalid(e):
    return JsonResponse({"message": "Invalid", "errors": e.message_dict}, status=422)


@csrf_exempt
def lists(request):
    if request.method == "GET":
        if denied := _auth(request):
            return denied
        if (eid := _eid(request, VIEW, request.GET.get("entity"))) is None:
            return JsonResponse({"message": "Forbidden"}, status=403)
        manage = has_perm(request.user, MANAGE, entity_id=eid)
        return JsonResponse({"items": s.rows(eid), "can_manage": manage, **(s.options(eid) if manage else {})})
    body, err = _post(request)
    if err:
        return err
    if (eid := _eid(request, MANAGE, body.get("entity"))) is None:
        return JsonResponse({"message": "Forbidden"}, status=403)
    try:
        return JsonResponse({"id": s.save_list(entity_id=eid, data=body).pk}, status=201)
    except ValidationError as e:
        return _invalid(e)


@csrf_exempt
def items(request, pk):
    body, err = _post(request)
    if err:
        return err
    pl, err = _list(request, pk)
    if err:
        return err
    try:
        return JsonResponse({"id": s.add_item(pl, body).pk}, status=201)
    except ValidationError as e:
        return _invalid(e)


@csrf_exempt
def delete_item(request, pk):
    body, err = _post(request)
    if err:
        return err
    item = Item.objects.filter(pk=pk).select_related("pricelist").first()
    if item is None:
        return JsonResponse({"message": "Not found"}, status=404)
    pl, err = _list(request, item.pricelist_id)
    if err:
        return err
    item.delete()
    return JsonResponse({"deleted": True})


@csrf_exempt
def customers(request, pk):
    body, err = _post(request)
    if err:
        return err
    pl, err = _list(request, pk)
    if err:
        return err
    ids = body.get("customers") or body.get("customer") or []
    return JsonResponse({"assigned": s.assign(pl, ids if isinstance(ids, list) else [ids])})


def quote(request):
    if denied := _auth(request):
        return denied
    from modules.products.models import Product

    if (eid := _eid(request, VIEW, request.GET.get("entity"))) is None:
        return JsonResponse({"message": "Forbidden"}, status=403)
    product = Product.objects.filter(pk=request.GET.get("product"), entity_id=eid).first()
    if product is None:
        return JsonResponse({"message": "Not found"}, status=404)
    p = s.price(eid, request.GET.get("customer") or None, product, request.GET.get("quantity") or 1)
    return JsonResponse({k: str(v) for k, v in p.items()})


urlpatterns = [
    path("sales_pricelists/lists", lists),
    path("sales_pricelists/lists/<int:pk>/items", items),
    path("sales_pricelists/items/<int:pk>/delete", delete_item),
    path("sales_pricelists/lists/<int:pk>/customers", customers),
    path("sales_pricelists/price", quote),
]
