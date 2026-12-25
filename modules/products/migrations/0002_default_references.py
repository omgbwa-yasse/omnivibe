"""Delivered units of measure and categories for every existing entity (new ones get them on creation)."""
from django.db import migrations

from modules.products.defaults import CATEGORIES, UNITS


def forward(apps, schema_editor):
    Entity = apps.get_model("omni_core", "Entity")
    Unit = apps.get_model("omni_products", "UnitOfMeasure")
    Category = apps.get_model("omni_products", "ProductCategory")
    for entity in Entity.objects.all():
        for order, (code, fr, en) in enumerate(UNITS):
            Unit.objects.get_or_create(entity=entity, code=code, defaults={"labels": {"fr": fr, "en": en},
                                                                         "order": order})
        for order, (code, fr, en) in enumerate(CATEGORIES):
            Category.objects.get_or_create(entity=entity, code=code, defaults={"labels": {"fr": fr, "en": en},
                                                                             "order": order})


def backward(apps, schema_editor):
    apps.get_model("omni_products", "UnitOfMeasure").objects.filter(
        code__in=[u[0] for u in UNITS], products__isnull=True).delete()
    apps.get_model("omni_products", "ProductCategory").objects.filter(
        code__in=[c[0] for c in CATEGORIES], products__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [("omni_products", "0001_initial")]
    operations = [migrations.RunPython(forward, backward)]