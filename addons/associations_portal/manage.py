"""Management of ONE association by its own members, from the portal.

The administrator only sets up the structure and the rights. A member who holds an area (services.areas_of) works
on the ordinary records of the associations modules through these routes. They reuse the modules' own resources
(rules, numbering, workflows, audit) and add three guarantees:
- the area is held today by the caller, in this very association;
- every record read, written or linked belongs to this association, otherwise the write is rolled back;
- the rights lent to the engine last for the call only (omni.core.permissions.lend).
"""
from __future__ import annotations

import datetime as dt
import json
from copy import deepcopy
from functools import lru_cache

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import JsonResponse
from django.urls import path
from django.utils.translation import gettext as _
from django.views.decorators.csrf import csrf_exempt

from modules.associations.addons import addon_on, catalogue
from omni.api import _auth
from omni.core.activation import is_enabled
from omni.core.permissions import PermissionDenied, lend
from omni.vertical import REGISTRY, _error, screens_describe

from . import services as s
from .models import Area, Delegation, PortalAccount

M = "associations_portal"
A = "associations"

# area → (key in the portal, module, resource)
AREAS: dict[str, list[tuple[str, str, str]]] = {
    Area.MEMBERS: [("members", A, "members"), ("transfers", A, "transfers"),
                   ("interactions", "associations_crm", "interactions")],
    Area.FINANCES: [("payments", A, "payments"), ("pledges", M, "pledges"), ("calls", A, "calls"), ("dues", A, "dues"),
                    ("cash", A, "cash"), ("scales", A, "scales"), ("remittances", A, "remittances"),
                    ("campaigns", "associations_funding", "campaigns"),
                    ("donations", "associations_funding", "donations")],
    Area.GOVERNANCE: [("meetings", A, "meetings"), ("attendance", A, "attendance"),
                      ("resolutions", A, "resolutions"), ("elections", A, "elections"),
                      ("candidacies", A, "candidacies"), ("mandates", A, "mandates"),
                      ("replies", M, "replies"),
                      ("ballots", "associations_elections", "ballots"),
                      ("voters", "associations_elections", "voters"),
                      ("commissions", "associations_commissions", "commissions"),
                      ("commission-members", "associations_commissions", "members")],
    Area.LIFE: [("activities", A, "activities"), ("registrations", M, "registrations"),
                ("topics", "associations_forum", "topics"),
                ("messages", "associations_forum", "messages"),
                ("missions", "associations_volunteers", "missions"),
                ("applications", "associations_volunteers", "applications"),
                ("volunteers", "associations_volunteers", "volunteers"),
                ("partners", "associations_partners", "partners"), ("tontines", A, "tontines"),
                ("investitures", A, "investitures"), ("elected", A, "elected")],
    Area.SOLIDARITY: [("aids", A, "aids")],
    Area.DOCUMENTS: [("documents", "associations_documents", "documents")],
}
PARTY_ONLY = {"investitures", "elected"}
AREA_OF = {key: area for area, rows in AREAS.items() for key, _m, _s in rows}
TARGET = {key: (module, slug) for rows in AREAS.values() for key, module, slug in rows}
# Read by every manager to fill a form, as id + label only.
LOOKUPS = {k: (A, k) for k in ("members", "sections", "organs", "categories", "offices", "aid-kinds",
                               "activities", "meetings")}
KEY_OF = {f"{module}/{slug}": key for key, (module, slug) in {**LOOKUPS, **TARGET}.items()}
PERSON = [("person_name", "Nom complet", "text", True), ("person_phone", "Téléphone", "text", False),
          ("person_email", "E-mail", "email", False)]
FILTER_LOOKUPS = {"icontains", "gte", "lte", "in", "isnull"}
RESERVED = {"limit", "offset", "ordering", "q", "starts"}


def _message(text: str, status: int) -> JsonResponse:
    return JsonResponse({"message": text}, status=status)


def _resource(module: str, slug: str):
    return next((r for r in REGISTRY.get(module, []) if r.endpoint == f"{module}/{slug}"), None)


@lru_cache(maxsize=None)
def _described(module: str) -> dict:
    return {r["slug"]: r for r in screens_describe(module)["resources"]}


def _account(request, association_id: int):
    accounts = [a for a in PortalAccount.objects.filter(
        user=request.user, status=PortalAccount.Status.ACTIVE, archived_at__isnull=True,
        member__association_id=association_id, member__status="active")
        .select_related("member__association__type", "member__contact", "user").order_by("pk")
        if addon_on(M, a.member.association) and is_enabled(A, a.entity_id)]
    # One login may be linked to several members of the association: the one with the most rights works here.
    return max(accounts, key=lambda a: (len(s.own_areas(a.member_id)[1]), len(s.areas_of(a.member))), default=None)


def _open(account, key: str) -> bool:
    """The add-on behind this key is on for the entity, and the key makes sense for this association."""
    module, slug = TARGET[key]
    if key in PARTY_ONLY and not account.member.association.type.is_party:
        return False
    if module in catalogue() and not addon_on(module, account.member.association):
        return False
    return _resource(module, slug) is not None and is_enabled(module, account.entity_id)


def _in_scope(resource, obj, association_id: int) -> bool:
    """The record, and every associations record it points to, belong to the association."""
    def owned(model, pk) -> bool:
        res = next((r for rs in REGISTRY.values() for r in rs if r.model is model), None)
        if res is None or not res.association_filter:
            return True
        return model.objects.filter(pk=pk, **{res.association_filter: association_id}).exists()

    if resource.association_filter and not resource.model.objects.filter(
            pk=obj.pk, **{resource.association_filter: association_id}).exists():
        return False
    return all(owned(f.related_model, getattr(obj, f.attname)) for f in obj._meta.concrete_fields
               if f.many_to_one and getattr(obj, f.attname) is not None)


# ── Schema of the screens ────────────────────────────────────────────────────────────────────
def _screen(key: str, base: str) -> dict:
    """Schema of a resource as the portal shows it: no association to choose, links kept inside the portal."""
    module, slug = TARGET[key]
    r = deepcopy(_described(module)[slug])
    fields = []
    for f in r["fields"]:
        if f["name"] == "association_id":
            continue
        if f["name"] == "contact_id" and f["required"]:
            f.update(writable=False, required=False, related=None)
            fields += [{"name": n, "field": n, "label": label, "type": kind, "required": need, "writable": True,
                        "help": "", "create_only": True} for n, label, kind, need in PERSON]
        elif f["type"] == "relation":
            target = KEY_OF.get((f["related"] or {}).get("endpoint", ""))
            f["related"] = {"endpoint": f"{base}/{target}", "label_field": "_label"} if target else None
            f["writable"] = f["writable"] and bool(target)
        elif f["name"] == "file":                                 # files are not sent by these screens
            f["writable"] = False
        fields.append(f)
    parent = KEY_OF.get(r["part_of"] or "")
    children = [{**c, "endpoint": f"{base}/{KEY_OF[c['endpoint']]}"} for c in r["children"]
                if AREA_OF.get(KEY_OF.get(c["endpoint"], "")) == AREA_OF[key]]
    return {**r, "endpoint": f"{base}/{key}", "slug": key, "fields": fields, "children": children,
            "part_of": f"{base}/{parent}" if parent and AREA_OF.get(parent) == AREA_OF[key] else None,
            "area": AREA_OF[key]}


def schema_view(request, association_id: int):
    if denied := _auth(request):
        return denied
    account = _account(request, association_id)
    areas = s.areas_of(account.member) if account else set()
    if not areas:
        return _message(_("You do not manage this association."), 403)
    base = f"{M}/manage/{association_id}"
    delegable = s.own_areas(account.member_id)[1]
    keys = [k for area in Area.values if area in areas for k, _m, _s in AREAS[area] if _open(account, k)]
    resources = [_screen(k, base) for k in keys]
    shown = {r["area"] for r in resources}
    return JsonResponse({
        "module": M, "number": None, "label": account.member.association.name, "entity_id": account.entity_id,
        "association": {"id": association_id, "name": account.member.association.name},
        "areas": [a for a in Area.values if a in shown], "can_delegate": bool(delegable), "resources": resources,
        "rights": {"view": True, "manage": True, "operate": True},
    }, json_dumps_params={"default": str})


# ── Records ──────────────────────────────────────────────────────────────────────────────────
def _names(rows: list[dict]) -> None:
    """Members are shown by name, not by number, wherever a row points to one."""
    from modules.associations.models import Member

    links = ("member", "proxy", "sponsor")
    ids = {row[f"{x}_id"] for row in rows for x in links if row.get(f"{x}_id")}
    names = dict(Member.objects.filter(pk__in=ids).values_list("pk", "contact__name")) if ids else {}
    for row in rows:
        for x in links:
            if row.get(f"{x}_id") in names:
                row[f"{x}_label"] = names[row[f"{x}_id"]]


def _named(response):
    if response.status_code < 300:
        data = json.loads(response.content)
        _names(data["data"] if isinstance(data.get("data"), list) else [data])
        return JsonResponse(data, status=response.status_code)
    return response


def _list(request, resource, key: str, account, full: bool):
    for name in request.GET:
        field, *rest = name.split("__")
        if name not in RESERVED | {"entity"} and (len(rest) > 1 or (rest and rest[0] not in FILTER_LOOKUPS)):
            return _message(f"Unknown filter: {name}", 400)
    get = request.GET.copy()
    get["entity"] = str(account.entity_id)
    if resource.association_filter:
        get[resource.association_filter] = str(account.member.association_id)
    if key == "members" and (q := get.pop("q", [""])[-1].strip()):   # found by name as well as by number
        from django.db.models import Q
        found = resource.model.objects.filter(association_id=account.member.association_id).filter(
            Q(contact__name__icontains=q) | Q(number__icontains=q)).values_list("pk", flat=True)[:500]
        get["id__in"] = ",".join(map(str, found)) or "0"
    if key == "members" and (starts := get.pop("starts", [""])[-1].strip()[:1]) and "id__in" not in get:
        found = resource.model.objects.filter(
            association_id=account.member.association_id, contact__name__istartswith=starts).values_list("pk", flat=True)
        get["id__in"] = ",".join(map(str, found[:500])) or "0"
    request.GET = get
    response = resource.list_view(request)
    if response.status_code >= 300:
        return response
    data = json.loads(response.content)
    _names(data["data"])
    if not full:
        data["data"] = [{"id": row["id"], "_label": row["_label"], **(
            {"_label": f"{row.get('contact_label')} · {row['_label']}"} if key == "members" else {})}
            for row in data["data"]]
    return JsonResponse(data)


def _body(request) -> dict | None:
    try:
        data = json.loads(request.body or "{}")
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def _write(request, resource, key: str, account, pk: int | None):
    """Create or change a record: only the fields of the screen, always in the caller's association."""
    body = _body(request)
    if body is None:
        return _message("Expected a JSON object", 400)
    screen = _screen(key, "")
    allowed = {f["name"] for f in screen["fields"] if f["writable"]}
    data = {k: v for k, v in body.items() if k in allowed & set(resource.writable)}
    if pk is None:
        if not allowed:
            return _message(_("These records are created by another operation."), 405)
        data["entity_id"] = account.entity_id
        if "association_id" in resource.writable:
            data["association_id"] = account.member.association_id
    with transaction.atomic():
        if pk is None and "person_name" in allowed:
            from modules.contacts.services import contact as contacts
            try:
                person = contacts.create_contact(
                    actor=request.user, entity_id=account.entity_id, allow_duplicate=True,
                    kind="company" if key == "partners" else "person", name=str(body.get("person_name") or ""),
                    phone=str(body.get("person_phone") or "").strip(),
                    email=str(body.get("person_email") or "").strip())
            except ValidationError as exc:
                errors = exc.message_dict if hasattr(exc, "error_dict") else {"name": exc.messages}
                return JsonResponse({"message": _("Invalid data"),
                                     "errors": {f"person_{k}": v for k, v in errors.items()}}, status=422)
            data["contact_id"] = str(person.pk)
        request._body = json.dumps(data).encode()
        response = resource.list_view(request) if pk is None else resource.detail_view(request, pk)
        if response.status_code >= 300:
            transaction.set_rollback(True)
            return response
        obj = resource.model.objects.get(pk=pk or json.loads(response.content)["id"])
        if not _in_scope(resource, obj, account.member.association_id):
            transaction.set_rollback(True)
            return _message(_("A linked record belongs to another association."), 403)
    return _named(response)


def _act(request, resource, account, pk: int, action: str):
    with transaction.atomic():
        response = resource.action_view(request, pk, action)
        obj = resource.model.objects.filter(pk=pk).first()
        if response.status_code >= 300 or (obj and not _in_scope(resource, obj, account.member.association_id)):
            transaction.set_rollback(True)
            if response.status_code < 300:
                return _message(_("A linked record belongs to another association."), 403)
    return response


def records_view(request, association_id: int, key: str, pk: int | None = None, action: str = ""):
    if denied := _auth(request):
        return denied
    account = _account(request, association_id)
    areas = s.areas_of(account.member) if account else set()
    if not areas:
        return _message(_("You do not manage this association."), 403)
    full = key in TARGET and AREA_OF[key] in areas and _open(account, key)
    if not full and (key not in LOOKUPS or pk is not None or request.method != "GET"):
        known = key in TARGET or key in LOOKUPS
        return _message(_("You do not have the right to do this.") if known else "Not found", 403 if known else 404)
    resource = _resource(*(TARGET[key] if full else LOOKUPS[key]))
    perms = {resource.perm("view")}
    if full:
        perms |= {resource.perm("add"), resource.perm("change"), "contacts.add_contact"}
        if resource.workflow:
            perms |= {f"{resource.module}.{t.perm}" for t in resource.workflow.transitions.values()}
    with lend(request.user, perms, entity_id=account.entity_id):
        if pk is None:
            if request.method == "POST":
                return _write(request, resource, key, account, None)
            return _list(request, resource, key, account, full)
        obj = resource.model.objects.filter(pk=pk, entity_id=account.entity_id).first()
        if obj is None or not _in_scope(resource, obj, association_id):
            return _message("Not found", 404)
        if action:
            return _act(request, resource, account, pk, action)
        if request.method in ("PATCH", "PUT"):
            return _write(request, resource, key, account, pk)
        return _named(resource.detail_view(request, pk))


# ── Delegations ──────────────────────────────────────────────────────────────────────────────
def _row(d: Delegation, member_id: int, delegable: set[str]) -> dict:
    return {"id": d.pk, "member": d.member.contact.name, "grantor": d.grantor.contact.name, "area": d.area,
            "valid_until": d.valid_until.isoformat() if d.valid_until else None, "effective": s.is_effective(d),
            "can_revoke": d.grantor_id == member_id or d.area in delegable}


def delegations_view(request, association_id: int, pk: int | None = None):
    """GET: who received what; POST: lend an area; POST …/<id>/revoke: take it back."""
    if denied := _auth(request):
        return denied
    account = _account(request, association_id)
    delegable = s.own_areas(account.member_id)[1] if account else set()
    if not delegable:
        return _message(_("You cannot delegate rights in this association."), 403)
    current = s._current(Delegation, member__association_id=association_id,
                         entity_id=account.entity_id).select_related("member__contact", "grantor__contact")
    try:
        if request.method == "GET" and pk is None:
            people = (PortalAccount.objects.filter(
                member__association_id=association_id, member__status="active", user__is_active=True,
                status=PortalAccount.Status.ACTIVE, archived_at__isnull=True).exclude(member_id=account.member_id)
                .order_by("member__contact__name").values_list("member_id", "member__contact__name"))
            return JsonResponse({"areas": [a for a in Area.values if a in delegable],
                                 "members": [{"value": str(i), "label": n} for i, n in people],
                                 "data": [_row(d, account.member_id, delegable) for d in current]})
        if request.method != "POST":
            return _message("Method not allowed", 405)
        if pk is not None:
            row = current.filter(pk=pk).first()
            if row is None:
                return _message("Not found", 404)
            s.revoke(account=account, delegation=row)
            return JsonResponse({"id": pk, "revoked": True})
        body = _body(request) or {}
        from modules.associations.models import Member
        try:
            until = dt.date.fromisoformat(body["valid_until"]) if body.get("valid_until") else None
        except (TypeError, ValueError):
            raise ValidationError({"valid_until": [_("Enter a valid date.")]}) from None
        member = Member.objects.filter(pk=str(body.get("member_id") or 0) if str(
            body.get("member_id") or 0).isdigit() else 0, association_id=association_id).first()
        if member is None:
            raise ValidationError({"member_id": [_("Choose a member.")]})
        row = s.delegate(account=account, member=member, area=str(body.get("area") or ""), valid_until=until)
        return JsonResponse(_row(row, account.member_id, delegable), status=201)
    except (PermissionDenied, ValidationError) as exc:
        return _error(exc)


BASE = f"{M}/manage/<int:association_id>"
urlpatterns = [
    path(f"{BASE}/_schema", csrf_exempt(schema_view)),
    path(f"{BASE}/delegations", csrf_exempt(delegations_view)),
    path(f"{BASE}/delegations/<int:pk>/revoke", csrf_exempt(delegations_view)),
    path(f"{BASE}/<slug:key>", csrf_exempt(records_view)),
    path(f"{BASE}/<slug:key>/<int:pk>", csrf_exempt(records_view)),
    path(f"{BASE}/<slug:key>/<int:pk>/<slug:action>", csrf_exempt(records_view)),
]
