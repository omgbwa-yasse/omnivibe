"""Services of module 120 (one function per activity, docs/02-fonctionnalites.md)."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit, sequences
from omni.core.errors import InvalidTransition
from omni.core.models import Entity
from omni.core.permissions import ensure_perm

from . import events
from . import permissions as perms
from .models import Product, ProductCategory, UnitOfMeasure
from .settings import SEQUENCE, code_pattern, default_unit_code

EDITABLE = ("name", "description", "category_id", "unit_id", "sale_price", "purchase_price", "currency", "barcode",
            "kind")
PRICES = ("sale_price", "purchase_price")


def _money(value, field: str) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        amount = Decimal(str(value).replace(" ", "").replace(",", "."))
    except InvalidOperation:
        raise ValidationError({field: [_("Enter an amount.")]}) from None
    if amount < 0:
        raise ValidationError({field: [_("The amount cannot be negative.")]})
    return amount.quantize(Decimal("0.01"))


def _validate(product: Product) -> None:
    errors: dict[str, list[str]] = {}
    if not product.name.strip():
        errors["name"] = [_("This field is required.")]
    if product.kind not in Product.Kind.values:
        errors["kind"] = [_("Choose product or service.")]
    if not UnitOfMeasure.objects.filter(pk=product.unit_id, entity_id=product.entity_id, is_active=True).exists():
        errors["unit"] = [_("Choose an active unit of measure.")]
    if product.category_id and not ProductCategory.objects.filter(pk=product.category_id,
                                                                  entity_id=product.entity_id,
                                                                  is_active=True).exists():
        errors["category"] = [_("Choose an active category.")]
    if len(product.currency) != 3 or not product.currency.isalpha():
        errors["currency"] = [_("Enter a 3-letter ISO 4217 currency code.")]
    if product.barcode and Product.objects.filter(entity_id=product.entity_id, barcode=product.barcode).exclude(
            pk=product.pk).exists():
        errors["barcode"] = [_("Another product already has this barcode.")]
    if errors:
        raise ValidationError(errors)


def _save(product: Product) -> None:
    try:
        with transaction.atomic():
            product.save()
    except IntegrityError:
        raise ValidationError({"code": [_("This code is already used.")]}) from None


@transaction.atomic
def create_product(*, actor, entity_id: int, name: str, code: str = "", **fields: Any) -> Product:
    """A01 — create a product or a service; blank code → automatic code (P01)."""
    ensure_perm(actor, perms.ADD, entity_id=entity_id)
    unknown = set(fields) - set(EDITABLE)
    if unknown:
        raise ValidationError({f: [_("Unknown field.")] for f in unknown})
    entity = Entity.objects.get(pk=entity_id)
    for f in PRICES:
        if f in fields:
            fields[f] = _money(fields[f], f)
    if fields.get("sale_price") is None:
        fields["sale_price"] = Decimal("0")
    if not fields.get("unit_id"):
        unit = UnitOfMeasure.objects.filter(entity_id=entity_id, code=default_unit_code(entity_id),
                                            is_active=True).first()
        fields["unit_id"] = unit.pk if unit else None
    fields["currency"] = (fields.get("currency") or entity.currency or "XAF").upper()
    product = Product(entity=entity, name=name.strip(), code=code.strip(), created_by=actor, updated_by=actor,
                      **fields)
    _validate(product)
    if not product.code:
        product.code = sequences.next_number(name=SEQUENCE, pattern=code_pattern(entity_id), entity=entity,
                                             on=timezone.localdate(), reset="never")
    _save(product)
    audit.log(actor=actor, action=events.CREATED, obj=product, data={"code": product.code})
    events.emit(events.CREATED, **events.payload(product, actor))
    return product


@transaction.atomic
def update_product(*, actor, product: Product, **fields: Any) -> Product:
    """A02 — edit; A03 — a price change is journaled with the old and new price."""
    ensure_perm(actor, perms.CHANGE, entity_id=product.entity_id)
    if not product.is_active:
        raise InvalidTransition("archived", "update")
    unknown = set(fields) - set(EDITABLE) - {"code"}
    if unknown:
        raise ValidationError({f: [_("Unknown field.")] for f in unknown})
    for f in PRICES:
        if f in fields:
            fields[f] = _money(fields[f], f)
            if f == "sale_price" and fields[f] is None:
                fields[f] = Decimal("0")
    if "currency" in fields:
        fields["currency"] = str(fields["currency"]).upper()
    before = {f: getattr(product, f) for f in fields}
    for f, v in fields.items():
        setattr(product, f, v.strip() if isinstance(v, str) and f != "currency" else v)
    product.updated_by = actor
    _validate(product)
    _save(product)
    changed = sorted(f for f in fields if before[f] != getattr(product, f))
    prices = {f: [str(before[f]), str(getattr(product, f))] for f in changed if f in PRICES}
    audit.log(actor=actor, action=events.UPDATED, obj=product, data={"fields": changed, "prices": prices})
    events.emit(events.UPDATED, **events.payload(product, actor, changed=changed))
    if "sale_price" in prices:
        events.emit(events.PRICE_CHANGED, **events.payload(product, actor, old_price=prices["sale_price"][0]))
    return product


@transaction.atomic
def archive_product(*, actor, product: Product) -> Product:
    """A04 — no longer offered; existing documents keep it."""
    ensure_perm(actor, perms.ARCHIVE, entity_id=product.entity_id)
    if not product.is_active:
        raise InvalidTransition("archived", "archive")
    product.archived_at, product.updated_by = timezone.now(), actor
    product.save(update_fields=["archived_at", "updated_by", "updated_at"])
    audit.log(actor=actor, action=events.ARCHIVED, obj=product)
    events.emit(events.ARCHIVED, **events.payload(product, actor))
    return product


@transaction.atomic
def restore_product(*, actor, product: Product) -> Product:
    """A05."""
    ensure_perm(actor, perms.ARCHIVE, entity_id=product.entity_id)
    if product.is_active:
        raise InvalidTransition("active", "restore")
    product.archived_at, product.updated_by = None, actor
    product.save(update_fields=["archived_at", "updated_by", "updated_at"])
    audit.log(actor=actor, action=events.RESTORED, obj=product)
    events.emit(events.RESTORED, **events.payload(product, actor))
    return product


@transaction.atomic
def save_reference(*, actor, model: type[UnitOfMeasure] | type[ProductCategory], entity_id: int, code: str,
                   label_fr: str, label_en: str = "", is_active: bool = True, item_id: int | None = None):
    """A06 — units of measure and categories (create or edit). Deactivating one in use is allowed:
    existing products keep it, new ones cannot choose it."""
    ensure_perm(actor, perms.ADMIN, entity_id=entity_id)
    code = code.strip().lower()
    errors: dict[str, list[str]] = {}
    if not code or not code.replace("-", "").replace("_", "").isalnum() or len(code) > 40:
        errors["code"] = [_("Letters, digits, - or _ (40 at most).")]
    if not label_fr.strip():
        errors["label_fr"] = [_("This field is required.")]
    if errors:
        raise ValidationError(errors)
    item = model.objects.get(pk=item_id, entity_id=entity_id) if item_id else model(entity_id=entity_id)
    if model.objects.filter(entity_id=entity_id, code=code).exclude(pk=item.pk).exists():
        raise ValidationError({"code": [_("This code is already used.")]})
    item.code, item.labels, item.is_active = code, {"fr": label_fr.strip(), "en": label_en.strip()
                                                    or label_fr.strip()}, is_active
    item.save()
    audit.log(actor=actor, action=f"products.{model._meta.model_name}_saved", obj=item, data={"code": code})
    return item
