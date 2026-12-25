"""Delivered usage profiles for every existing entity (new entities get them on creation)."""
from django.db import migrations

from modules.ai_assistant.defaults import PROFILES


def forward(apps, schema_editor):
    Entity = apps.get_model("omni_core", "Entity")
    Profile = apps.get_model("omni_ai_assistant", "UsageProfile")
    for entity in Entity.objects.all():
        for order, (code, fr, en, temp, max_tokens, tools) in enumerate(PROFILES):
            Profile.objects.get_or_create(entity=entity, code=code, defaults={
                "labels": {"fr": fr, "en": en}, "order": order, "temperature": temp, "max_tokens": max_tokens,
                "tools_enabled": tools})


def backward(apps, schema_editor):
    apps.get_model("omni_ai_assistant", "UsageProfile").objects.filter(code__in=[p[0] for p in PROFILES]).delete()


class Migration(migrations.Migration):
    dependencies = [("omni_ai_assistant", "0001_initial")]
    operations = [migrations.RunPython(forward, backward)]